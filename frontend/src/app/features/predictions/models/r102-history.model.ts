import { identityKeys } from '../../../shared/identity/user-identity';
import { authExactKeys, authJsonRecord } from '../../auth/professional-auth.model';
import { P101AnalysisRequest, P101AnalysisResponse, parseP101Response } from './p101-analysis.model';
import { measurementInstant } from '../../measurements/utils/measurement-time';

export type R102Operation = { kind: 'list'; page: number } | { kind: 'detail'; id: number }
  | { kind: 'record'; body: { analysis: P101AnalysisRequest; expected_business_sha256: string } };
export interface R102Record {
  id: number; company_id: number; equipment_id: number; sensor_id: number; target_measurement_id: number;
  rule_id: string; rule_version: string; synthetic: boolean; author_label?: string | null; author_user_id: number; recorded_at: string;
  snapshot: P101AnalysisResponse;
}
export interface R102Page { items: R102Record[]; total: number; page: number; page_size: number; pages: number; }
export interface R102Result { created: boolean; record: R102Record; }
const id = (v: unknown): v is number => typeof v === 'number' && Number.isSafeInteger(v) && v > 0 && v <= 2147483647;

export function parseR102Record(value: unknown, company: number, equipment: number): R102Record {
  if (!authJsonRecord(value) || !identityKeys(value, ['id','company_id','equipment_id','sensor_id','target_measurement_id',
    'rule_id','rule_version','synthetic','author_user_id','recorded_at','snapshot'], 'author_label')
    || ![value['id'],value['sensor_id'],value['target_measurement_id'],value['author_user_id']].every(id)
    || value['company_id'] !== company || value['equipment_id'] !== equipment
    || value['rule_id'] !== 'R102-THERMAL-P101' || value['rule_version'] !== '1.0.0'
    || typeof value['synthetic'] !== 'boolean' || typeof value['recorded_at'] !== 'string'
    || !/(?:Z|\+00:00)$/.test(value['recorded_at'])) throw new TypeError('Historique R102 invalide.');
  measurementInstant(value['recorded_at']);
  const target = value['target_measurement_id'];
  if (!id(target)) throw new TypeError('Cible R102 invalide.');
  const snapshot = parseP101Response(value['snapshot'], equipment, target);
  if (snapshot.status !== 'COMPUTED' || snapshot.recommendation?.status !== 'RECOMMENDED'
    || snapshot.synthetic !== value['synthetic'] || snapshot.recommendation.evidence['sensor_id'] !== value['sensor_id']
    || typeof snapshot.recommendation.evidence['business_sha256'] !== 'string'
    || !/^[a-f0-9]{64}$/.test(snapshot.recommendation.evidence['business_sha256'])) throw new TypeError('Instantané R102 incohérent.');
  return { ...('author_label' in value ? {author_label: value['author_label'] as string | null} : {}), id: Number(value['id']), company_id: company, equipment_id: equipment, sensor_id: Number(value['sensor_id']),
    target_measurement_id: target, author_user_id: Number(value['author_user_id']), rule_id: value['rule_id'],
    rule_version: value['rule_version'], synthetic: value['synthetic'], recorded_at: value['recorded_at'], snapshot };
}
export function parseR102Result(value: unknown, company: number, equipment: number): R102Result {
  if (!authJsonRecord(value) || !authExactKeys(value,['created','record']) || typeof value['created'] !== 'boolean') throw new TypeError('Enregistrement non confirmé.');
  return { created: value['created'], record: parseR102Record(value['record'],company,equipment) };
}
export function parseR102Page(value: unknown, company: number, equipment: number, page: number): R102Page {
  if (!authJsonRecord(value) || !authExactKeys(value,['items','total','page','page_size','pages'])
    || value['page'] !== page || value['page_size'] !== 20 || !Array.isArray(value['items'])
    || typeof value['total'] !== 'number' || !Number.isSafeInteger(value['total']) || value['total'] < 0
    || value['pages'] !== Math.ceil(value['total']/20) || value['items'].length !== Math.min(20, Math.max(0,value['total']-(page-1)*20))) throw new TypeError('Pagination R102 invalide.');
  const items = value['items'].map(row=>parseR102Record(row,company,equipment));
  if (new Set(items.map(row=>row.id)).size !== items.length) throw new TypeError('Doublons dans la page R102.');
  return {items,total:value['total'],page,page_size:20,pages:Math.ceil(value['total']/20)};
}
