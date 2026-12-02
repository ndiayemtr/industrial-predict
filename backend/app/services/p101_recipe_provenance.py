"""Pinned synthetic recipe, never evidence of physical acquisition.

The operator pins a reviewed manifest at deployment. Every request rechecks its
bytes and the complete SQL window in the caller's read-only snapshot. No engine,
credential, request-supplied provenance or automatic import is accepted here.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re

from sqlalchemy import text
from app.p101_dev.contracts import DeclaredProvenance, EvidenceReference


class RecipeUnavailable(ValueError):
    def __init__(self):
        super().__init__('P101_RECIPE_PROVENANCE_UNAVAILABLE')


def require(value):
    if not value:
        raise RecipeUnavailable()


def instant(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00')) if isinstance(value, str) else value
    require(type(dt) is datetime and dt.utcoffset() == timedelta(0))
    return dt.astimezone(timezone.utc).isoformat(timespec='microseconds')


def row_digest(row):
    require(set(row) == {'sensor_id', 'timestamp', 'value', 'quality'})
    require(type(row['sensor_id']) is int and row['sensor_id'] > 0)
    require(type(row['value']) in (float, int) and math.isfinite(row['value']))
    require(row['quality'] == 'good')
    canonical = [row['sensor_id'], instant(row['timestamp']), float(row['value']).hex(), row['quality']]
    return hashlib.sha256(json.dumps(canonical, separators=(',', ':')).encode()).hexdigest()


def unique_object(pairs):
    require(len(dict(pairs)) == len(pairs))
    return dict(pairs)


class ThermalRecipeVerifier:
    def __init__(self, filename, sha256):
        self.path = Path(filename)
        require(self.path.is_absolute() and re.fullmatch('[0-9a-f]{64}', sha256) is not None)
        self.sha256 = sha256
        self._manifest()  # Refuse startup before any SQL resource is acquired.

    def _manifest(self):
        try:
            require(all(not p.is_symlink() and not p.is_junction() for p in (self.path, *self.path.parents)))
            with self.path.open('rb') as stream:
                data = stream.read(16385)
            require(len(data) <= 16384 and hashlib.sha256(data).hexdigest() == self.sha256)
            m = json.loads(data, object_pairs_hook=unique_object)
            require(set(m) == {'schema', 'source_id', 'synthetic', 'scope', 'sensor_type', 'unit', 'rows'})
            require(m['schema'] == 'p101-synthetic-recipe-v1' and m['synthetic'] is True)
            require(m['source_id'] == 'p101-dev-recipe-thermal-20261202')
            require(m['scope'] == {'company_id': 2, 'site_id': 3, 'equipment_id': 4, 'sensor_id': 5})
            require(m['sensor_type'] == 'temperature' and m['unit'] == '°C')
            require(type(m['rows']) is list and len(m['rows']) == 11)
            for row in m['rows']:
                require(set(row) == {'sensor_id', 'timestamp', 'value', 'quality', 'sha256'})
                require(row['sensor_id'] == 5 and row['sha256'] == row_digest({k:v for k,v in row.items() if k != 'sha256'}))
            dates = [datetime.fromisoformat(instant(r['timestamp'])) for r in m['rows']]
            require(all(b-a == timedelta(days=1) for a,b in zip(dates, dates[1:])))
            return m
        except Exception:
            raise RecipeUnavailable() from None

    def __call__(self, *, session, equipment_id, request, now):
        try:
            m = self._manifest()
            require({'equipment_id': equipment_id, 'company_id': request.company_id,
                     'site_id': request.site_id, 'sensor_id': request.sensor_id} == m['scope'])
            connection = session.connection()
            require(connection.dialect.name == 'postgresql')
            proof = connection.execute(text("SELECT current_setting('transaction_read_only'), current_setting('transaction_isolation')")).one()
            require(tuple(proof) == ('on', 'repeatable read'))
            chain = session.execute(text('''SELECT s.company_id,e.site_id,n.equipment_id,n.sensor_type,n.unit
                FROM public.sensors n JOIN public.equipments e ON e.id=n.equipment_id
                JOIN public.sites s ON s.id=e.site_id WHERE n.id=:sensor'''), {'sensor': request.sensor_id}).mappings().one()
            require(dict(chain) == {'company_id': 2, 'site_id': 3, 'equipment_id': 4,
                                    'sensor_type': m['sensor_type'], 'unit': m['unit']})
            start, end = [datetime.fromisoformat(instant(m['rows'][i]['timestamp'])) for i in (0, -1)]
            require(end <= request.cutoff_utc <= now)
            # Includes every candidate, not just the approved IDs; extra or duplicated
            # observations invalidate provenance rather than silently filtering them.
            rows = session.execute(text('''SELECT id,sensor_id,timestamp,value,quality FROM public.measurements
                WHERE sensor_id=:sensor AND timestamp>=:start AND timestamp<=:end
                ORDER BY timestamp,id LIMIT 12'''), {'sensor': request.sensor_id, 'start': start, 'end': end}).mappings().all()
            require(len(rows) == 11 and rows[-1]['id'] == request.target_measurement_id)
            require(len({r['id'] for r in rows}) == 11)
            require([row_digest({k:v for k,v in r.items() if k != 'id'}) for r in rows] == [r['sha256'] for r in m['rows']])
            return DeclaredProvenance(m['source_id'], m['schema'], True,
                (EvidenceReference('source_manifest', m['source_id'], self.sha256),))
        except Exception:
            raise RecipeUnavailable() from None
