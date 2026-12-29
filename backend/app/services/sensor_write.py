"""Opt-in professional Sensors commands. No engine, grant or activation on import."""
from hashlib import sha256
import json
from uuid import uuid4

from sqlalchemy import event, select, text

from app.api.routes.professional_business import scoped
from app.core.authorization import Permission
from app.core.caller_session import CallerForbidden
from app.models.sensor import Sensor
from app.models.equipment import Equipment
from app.models.site import Site
from app.schemas.sensor import SensorRead, SensorUpdate
from app.services.sensor_service import SensorService
from app.services.sensor_errors import SensorWriteError

READ = (Permission.COMPANIES_READ, Permission.ASSETS_READ)


def sensor_document(sensor):
    result = SensorRead.model_validate(sensor).model_dump(mode='json')
    result['write_version'] = sha256(json.dumps(result, sort_keys=True, ensure_ascii=True,
        separators=(',', ':')).encode()).hexdigest()
    return result


class SensorWriteService:
    def __init__(self, runtime, guard):
        self.runtime, self.guard = runtime, guard

    def _grant(self, db, caller, company):
        if not self.runtime._allowed(caller, company, READ):
            raise CallerForbidden()
        # Membership and identity locks are already held by the session store.
        # This extra explicit grant never derives write authority from a role.
        row = db.execute(text('''SELECT g.can_create,g.can_update
            FROM public.sensor_write_grants g JOIN public.company_memberships m ON m.id=g.membership_id
            WHERE m.user_id=:actor AND m.company_id=:company AND m.state='active'
                AND m.role IN ('technician','company_admin')'''),
            dict(actor=caller.identity.user_id, company=company)).mappings().one_or_none()
        return dict(row) if row else dict(can_create=False, can_update=False)

    def capabilities(self, reference, company):
        self.guard(self.runtime.sql)
        with self.runtime.sql.session() as db:
            self.runtime._configure(db)
            caller = self.runtime._caller(db, reference, self.runtime.clock())
            return dict(company_id=company, **self._grant(db, caller, company))

    def _parent(self, db, company, equipment):
        # Reuse existing parent lock privileges; grant no new parent authority.
        parent = db.execute(select(Equipment.id).join(Site, Site.id == Equipment.site_id)
            .where(Equipment.id == equipment, Site.company_id == company)
            .with_for_update(read=True, of=(Equipment, Site))).scalar_one_or_none()
        if parent is None:
            raise CallerForbidden()

    def write(self, *, reference, company, data, sensor_id=None, version=None):
        self.guard(self.runtime.sql)
        with self.runtime.sql.session() as db:
            self.runtime._configure(db)
            caller = self.runtime._caller(db, reference, self.runtime.clock())
            operation = 'create' if sensor_id is None else 'update'
            if not self._grant(db, caller, company)['can_' + operation]:
                raise CallerForbidden()
            if sensor_id is None:
                equipment = data.equipment_id
                self._parent(db, company, equipment)
                row = None
            else:
                # Unlocked hint chooses the parent lock, never authorizes a write.
                equipment = db.execute(scoped('sensors', company).where(Sensor.id == sensor_id)
                    .with_only_columns(Sensor.equipment_id)).scalar_one_or_none()
                if equipment is None:
                    raise SensorWriteError('SENSOR_NOT_FOUND', 'Capteur indisponible dans cette entreprise.', status=404)
                self._parent(db, company, equipment)
                row = db.execute(scoped('sensors', company).where(Sensor.id == sensor_id,
                    Sensor.equipment_id == equipment).with_for_update(of=Sensor)
                    .execution_options(populate_existing=True)).scalar_one_or_none()
                if row is None:
                    raise CallerForbidden()
                if version is None:
                    raise SensorWriteError('SENSOR_VERSION_REQUIRED', 'Rechargez la fiche avant de modifier le capteur.', status=428)
                if version != sensor_document(row)['write_version']:
                    raise SensorWriteError('SENSOR_STALE_VERSION', 'Ce capteur a été modifié. Rechargez sa fiche avant de reprendre votre saisie.')
            before = sensor_document(row)['write_version'] if row is not None else None
            target = []
            def before_commit(session):
                fresh = self.runtime._caller(session, reference, self.runtime.clock())
                if fresh.identity != caller.identity or not self._grant(session, fresh, company)['can_' + operation]:
                    raise CallerForbidden()
                self._parent(session, company, equipment)
                current = target[0]
                # The parent chain and sensor locks remain held through commit.
                if session.execute(scoped('sensors', company).where(Sensor.id == current.id,
                        Sensor.equipment_id == equipment)).scalar_one_or_none() is None:
                    raise CallerForbidden()
                session.execute(text('''INSERT INTO public.sensor_write_audit
                    (id,actor_user_id,company_id,sensor_id,operation,before_version,after_version)
                    VALUES (:id,:actor,:company,:sensor,:operation,:before,:after)'''),
                    dict(id=str(uuid4()), actor=caller.identity.user_id, company=company,
                        sensor=current.id, operation=operation, before=before,
                        after=sensor_document(current)['write_version']))
            # B-SEN-03 keeps the single commit/rollback; the observer captures
            # its refreshed target without creating an external transaction.
            service = SensorService(db, prepare_write=lambda sensor: target.append(sensor))
            event.listen(db, 'before_commit', before_commit)
            try:
                row = service.create(data) if row is None else service.update(row, SensorUpdate(**data.model_dump(exclude_unset=True)))
                return sensor_document(row)
            finally:
                event.remove(db, 'before_commit', before_commit)
