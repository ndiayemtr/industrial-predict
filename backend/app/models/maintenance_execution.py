"""Execution metadata and append-only events; no startup DDL."""
from datetime import datetime
from sqlalchemy import Integer,String,Text,DateTime,ForeignKey,ForeignKeyConstraint,JSON,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column
from app.core.orm import Base
from app.models.maintenance_record import MaintenanceRecord
from app.models.professional_account import LocalUserRecord

class MaintenanceExecution(Base):
    __tablename__='maintenance_execution'
    __table_args__=tuple(ForeignKeyConstraint([field,'company_id'],['company_memberships.user_id','company_memberships.company_id'],ondelete='RESTRICT')
        for field in ['assignee_user_id','started_by_user_id','completed_by_user_id'])
    maintenance_id:Mapped[int]=mapped_column(ForeignKey('maintenance_records.id',ondelete='RESTRICT'),primary_key=True)
    company_id:Mapped[int]=mapped_column(ForeignKey('companies.id',ondelete='RESTRICT'),index=True)
    equipment_id:Mapped[int]=mapped_column(ForeignKey('equipments.id',ondelete='RESTRICT'))
    version:Mapped[int]=mapped_column(Integer)
    status:Mapped[str]=mapped_column(String(30))
    assignee_user_id:Mapped[int]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'))
    started_by_user_id:Mapped[int]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'))
    started_at:Mapped[datetime]=mapped_column(DateTime(timezone=True))
    completed_by_user_id:Mapped[int|None]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'))
    completed_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    completion_report:Mapped[str|None]=mapped_column(Text)
    outcome:Mapped[str|None]=mapped_column(String(30))

class MaintenanceExecutionEvent(Base):
    __tablename__='maintenance_execution_events'
    __table_args__=(UniqueConstraint('maintenance_id','version',name='uq_maintenance_execution_event_version'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    maintenance_id:Mapped[int]=mapped_column(ForeignKey('maintenance_execution.maintenance_id',ondelete='RESTRICT'),index=True)
    version:Mapped[int]=mapped_column(Integer)
    action:Mapped[str]=mapped_column(String(20))
    from_status:Mapped[str]=mapped_column(String(30))
    to_status:Mapped[str]=mapped_column(String(30))
    actor_user_id:Mapped[int]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'))
    occurred_at:Mapped[datetime]=mapped_column(DateTime(timezone=True))
    payload:Mapped[dict]=mapped_column(JSON)


class MaintenanceAssignment(Base):
    """Append-only assignments; serialized by the existing maintenance parent lock."""
    __tablename__='maintenance_assignments'
    __table_args__=tuple(ForeignKeyConstraint([field,'company_id'],['company_memberships.user_id','company_memberships.company_id'],ondelete='RESTRICT')
        for field in ('assignee_user_id','actor_user_id'))
    maintenance_id:Mapped[int]=mapped_column(ForeignKey('maintenance_records.id',ondelete='RESTRICT'),primary_key=True)
    version:Mapped[int]=mapped_column(Integer,primary_key=True)
    company_id:Mapped[int]=mapped_column(ForeignKey('companies.id',ondelete='RESTRICT'))
    equipment_id:Mapped[int]=mapped_column(ForeignKey('equipments.id',ondelete='RESTRICT'))
    assignee_user_id:Mapped[int]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'))
    actor_user_id:Mapped[int]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'))
    assigned_at:Mapped[datetime]=mapped_column(DateTime(timezone=True))
