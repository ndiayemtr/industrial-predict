import type { DashboardScope, DashboardPeriod, RatioKPI, CategoryCount, EquipmentStatusSummary,
  OpenMaintenanceSummary, OverdueMaintenanceSummary, CompletedMaintenanceSummary, CorrectiveMaintenanceSummary,
  CoverageSummary, DowntimeSummary, SensorCoverageSummary, MeasurementActivitySummary, MeasurementQualitySummary,
  DailyMeasurementCount } from '../dashboard/models/dashboard.model';
import { measurementInstant, measurementUtcParts } from '../measurements/utils/measurement-time';

export const analyticsPermissions = ['companies:read', 'assets:read', 'measurements:read', 'predictions:read'];
export interface MeanKPI { value: number|null; valid_values: number; eligible_records: number; coverage: RatioKPI; unit: 'seconds'; }
export interface AnalyticsRead {
  scope: DashboardScope; period: DashboardPeriod; equipment: EquipmentStatusSummary;
  signals: { total:number; anomaly:number; action_required:number; insufficient_data:number };
  alerts: { total:number; new:number; acknowledged:number; acknowledgement_ratio:RatioKPI; acknowledgement_delay:MeanKPI; severity:CategoryCount[]; daily:DailyMeasurementCount[] };
  maintenance: { open:OpenMaintenanceSummary; overdue:OverdueMaintenanceSummary; completed:CompletedMaintenanceSummary; corrective:CorrectiveMaintenanceSummary; duration:MeanKPI; r102_conversion:RatioKPI; daily:DailyMeasurementCount[] };
  effectiveness: { completed_total:number; eligible:number; evaluated:number; not_evaluated:number; coverage:RatioKPI; outcomes:CategoryCount[]; global_effectiveness_rate:null; interpretation:string };
  documentation: { downtime:DowntimeSummary; cost_coverage:CoverageSummary; currency:null };
  data: { sensor_coverage:SensorCoverageSummary; activity:MeasurementActivitySummary; quality:MeasurementQualitySummary; analysis_coverage:RatioKPI; provenance:CategoryCount[] };
  ranking: {id:number;name:string;code:string;site_id:number;alerts:number}[];
  ranked_equipment_total:number; ranking_limit:number;
  sites:{id:number;name:string}[];equipments:{id:number;name:string;site_id:number}[];limitations:string[];
}
export function parseAnalytics(value: unknown, company:number, query:Record<string,string>):AnalyticsRead {
  const a=value as AnalyticsRead;
  const count=(n:unknown)=>Number.isSafeInteger(n)&&Number(n)>=0;
  const ratio=(r:RatioKPI)=>r&&count(r.numerator)&&count(r.denominator)&&r.numerator<=r.denominator
    &&(r.denominator===0?r.percentage===null:typeof r.percentage==='number'&&Math.abs(r.percentage-r.numerator/r.denominator*100)<1e-9);
  const categories=(items:CategoryCount[])=>Array.isArray(items)&&items.every(i=>typeof i.value==='string'&&count(i.count));
  try {
    const finite=(v:unknown):boolean=>typeof v==='number'?Number.isFinite(v)&&v>=0:Array.isArray(v)?v.every(finite):v!==null&&typeof v==='object'?Object.values(v).every(finite):true;
    if(!finite(a))throw 0;
    if (!a || a.scope.company_id!==company || a.scope.site_id!==(query['site_id']?Number(query['site_id']):null)
      ||a.scope.equipment_id!==(query['equipment_id']?Number(query['equipment_id']):null)
      ||measurementInstant(a.period.start_time)!==measurementInstant(query['start_time'])
      ||measurementInstant(a.period.end_time)!==measurementInstant(query['end_time'])
      ||measurementInstant(a.period.calculated_at)<measurementInstant(a.period.end_time))throw 0;
    if(![a.equipment.operational_ratio,a.alerts.acknowledgement_ratio,a.alerts.acknowledgement_delay.coverage,
      a.maintenance.corrective.ratio,a.maintenance.duration.coverage,a.maintenance.r102_conversion,a.effectiveness.coverage,
      a.documentation.downtime.coverage.ratio,a.documentation.cost_coverage.ratio,a.data.sensor_coverage.coverage,
      a.data.activity.active_sensors_reporting_ratio,a.data.quality.good_ratio,a.data.analysis_coverage].every(ratio))throw 0;
    for(const m of [a.alerts.acknowledgement_delay,a.maintenance.duration])if(!count(m.valid_values)||!count(m.eligible_records)
      ||m.unit!=='seconds'||(m.valid_values===0?m.value!==null:typeof m.value!=='number'||!Number.isFinite(m.value)||m.value<0))throw 0;
    if(![a.alerts.severity,a.equipment.distribution,a.maintenance.completed.types.distribution,a.effectiveness.outcomes,a.data.quality.distribution,a.data.provenance].every(categories)
      ||a.alerts.total!==a.alerts.new+a.alerts.acknowledged||a.alerts.severity.reduce((n,i)=>n+i.count,0)!==a.alerts.total
      ||a.effectiveness.eligible!==a.effectiveness.evaluated+a.effectiveness.not_evaluated
      ||a.effectiveness.outcomes.reduce((n,i)=>n+i.count,0)!==a.effectiveness.evaluated
      ||a.effectiveness.global_effectiveness_rate!==null||a.documentation.currency!==null)throw 0;
    const expected:string[]=[];const day=new Date(measurementUtcParts(query['start_time']).date+'T00:00:00Z');
    while(measurementInstant(day.toISOString())<measurementInstant(query['end_time'])&&expected.length<=366){expected.push(day.toISOString().slice(0,10));day.setUTCDate(day.getUTCDate()+1);}
    for(const [days,total] of [[a.alerts.daily,a.alerts.total],[a.maintenance.daily,a.maintenance.completed.total]] as const){
      if(!Array.isArray(days)||days.length>366||days.reduce((n,i)=>n+i.count,0)!==total
        ||days.length!==expected.length||days.some((v,i)=>v.date!==expected[i]||!count(v.count)))throw 0;
    }
    if(!Array.isArray(a.ranking)||!count(a.ranking_limit)||a.ranking.length>a.ranking_limit||a.ranking.some(r=>!count(r.id)||r.id===0||!count(r.alerts))
      ||!Array.isArray(a.sites)||!Array.isArray(a.equipments)||!Array.isArray(a.limitations))throw 0;
    return a;
  } catch { throw new TypeError('Réponse Analytics incohérente ou hors périmètre.'); }
}
