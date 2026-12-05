"""One atomic first transition, serialized by the unique recommendation key."""
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.core.authorization import Permission
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.models.r102_record import R102Record
from app.models.r102_tracking import R102Tracking, R102Event
from app.schemas.r102_tracking import TrackingRead, TrackingEvent
from app.services.r102_history import READ, RecordConflict

WRITE = READ + (Permission.MAINTENANCE_WRITE,)


def project(record, row, events):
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
        events=[TrackingEvent.model_validate(e) for e in events])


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
                if command.expected_version != 0:
                    raise RecordConflict('R102_TRACKING_VERSION_CONFLICT')
                now = self.runtime.clock()
                caller = self.runtime._caller(db, reference, now)
                actor = caller.identity.user_id
                created = db.execute(insert(R102Tracking).values(recommendation_id=record_id,
                    company_id=company_id, equipment_id=equipment_id, status='UNDER_REVIEW',
                    version=1, owner_user_id=actor, taken_at=now).on_conflict_do_nothing(
                        index_elements=[R102Tracking.recommendation_id]).returning(R102Tracking.recommendation_id)).scalar_one_or_none()
                if created is None:
                    raise RecordConflict('R102_ALREADY_UNDER_REVIEW')
                db.execute(insert(R102Event).values(recommendation_id=record_id, action='TAKE_OWNERSHIP',
                    from_status='PENDING', to_status='UNDER_REVIEW', version=1,
                    actor_user_id=actor, occurred_at=now))
                # The runtime rechecks the session and effective grants before commit.
                result = self._read(db, record)
                db.commit()
                return result
            return self._read(db, record)

    def _read(self, db, record):
        row = db.scalar(select(R102Tracking).where(R102Tracking.recommendation_id == record.id,
            R102Tracking.company_id == record.company_id, R102Tracking.equipment_id == record.equipment_id))
        # Linearize an absent-state read here. A concurrent COMMIT between two
        # READ COMMITTED statements must not mix absent tracking with new events.
        if row is None:
            return project(record, None, [])
        events = db.scalars(select(R102Event).where(R102Event.recommendation_id == record.id)
            .order_by(R102Event.version, R102Event.id)).all()
        return project(record, row, events)
