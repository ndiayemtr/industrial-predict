"""AL-01: minimal immutable acknowledgement storage; existing tables untouched."""
from alembic import op
import sqlalchemy as sa
revision='al_0001_acknowledgements'
down_revision=None
branch_labels=None
depends_on=None


def upgrade():
    op.create_table('alert_acknowledgements',
        sa.Column('measurement_id',sa.Integer,sa.ForeignKey('public.measurements.id',ondelete='RESTRICT'),primary_key=True),
        sa.Column('company_id',sa.Integer,sa.ForeignKey('public.companies.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('equipment_id',sa.Integer,sa.ForeignKey('public.equipments.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('sensor_id',sa.Integer,sa.ForeignKey('public.sensors.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('actor_user_id',sa.Integer,sa.ForeignKey('public.local_users.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('acknowledged_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('source_kind',sa.String(8),nullable=False),sa.Column('source_id',sa.Integer,nullable=False),
        sa.ForeignKeyConstraint(['actor_user_id','company_id'],['public.company_memberships.user_id','public.company_memberships.company_id'],ondelete='RESTRICT'),
        sa.CheckConstraint("source_kind IN ('P101','R102') AND source_id>0",name='ck_alert_ack_source'),schema='public')
    op.create_index('ix_alert_acknowledgements_company_id','alert_acknowledgements',['company_id'],schema='public')
    op.execute("""
        CREATE FUNCTION public.guard_alert_acknowledgement() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF TG_OP <> 'INSERT' THEN RAISE EXCEPTION 'ALERT_ACKNOWLEDGEMENT_IMMUTABLE'; END IF;
          IF NOT EXISTS (SELECT 1 FROM public.measurements m JOIN public.sensors s ON s.id=m.sensor_id
            JOIN public.equipments e ON e.id=s.equipment_id JOIN public.sites t ON t.id=e.site_id
            WHERE m.id=NEW.measurement_id AND s.id=NEW.sensor_id AND e.id=NEW.equipment_id AND t.company_id=NEW.company_id)
          THEN RAISE EXCEPTION 'ALERT_ACK_SCOPE_INVALID'; END IF;
          IF NOT ((NEW.source_kind='P101' AND EXISTS (SELECT 1 FROM public.prediction_records p
            WHERE p.id=NEW.source_id AND p.measurement_id=NEW.measurement_id AND p.sensor_id=NEW.sensor_id
            AND p.equipment_id=NEW.equipment_id AND p.prediction_type='anomaly' AND p.is_alert=true
            AND p.model_name='statistical_deviation' AND p.model_version IN ('p101-dev-stat-v1','p101-stat-v1')))
            OR (NEW.source_kind='R102' AND EXISTS (SELECT 1 FROM public.r102_recommendations r
            WHERE r.id=NEW.source_id AND r.company_id=NEW.company_id AND r.equipment_id=NEW.equipment_id
            AND r.sensor_id=NEW.sensor_id AND r.target_measurement_id=NEW.measurement_id
            AND r.snapshot->>'status'='COMPUTED' AND r.snapshot->>'is_alert'='true')))
          THEN RAISE EXCEPTION 'ALERT_ACK_SOURCE_INVALID'; END IF;
          RETURN NEW;
        END $$;
        CREATE TRIGGER guard_alert_ack BEFORE INSERT OR UPDATE OR DELETE ON public.alert_acknowledgements
          FOR EACH ROW EXECUTE FUNCTION public.guard_alert_acknowledgement();
        CREATE FUNCTION public.reject_alert_ack_truncate() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'ALERT_ACKNOWLEDGEMENT_IMMUTABLE'; END $$;
        CREATE TRIGGER guard_alert_ack_truncate BEFORE TRUNCATE ON public.alert_acknowledgements
          FOR EACH STATEMENT EXECUTE FUNCTION public.reject_alert_ack_truncate();
        REVOKE ALL ON public.alert_acknowledgements FROM PUBLIC;
        REVOKE ALL ON FUNCTION public.guard_alert_acknowledgement() FROM PUBLIC;
        REVOKE ALL ON FUNCTION public.reject_alert_ack_truncate() FROM PUBLIC;
    """)


def downgrade(): raise RuntimeError('ALERT_ACK_RETENTION_REQUIRES_EXPLICIT_APPROVAL')
