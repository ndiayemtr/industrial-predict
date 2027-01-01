import { inject, Injectable } from '@angular/core';
import { map } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { requireMeasurementNumber } from '../measurements/utils/measurement-number';

export interface Mapping {
  sensor_ref: string;
  sensor_id: number;
  unit: string;
  sensor_name: string;
  site_id: number | null;
  site_name: string;
  equipment_id: number | null;
  equipment_name: string;
}
export interface Source {
  id: string;
  company_id: number;
  name: string;
  state: 'ACTIVE' | 'REVOKED';
  version: number;
  created_at: string;
  revoked_at: string | null;
  data_origin: 'synthetic_test' | 'declared_external';
  qualification: 'NOT_QUALIFIED';
  permissions: string[];
  access_mode?: 'API_CSV' | 'CSV_ONLY';
  mapping: Mapping[];
  limits: Record<string, number>;
}
export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
export interface SourcePage extends Page<Source> {
  can_manage: boolean;
  counts: { total: number; active: number; revoked: number };
}
export interface SourceResult {
  source: Source;
  can_manage: boolean;
  token?: string;
}
export interface Batch {
  channel?: 'REST_JSON' | 'CSV';
  id: string;
  source_id: string;
  source_name: string;
  batch_key: string;
  state: 'COMPLETED';
  received_at: string;
  row_count: number;
  inserted_count: number;
  repeated_count: number;
}
export interface BatchPage extends Page<Batch> {
  counts: { batches: number; inserted: number; repeated: number };
  only_completed_persisted: true;
}
export interface ReceiptLine {
  position: number;
  event_id: string;
  sensor_id: number;
  measurement_id: number;
  disposition: 'INSERTED' | 'REPEATED';
  measure: { observed_at: string; value: number; unit: string; quality: string };
  context: Mapping | null;
}
export interface ReceiptResult {
  source: Source;
  receipt: {
    batch_id: string;
    batch_key: string;
    company_id: number;
    source_id: string;
    received_at: string;
    retain_until: string;
    state: string;
    source_version: number;
    counts: { total: number; inserted: number; repeated: number; rejected: number };
    provenance: { declared_origin: string; qualification: string; channel?: 'REST_JSON' | 'CSV' };
    lines: ReceiptLine[];
  };
}
export interface Asset {
  id: number;
  name: string;
  unit?: string;
  status?: string;
}
export interface MeasurementProvenance {
  measurement_id: number;
  company_id: number;
  documented: boolean;
  provenance: null | {
    channel: 'REST_JSON' | 'CSV';
    source_id: string;
    source_name: string;
    source_state: 'ACTIVE' | 'REVOKED';
    batch_id: string;
    declared_origin: 'synthetic_test' | 'declared_external';
    qualification: 'NOT_QUALIFIED';
    received_at: string;
  };
}
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/;
function record(v: unknown): v is Record<string, any> {
  return !!v && typeof v === 'object' && !Array.isArray(v);
}
function integer(v: unknown) {
  return typeof v === 'number' && Number.isSafeInteger(v) && v >= 0;
}
export function validateIngestionResponse(
  value: unknown,
  company: number,
  secretAllowed = false,
): void {
  if (!record(value) || (!secretAllowed && 'token' in value))
    throw new TypeError('Réponse acquisition invalide');
  const source = (s: any) => {
    if (
      !record(s) ||
      !uuid.test(s['id']) ||
      s['company_id'] !== company ||
      !['ACTIVE', 'REVOKED'].includes(s['state']) ||
      typeof s['name'] !== 'string' ||
      !integer(s['version']) ||
      !Array.isArray(s['mapping']) ||
      !Array.isArray(s['permissions']) ||
      (s['access_mode'] !== undefined && !['API_CSV', 'CSV_ONLY'].includes(s['access_mode'])) ||
      (s['access_mode'] === 'CSV_ONLY' && s['permissions'].length !== 0)
    )
      throw new TypeError('Source invalide');
    for (const m of s['mapping'])
      if (
        !record(m) ||
        !integer(m['sensor_id']) ||
        typeof m['sensor_ref'] !== 'string' ||
        typeof m['sensor_name'] !== 'string'
      )
        throw new TypeError('Mapping invalide');
    if (s['access_mode'] === 'CSV_ONLY' && 'token' in value)
      throw new TypeError('Jeton interdit pour une source CSV');
    if ('secret_digest' in s || 'token' in s) throw new TypeError('Métadonnée privée interdite');
  };
  if (value['source']) source(value['source']);
  if (value['items']) {
    if (
      !Array.isArray(value['items']) ||
      !integer(value['total']) ||
      !integer(value['page']) ||
      !integer(value['pages'])
    )
      throw new TypeError('Page invalide');
    for (const item of value['items']) {
      if (!record(item) || (!integer(item['id']) && !uuid.test(item['id'])))
        throw new TypeError('Identifiant invalide');
      if ('mapping' in item && 'state' in item) source(item);
      else if ('company_id' in item && item['company_id'] !== company)
        throw new TypeError('Référence étrangère');
    }
  }
  if (value['receipt']) {
    const r = value['receipt'];
    if (
      !record(r) ||
      r['company_id'] !== company ||
      !Array.isArray(r['lines']) ||
      r['source_id'] !== value['source']['id']
    )
      throw new TypeError('Reçu invalide');
    if (r['lines'].length !== r['counts']?.total) throw new TypeError('Compteurs invalides');
    for (const line of r['lines'])
      if (
        !integer(line.measurement_id) ||
        line.measurement_id <= 0 ||
        typeof line.measure?.value !== 'number' ||
        !Number.isFinite(line.measure.value)
      )
        throw new TypeError('Ligne invalide');
  }
  if ('measurement_id' in value) {
    if (
      !integer(value['measurement_id']) ||
      value['measurement_id'] <= 0 ||
      value['company_id'] !== company ||
      typeof value['documented'] !== 'boolean'
    )
      throw new TypeError('Provenance invalide');
    const p = value['provenance'];
    if (value['documented']) {
      if (
        !record(p) ||
        !['REST_JSON', 'CSV'].includes(p['channel']) ||
        !uuid.test(p['source_id']) ||
        !uuid.test(p['batch_id']) ||
        typeof p['source_name'] !== 'string' ||
        !['synthetic_test', 'declared_external'].includes(p['declared_origin']) ||
        p['qualification'] !== 'NOT_QUALIFIED' ||
        !['ACTIVE', 'REVOKED'].includes(p['source_state']) ||
        !Number.isFinite(Date.parse(p['received_at']))
      )
        throw new TypeError('Provenance invalide');
    } else if (p !== null) throw new TypeError('Provenance historique inventée');
  }
  if (
    secretAllowed &&
    value['token'] !== undefined &&
    !/^ig1\.[0-9a-f-]{36}\.[A-Za-z0-9_-]{43}$/.test(value['token'])
  )
    throw new TypeError('Jeton invalide');
}

