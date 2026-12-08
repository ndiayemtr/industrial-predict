"""Scoped explicit creation; transaction/audit/deduplication share one SQL writer."""
from sqlalchemy import select,text
from app.core.caller_session import CallerForbidden,CallerUnauthenticated,CallerProviderUnavailable
from app.models.r102_record import R102Record
from app.models.r102_tracking import R102Tracking
from app.models.r102_intervention import R102MaintenanceLink
from app.models.maintenance_record import MaintenanceRecord
from app.services.r102_history import READ,RecordConflict
from app.services.r102_tracking import WRITE
from app.services.user_identity import member_labels
from app.schemas.r102_intervention import InterventionView,LinkedIntervention


def read_maintenance_origin(db, *, company_id, equipment_id, maintenance_id):
    """One scoped read, only after the caller's R102 read authorization."""
    from app.models.equipment import Equipment
    from app.models.site import Site
    row = db.execute(select(R102Record.id, R102Record.synthetic, Site.id.label('site_id'))
        .select_from(R102MaintenanceLink)
        .join(R102Record, R102Record.id == R102MaintenanceLink.recommendation_id)
        .join(MaintenanceRecord, MaintenanceRecord.id == R102MaintenanceLink.maintenance_id)
        .join(Equipment, Equipment.id == MaintenanceRecord.equipment_id)
        .join(Site, Site.id == Equipment.site_id)
        .where(R102MaintenanceLink.maintenance_id == maintenance_id,
            R102MaintenanceLink.company_id == company_id, R102MaintenanceLink.equipment_id == equipment_id,
            R102Record.company_id == company_id, R102Record.equipment_id == equipment_id,
            MaintenanceRecord.equipment_id == equipment_id, Site.company_id == company_id)).one_or_none()
    return None if row is None else dict(recommendation_id=row.id, company_id=company_id,
        equipment_id=equipment_id, site_id=row.site_id, source_synthetic=row.synthetic)


def postgres_create(db,reference,company,record,command):
    return db.execute(text('''SELECT public.r102_create_intervention_v1(
        CAST(:reference AS text),CAST(:company AS integer),CAST(:record AS integer),
        CAST(:version AS integer),CAST(:title AS text),CAST(:kind AS text),CAST(:priority AS text),
        CAST(:description AS text),CAST(:planned AS timestamptz))'''),dict(reference=reference.digest,
            company=company,record=record,version=command.expected_tracking_version,title=command.title,
            kind=command.maintenance_type,priority=command.priority,description=command.description,
            planned=command.planned_at)).scalar_one()


class R102InterventionService:
    def __init__(self,runtime,*,writer=postgres_create):self.runtime,self.writer=runtime,writer

    def execute(self,*,reference,company_id,equipment_id,record_id,command=None):
        try:
            with self.runtime.authorized_equipment(reference=reference,equipment_id=equipment_id,
                    permissions=WRITE if command is not None else READ,write=command is not None) as (db,scope):
                if scope.company_id!=company_id:raise CallerForbidden()
                record=db.execute(select(R102Record.id,R102Record.company_id,R102Record.equipment_id,R102Record.synthetic)
                    .where(R102Record.id==record_id,R102Record.company_id==company_id,
                        R102Record.equipment_id==equipment_id)).one_or_none()
                if record is None:raise LookupError()
                state=db.scalar(select(R102Tracking).where(R102Tracking.recommendation_id==record_id,
                    R102Tracking.company_id==company_id,R102Tracking.equipment_id==equipment_id)
                    .with_for_update(read=command is None))
                if command is not None:
                    if state is None or state.status!='ACTION_REQUIRED':raise RecordConflict('R102_ACTION_REQUIRED')
                    if state.version!=command.expected_tracking_version:raise RecordConflict('R102_TRACKING_VERSION_CONFLICT')
                    if self._linked(db,record) is not None:raise RecordConflict('R102_INTERVENTION_EXISTS')
                    caller=self.runtime._caller(db,reference,self.runtime.clock())
                    maintenance_id=self.writer(db,reference,company_id,record_id,command)
                    result=self._view(db,record,state)
                    if (result.intervention is None or result.intervention.maintenance_id!=maintenance_id
                            or result.intervention.created_by_user_id!=caller.identity.user_id
                            or result.intervention.status!='planned'):
                        raise CallerProviderUnavailable()
                    db.commit()  # The existing runtime rechecks caller and grants before commit.
                    return result
                return self._view(db,record,state)
        except (CallerForbidden,CallerUnauthenticated,LookupError,RecordConflict):raise
        except Exception as error:
            code=getattr(getattr(getattr(error,'orig',None),'diag',None),'message_primary',None)
            if code in ('R102_INTERVENTION_EXISTS','R102_ACTION_REQUIRED','R102_TRACKING_VERSION_CONFLICT'):
                raise RecordConflict(code) from None
            if code=='R102_INTERVENTION_FORBIDDEN':raise CallerForbidden() from None
            if code=='R102_INTERVENTION_SESSION_REQUIRED':raise CallerUnauthenticated() from None
            raise CallerProviderUnavailable() from None

    def _linked(self,db,record):
        return db.execute(select(R102MaintenanceLink,MaintenanceRecord).join(MaintenanceRecord,
            MaintenanceRecord.id==R102MaintenanceLink.maintenance_id).where(
                R102MaintenanceLink.recommendation_id==record.id,R102MaintenanceLink.company_id==record.company_id,
                R102MaintenanceLink.equipment_id==record.equipment_id,MaintenanceRecord.equipment_id==record.equipment_id)).one_or_none()

    def _view(self,db,record,state):
        linked=self._linked(db,record);intervention=None
        if linked is not None:
            link,maintenance=linked
            label=member_labels(db,record.company_id,{link.created_by_user_id}).get(link.created_by_user_id)
            intervention=LinkedIntervention(maintenance_id=maintenance.id,title=maintenance.title,
                maintenance_type=maintenance.maintenance_type,priority=maintenance.priority,status=maintenance.status,
                planned_at=maintenance.planned_at,created_by_user_id=link.created_by_user_id,creator_label=label,created_at=link.created_at)
        return InterventionView(recommendation_id=record.id,company_id=record.company_id,equipment_id=record.equipment_id,
            decision_status=state.status if state is not None else 'PENDING',tracking_version=state.version if state is not None else 0,
            source_synthetic=record.synthetic,intervention=intervention)
