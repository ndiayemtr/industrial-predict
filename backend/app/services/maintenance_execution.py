"""Scoped execution, serialized on MaintenanceRecord; one commit including audit."""
from sqlalchemy import select,exists,text
from app.core.authorization import Permission as P
from app.core.caller_session import CallerForbidden,CallerUnauthenticated,CallerProviderUnavailable
from app.models.maintenance_record import MaintenanceRecord
from app.models.maintenance_execution import MaintenanceExecution,MaintenanceExecutionEvent,MaintenanceAssignment
from app.models.professional_account import LocalUserRecord,MembershipRecord,MembershipPermissionRecord
from app.services.user_identity import member_labels
from app.services.r102_history import RecordConflict
from app.schemas.maintenance_execution import StartExecution,AssignExecution,AssignmentRead,ExecutionRead,ExecutionEventRead
READ=(P.ASSETS_READ,)
WRITE=(*READ,P.MAINTENANCE_WRITE)

def candidates(company):
    statement=select(LocalUserRecord.id,MembershipRecord.id.label('membership_id')).join(MembershipRecord,MembershipRecord.user_id==LocalUserRecord.id).where(
        MembershipRecord.company_id==company,MembershipRecord.state=='active',LocalUserRecord.state=='active',MembershipRecord.role.in_(['technician','company_admin']))
    for permission in WRITE:
        statement=statement.where(exists(select(MembershipPermissionRecord.membership_id).where(
            MembershipPermissionRecord.membership_id==MembershipRecord.id,MembershipPermissionRecord.role==MembershipRecord.role,
            MembershipPermissionRecord.permission==permission.value)))
    return statement

def eligible(db,company,user,locking):
    # Same trusted locking mode and identity sources as the session store.
    # Unknown modes fail closed; never retry with a weaker identity check.
    if locking not in ('postgresql','b2b'):raise CallerProviderUnavailable()
    # Scope before acquiring another user's locks, then recheck under locks.
    if db.execute(candidates(company).where(LocalUserRecord.id==user)).one_or_none() is None:raise CallerForbidden()
    query=('SELECT state FROM public.local_users WHERE id=:uid FOR UPDATE' if locking=='postgresql' else
        'SELECT state FROM b2b_lock.lock_user_v1(CAST(:uid AS integer))')
    state=db.execute(text(query),{'uid':user}).scalar_one_or_none()
    if state!='active':raise CallerForbidden()
    query=('SELECT id,user_id,company_id,state,role FROM public.company_memberships WHERE user_id=:uid ORDER BY id FOR SHARE'
        if locking=='postgresql' else
        'SELECT id,user_id,company_id,state,role FROM b2b_lock.lock_memberships_v1(CAST(:uid AS integer)) ORDER BY id')
    memberships=db.execute(text(query),{'uid':user}).mappings().all()
    member=next((m for m in memberships if m['company_id']==company and m['user_id']==user and m['state']=='active' and m['role'] in ('technician','company_admin')),None)
    if member is None:raise CallerForbidden()
    query=('''SELECT p.permission,p.role FROM public.membership_permissions p
        JOIN public.company_memberships m ON m.id=p.membership_id
        WHERE m.user_id=:uid AND m.id=:mid ORDER BY p.permission FOR SHARE OF p'''
        if locking=='postgresql' else
        'SELECT permission,role FROM b2b_lock.lock_membership_permissions_v1(CAST(:uid AS integer),CAST(:mid AS integer)) ORDER BY permission')
    grants=db.execute(text(query),{'uid':user,'mid':member['id']}).mappings().all()
    if not {p.value for p in WRITE}<={g['permission'] for g in grants if g['role']==member['role']}:raise CallerForbidden()

def transition(record,state,command,*,company,actor,now):
    version=state.version if state else 0
    if command.expected_version!=version:raise RecordConflict('MAINTENANCE_VERSION_CONFLICT')
    if isinstance(command,StartExecution):
        if state is not None or record.status!='planned' or record.started_at is not None or record.completed_at is not None:
            raise RecordConflict('MAINTENANCE_START_REFUSED')
        record.status='in_progress';record.started_at=now;record.updated_at=now
        state=MaintenanceExecution(maintenance_id=record.id,company_id=company,equipment_id=record.equipment_id,version=1,status='in_progress',
            assignee_user_id=command.assignee_user_id,started_by_user_id=actor,started_at=now,
            completed_by_user_id=None,completed_at=None,completion_report=None,outcome=None)
        payload=dict(assignee_user_id=command.assignee_user_id)
        previous='planned'
    else:
        if state is None or record.status!='in_progress' or state.status!='in_progress' or state.version!=1:
            raise RecordConflict('MAINTENANCE_COMPLETE_REFUSED')
        if now<state.started_at:raise RecordConflict('MAINTENANCE_CLOCK_CONFLICT')
        record.status='completed';record.completed_at=now;record.updated_at=now
        record.action_taken=command.action_taken;record.downtime_minutes=command.downtime_minutes;record.cost=command.cost
        state.status='completed';state.version=2;state.completed_by_user_id=actor;state.completed_at=now
        state.completion_report=command.completion_report;state.outcome=command.outcome
        payload=command.model_dump(exclude={'action','expected_version'})
        previous='in_progress'
    event=MaintenanceExecutionEvent(maintenance_id=record.id,version=state.version,action=command.action,
        from_status=previous,to_status=record.status,actor_user_id=actor,occurred_at=now,payload=payload)
    return state,event