@Injectable({ providedIn: 'root' })
export class IngestionApiService {
  private readonly auth = inject(ProfessionalAuthService);
  csv<T>(action: 'preview' | 'confirm', body: unknown) {
    const company = this.auth.accessCompany()?.companyId;
    return this.auth
      .ingestionManagement('POST', '/api/v1/ingestion-management/csv/' + action, body)
      .pipe(
        map((value) => {
          if (
            !company ||
            this.auth.accessCompany()?.companyId !== company ||
            !record(value) ||
            value['company_id'] !== company
          )
            throw new TypeError('Contexte CSV modifié');
          validateIngestionResponse(value, company);
          if (
            action === 'preview' &&
            (!Array.isArray(value['errors']) ||
              !Array.isArray(value['preview']) ||
              typeof value['can_confirm'] !== 'boolean' ||
              !integer(value['rows']) ||
              !integer(value['expires_at']) ||
              value['rows'] > 1000 ||
              value['preview'].length > 10 ||
              value['errors'].length > 20 ||
              (value['can_confirm'] &&
                (typeof value['confirmation'] !== 'string' ||
                  !/^\d+\.[0-9a-f]{64}$/.test(value['confirmation']))))
          )
            throw new TypeError('Aperçu CSV invalide');
          if (action === 'preview') {
            for (const row of value['preview']) {
              requireMeasurementNumber(record(row) ? row['value'] : undefined);
            }
          }
          if (action === 'confirm' && !value['receipt']) throw new TypeError('Reçu CSV manquant');
          return value as T;
        }),
      );
  }
  call<T>(path: string, query: Record<string, string | number> = {}, body?: unknown) {
    const params = new URLSearchParams();
    for (const [k, v] of Object.entries(query)) if (v !== '') params.set(k, String(v));
    const company = this.auth.accessCompany()?.companyId;
    return this.auth
      .ingestionManagement(
        body === undefined ? 'GET' : 'POST',
        '/api/v1/ingestion-management/' + path + (params.size ? '?' + params : ''),
        body,
      )
      .pipe(
        map((value) => {
          if (!company || this.auth.accessCompany()?.companyId !== company)
            throw new TypeError('Contexte modifié');
          validateIngestionResponse(value, company, body !== undefined);
          if (!record(value)) throw new TypeError('Réponse invalide');
          if (
            ['sources', 'batches', 'catalogue', 'refusals'].includes(path) &&
            body === undefined &&
            !Array.isArray(value['items'])
          )
            throw new TypeError('Page manquante');
          if (path.startsWith('sources/') || body !== undefined) {
            if (!value['source'] || typeof value['can_manage'] !== 'boolean')
              throw new TypeError('Source manquante');
          }
          if (path === 'refusals' || path.startsWith('refusals/')) {
            if (value['company_id'] !== company) throw new TypeError('Entreprise du journal invalide');
            const rows = path === 'refusals' ? value['items'] : [value['refusal']];
            if (!Array.isArray(rows) || rows.length > 100) throw new TypeError('Journal invalide');
            for (const row of rows) {
              if (!record(row) || row['company_id'] !== company || !uuid.test(row['id']) ||
                  (row['source_id'] !== null && !uuid.test(row['source_id'])) ||
                  !['REST_JSON','CSV_PREVIEW','CSV_CONFIRM'].includes(row['channel']) ||
                  !integer(row['status']) || row['status'] < 400 || row['status'] > 599 ||
                  typeof row['code'] !== 'string' || !record(row['diagnostics']) ||
                  !Number.isFinite(Date.parse(row['received_at'])) || !Number.isFinite(Date.parse(row['retain_until'])))
                throw new TypeError('Refus invalide');
            }
            if (path.startsWith('refusals/') && value['refusal'].id !== path.split('/')[1])
              throw new TypeError('Détail du refus incorrect');
          }
          const csvCreation = path === 'sources' && record(body) && body['access_mode'] === 'CSV_ONLY';
          if (path === 'sources' && body !== undefined &&
              (value['source'].access_mode === 'CSV_ONLY') !== csvCreation)
            throw new TypeError('Mode de source incohérent');
          if (body !== undefined && !path.endsWith('/revoke') &&
              !csvCreation &&
              typeof value['token'] !== 'string')
            throw new TypeError('Jeton manquant');
          if (path.startsWith('batches/') && !value['receipt'])
            throw new TypeError('Reçu manquant');
          if (
            path.startsWith('measurements/') &&
            value['measurement_id'] !== Number(path.split('/')[1])
          )
            throw new TypeError('Mesure de provenance incorrecte');
          return value as T;
        }),
      );
  }
}
