"""Transactional primitives; caller owns authorization and commit."""
from sqlalchemy import select, text
from app.models.ingestion import IngestionSource, IngestionBatch, IngestionLine
from app.models.sensor import Sensor
from app.models.equipment import Equipment
from app.models.site import Site
from app.models.measurement import Measurement


class IngestionRepository:
    def __init__(self, db):
        self.db = db

    def source(self, source_id):
        return self.db.execute(select(IngestionSource).where(IngestionSource.id == source_id)
            .with_for_update().execution_options(populate_existing=True)).scalar_one_or_none()

    def sensors(self, identifiers, company_id):
        # All admission writers share these locks, independent of source identity.
        for identifier in sorted(set(identifiers)):
            self.db.execute(text('SELECT pg_advisory_xact_lock(71012, :id)'), {'id': identifier})
        rows = self.db.execute(select(Sensor).join(Equipment, Sensor.equipment_id == Equipment.id)
            .join(Site, Equipment.site_id == Site.id).where(Sensor.id.in_(identifiers), Site.company_id == company_id)
            .order_by(Sensor.id).with_for_update(read=True, of=(Sensor, Equipment, Site))
            .execution_options(populate_existing=True)).scalars().all()
        return {s.id: s for s in rows}

    def batch(self, source_id, key):
        return self.db.execute(select(IngestionBatch).where(IngestionBatch.source_id == source_id,
            IngestionBatch.batch_key == key)).scalar_one_or_none()

    def original(self, source_id, event_id):
        return self.db.execute(select(IngestionLine).where(IngestionLine.source_id == source_id,
            IngestionLine.event_id == event_id, IngestionLine.is_original.is_(True))).scalar_one_or_none()

    def historical(self, sensor_id, stamp):
        return self.db.execute(select(Measurement.id).where(Measurement.sensor_id == sensor_id,
            Measurement.timestamp == stamp).limit(1)).first() is not None

    def receipt(self, batch):
        lines = self.db.execute(select(IngestionLine).where(IngestionLine.batch_id == batch.id)
            .order_by(IngestionLine.position)).scalars().all()
        if (len(lines) != batch.row_count or sum(x.is_original for x in lines) != batch.inserted_count
                or len(lines) - sum(x.is_original for x in lines) != batch.repeated_count):
            raise ValueError('INGESTION_RECEIPT_INTEGRITY')
        return dict(schema_version='ingestion-v1', batch_id=batch.id, batch_key=batch.batch_key,
            source_id=batch.source_id, company_id=batch.company_id, state=batch.state,
            received_at=batch.received_at, retain_until=batch.retain_until,
            source_version=batch.source_version, counts=dict(total=batch.row_count,
                inserted=batch.inserted_count, repeated=batch.repeated_count, rejected=0),
            provenance=dict(channel=batch.payload.get('_transport', {}).get('channel', 'REST_JSON'),
                **({'actor':batch.payload['_actor'], 'csv_profile':batch.payload['_transport']['profile']} if '_transport' in batch.payload else {}), declared_origin=batch.source_config['data_origin'],
                qualification='NOT_QUALIFIED', mapping_version=1),
            lines=[dict(position=x.position, event_id=x.event_id, sensor_id=x.sensor_id,
                measurement_id=x.measurement_id, disposition='INSERTED' if x.is_original else 'REPEATED',
                measure=x.canonical_measure) for x in lines])