class MaintenanceExecutionService:
    def __init__(self,runtime):self.runtime=runtime
    def execute(self,*,reference,company_id,maintenance_id,command=None,page=None):
        try:
            write=command is not None
            with self.runtime.authorized_maintenance(reference=reference,company_id=company_id,maintenance_id=maintenance_id,
                    permissions=(*READ,P.MAINTENANCE_ASSIGN) if isinstance(command,AssignExecution) or page is not None else WRITE if write else READ,write=write) as (db,scope):
                statement=select(MaintenanceRecord).where(MaintenanceRecord.id==maintenance_id,MaintenanceRecord.equipment_id==scope.equipment_id)
                if write:statement=statement.with_for_update()
                record=db.scalar(statement)
                if record is None:raise LookupError()
                if page is not None:
                    rows=db.execute(candidates(company_id).order_by(LocalUserRecord.id).offset((page-1)*50).limit(51)).all()
                    labels=member_labels(db,company_id,{r.id for r in rows[:50]})
                    return dict(company_id=company_id,maintenance_id=maintenance_id,page=page,has_more=len(rows)>50,
                        items=[dict(user_id=r.id,label=labels.get(r.id)) for r in rows[:50]])
                state=db.scalar(select(MaintenanceExecution).where(MaintenanceExecution.maintenance_id==maintenance_id,
                    MaintenanceExecution.company_id==company_id,MaintenanceExecution.equipment_id==scope.equipment_id).with_for_update() if write else
                    select(MaintenanceExecution).where(MaintenanceExecution.maintenance_id==maintenance_id,MaintenanceExecution.company_id==company_id,MaintenanceExecution.equipment_id==scope.equipment_id))
                if write:
                    actor=self.runtime._caller(db,reference,self.runtime.clock()).identity.user_id
                    assignments=db.scalars(select(MaintenanceAssignment).where(MaintenanceAssignment.maintenance_id==record.id).order_by(MaintenanceAssignment.version)).all()
                    latest=assignments[-1] if assignments else None
                    if isinstance(command,AssignExecution):
                        if state is not None or record.status!='planned' or record.started_at is not None or record.completed_at is not None:
                            raise RecordConflict('MAINTENANCE_ASSIGNMENT_CLOSED')
                        if command.expected_version!=(latest.version if latest else 0):raise RecordConflict('MAINTENANCE_ASSIGNMENT_VERSION_CONFLICT')
                        eligible(db,company_id,command.assignee_user_id,self.runtime.sessions._locking)
                        db.add(MaintenanceAssignment(maintenance_id=record.id,version=command.expected_version+1,company_id=company_id,
                            equipment_id=scope.equipment_id,assignee_user_id=command.assignee_user_id,actor_user_id=actor,assigned_at=self.runtime.clock()))
                        db.flush();result=self.view(db,record,state,company_id);db.commit();return result
                    if isinstance(command,StartExecution):
                        if latest is None or latest.assignee_user_id!=actor or command.assignee_user_id!=actor:raise CallerForbidden()
                        if command.expected_assignment_version!=latest.version:raise RecordConflict('MAINTENANCE_ASSIGNMENT_VERSION_CONFLICT')
                    elif state is None or state.assignee_user_id!=actor:raise CallerForbidden()
                    eligible(db,company_id,actor,self.runtime.sessions._locking)
                    state,event=transition(record,state,command,company=company_id,actor=actor,now=self.runtime.clock())
                    db.add(state);db.flush();db.add(event);db.flush()
                    result=self.view(db,record,state,company_id)
                    db.commit();return result
                return self.view(db,record,state,company_id)
        except (CallerForbidden,CallerUnauthenticated,LookupError,RecordConflict):raise
        except Exception as error:
            code=getattr(getattr(error,'orig',None),'sqlstate',None)
            if code in ('23503','23514'):raise RecordConflict('MAINTENANCE_CONSTRAINT_REFUSED') from None
            if code in ('23505','40001','40P01','55P03'):raise RecordConflict('MAINTENANCE_CONCURRENT_CHANGE') from None
            raise CallerProviderUnavailable() from None
    def view(self,db,record,state,company):
        events=db.scalars(select(MaintenanceExecutionEvent).where(MaintenanceExecutionEvent.maintenance_id==record.id).order_by(MaintenanceExecutionEvent.version)).all() if state else []
        assignments=db.scalars(select(MaintenanceAssignment).where(MaintenanceAssignment.maintenance_id==record.id,MaintenanceAssignment.company_id==company).order_by(MaintenanceAssignment.version)).all()
        participants={a.actor_user_id for a in assignments}|{a.assignee_user_id for a in assignments}|{e.actor_user_id for e in events}|({state.assignee_user_id} if state else set())
        labels=member_labels(db,company,participants)
        return ExecutionRead(maintenance_id=record.id,company_id=company,equipment_id=record.equipment_id,status=record.status,
            version=state.version if state else 0,managed=state is not None,assignee_user_id=state.assignee_user_id if state else None,
            assignee_label=labels.get(state.assignee_user_id) if state else None,started_by_user_id=state.started_by_user_id if state else None,
            started_at=state.started_at if state else None,completed_by_user_id=state.completed_by_user_id if state else None,
            completed_at=state.completed_at if state else None,completion_report=state.completion_report if state else None,
            action_taken=record.action_taken,outcome=state.outcome if state else None,downtime_minutes=record.downtime_minutes,cost=record.cost,
            assignments=[AssignmentRead(version=a.version,assignee_user_id=a.assignee_user_id,assignee_label=labels.get(a.assignee_user_id),
                actor_user_id=a.actor_user_id,actor_label=labels.get(a.actor_user_id),assigned_at=a.assigned_at) for a in assignments],
            events=[ExecutionEventRead(version=e.version,action=e.action,from_status=e.from_status,to_status=e.to_status,
                actor_user_id=e.actor_user_id,actor_label=labels.get(e.actor_user_id),occurred_at=e.occurred_at,payload=e.payload) for e in events])
