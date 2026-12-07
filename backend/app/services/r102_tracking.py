"""Atomic lifecycle transitions; optimistic versions and immutable event history."""
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from app.core.authorization import Permission
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.models.r102_record import R102Record
from app.models.r102_tracking import R102Tracking, R102Event
from app.schemas.r102_tracking import TrackingRead, TrackingEvent, allowed_transition, target
from app.services.r102_history import READ, RecordConflict

from app.services.user_identity import identity_label, member_identities as display_identities

WRITE = READ + (Permission.MAINTENANCE_WRITE,)


def project(record, row, events, identities=()):
    if row is None:
        if events:
            raise CallerProviderUnavailable()
        return TrackingRead(recommendation_id=record.id, company_id=record.company_id,
            equipment_id=record.equipment_id, status='PENDING', version=0,
            owner_user_id=None, taken_at=None, events=[])
    if (row.company_id, row.equipment_id) != (record.company_id, record.equipment_id):
        raise CallerProviderUnavailable()
    return TrackingRead(recommendation_id=record.id, company_id=row.company_id,
        equipment_id=row.equipment_id, status=row.status, version=row.version,
        owner_user_id=row.owner_user_id, taken_at=row.taken_at,
        events=[TrackingEvent.model_validate(e) for e in events], identities=list(identities))



class R102TrackingService:
    def __init__(self, runtime):
        self.runtime = runtime

    def execute(self, *, reference, equipment_id, company_id, record_id, command=None):
        with self.runtime.authorized_equipment(reference=reference, equipment_id=equipment_id,
                permissions=WRITE if command is not None else READ, write=command is not None) as (db, scope):
            if scope.company_id != company_id:
                raise CallerForbidden()
            # Read only the immutable record's identifiers, never UPDATE/lock its snapshot.
            record = db.execute(select(R102Record.id, R102Record.company_id, R102Record.equipment_id).where(
                R102Record.id == record_id, R102Record.company_id == company_id,
                R102Record.equipment_id == equipment_id)).one_or_none()
            if record is None:
                raise LookupError()
            if command is not None:
                row = self._row(db, record, write=True)
                previous = row.status if row is not None else 'PENDING'
                version = row.version if row is not None else 0
                if not allowed_transition(previous, command.action):
                    if command.action == 'TAKE_OWNERSHIP' and command.expected_version != 0:
                        raise RecordConflict('R102_TRACKING_VERSION_CONFLICT')
                    raise RecordConflict('R102_ALREADY_UNDER_REVIEW' if previous == 'UNDER_REVIEW' else 'R102_TRACKING_TERMINAL')
                if command.expected_version != version:
                    raise RecordConflict('R102_TRACKING_VERSION_CONFLICT')
                now = self.runtime.clock()
                caller = self.runtime._caller(db, reference, now)
                actor = caller.identity.user_id
                status = target(command.action)
                if row is None:
                    statement = insert(R102Tracking).values(recommendation_id=record_id,
                        company_id=company_id, equipment_id=equipment_id, status=status,
                        version=1, owner_user_id=actor, taken_at=now).on_conflict_do_nothing(
                            index_elements=[R102Tracking.recommendation_id]).returning(R102Tracking.recommendation_id)
                else:
                    statement = update(R102Tracking).where(R102Tracking.recommendation_id == record_id,
                        R102Tracking.company_id == company_id, R102Tracking.equipment_id == equipment_id,
                        R102Tracking.version == command.expected_version, R102Tracking.status == 'UNDER_REVIEW')\
                        .values(status=status, version=version+1).returning(R102Tracking.recommendation_id)
                changed = db.execute(statement).scalar_one_or_none()
                if changed is None:
                    raise RecordConflict('R102_ALREADY_UNDER_REVIEW' if command.action == 'TAKE_OWNERSHIP' else 'R102_TRACKING_VERSION_CONFLICT')
                db.execute(insert(R102Event).values(recommendation_id=record_id, action=command.action,
                    from_status=previous, to_status=status, version=version+1,
                    actor_user_id=actor, occurred_at=now, comment=command.comment))
                # The runtime rechecks the session and effective grants before commit.
                result = self._read(db, record)
                db.commit()
                return result
            return self._read(db, record)

    def _read(self, db, record):
        row = self._row(db, record)
        # Linearize an absent-state read here. A concurrent COMMIT between two
        # READ COMMITTED statements must not mix absent tracking with new events.
        if row is None:
            return project(record, None, [])
        events = db.scalars(select(R102Event).where(R102Event.recommendation_id == record.id)
            .order_by(R102Event.version, R102Event.id)).all()
        participants = {row.owner_user_id, *(e.actor_user_id for e in events)}
        identities = display_identities(db, record.company_id, participants)
        return project(record, row, events, identities)

    def _row(self, db, record, write=False):
        # Stabilize state + events during READ COMMITTED reads. Updates acquire
        # the same row first; absent rows are arbitrated by the unique INSERT.
        return db.scalar(select(R102Tracking).where(R102Tracking.recommendation_id == record.id,
            R102Tracking.company_id == record.company_id, R102Tracking.equipment_id == record.equipment_id)
            .with_for_update(read=not write).execution_options(populate_existing=True))
