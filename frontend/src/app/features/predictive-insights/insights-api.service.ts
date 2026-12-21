import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map } from 'rxjs';
import { MonitoringDetail } from '../equipment-monitoring/monitoring.model';

export type Condition = 'STATISTICAL_DEVIATION' | 'NO_DEVIATION_OBSERVED' | 'INDETERMINATE';
type Capability = { status: 'NOT_QUALIFIED' | 'DESCRIPTIVE_ONLY'; reason: string };
export type Capabilities = Record<'failure_risk' | 'health_score' | 'rul', Capability>;
export interface InsightEquipment {
  id: number; name: string; code: string; site_id: number; site_name: string;
  action_required: boolean; condition: Condition; sensors_total: number;
  sensors_with_measurement: number; sensors_currently_analyzed: number; coverage_gap: boolean;
}
export interface InsightPage {
  company_id: number; evaluated_at: string; capabilities: Capabilities; items: InsightEquipment[];
  sites: { id: number; name: string }[];
  indicators: { total: number; action_required: number; statistical_deviation: number; coverage_gap: number };
  page: number; page_size: number; pages: number;
}
type Measurement = { id: number; measured_at: string; age_seconds: number; quality: string; finite_value: boolean };
type Coverage = { numerator: number; denominator: number; ratio: number | null };
export interface InsightDetail {
  company_id: number; equipment: InsightEquipment; capabilities: Capabilities;
  observable_condition: {
    rules_version: 'pi-ml-07-a-v1'; evaluated_at: string; witnesses_per_sensor_limit: number;
    data_coverage: {
      operational_freshness: 'NOT_QUALIFIED'; supported_sensors: Coverage;
      sensors_with_measurement: Coverage; sensors_with_analysis: Coverage; latest_measurements_analyzed: Coverage;
      latest_measurement_quality_counts: Record<string, number>;
    };
    sensors: {
      sensor_id: number; unit: string; supported: boolean; condition: Condition; reasons: string[];
      latest_measurement: Measurement | null; latest_analyzed_measurement: Measurement | null;
      evidence: {
        availability: string; contradictory: boolean; operational_eligible: false;
        witness_total: number; alert_witness_total: number; older_witness_total: number;
        witnesses: {
          source: 'P101' | 'R102'; id: number; protocol_version: string | null;
          predicted_at: string | null; recorded_at: string; is_alert: boolean;
          provenance: string; operational_exclusions: string[];
        }[];
      };
    }[];
    maintenance_context: { action_required: boolean; recommendation_total: number; intervention_total: number };
  };
  observations: { measurement_id: number; sensor_id: number; alert_id: number | null }[];
  actions: { maintenance_ids: number[]; recommendation_ids: number[]; truncated: boolean };
  recommendations: MonitoringDetail['recommendations'];
  interventions: MonitoringDetail['interventions'];
}

function assertCapabilities(capabilities: Capabilities): void {
  if (capabilities?.failure_risk?.status !== 'NOT_QUALIFIED' ||
      capabilities?.rul?.status !== 'NOT_QUALIFIED' ||
      capabilities?.health_score?.status !== 'DESCRIPTIVE_ONLY') {
    throw new TypeError('Qualification Predictive Insights non reconnue.');
  }
}

@Injectable({ providedIn: 'root' })
export class InsightsApiService {
  private readonly http = inject(HttpClient);
  private readonly endpoint = '/api/v1/predictive-insights';

  list(company: number, filters: { site_id?: string; equipment_id?: string; page: string }) {
    let params = new HttpParams().set('company_id', company).set('page_size', 20);
    for (const [key, value] of Object.entries(filters)) if (value) params = params.set(key, value);
    return this.http.get<InsightPage>(this.endpoint, { params }).pipe(map(data => {
      if (data.company_id !== company || !Array.isArray(data.items) || !Array.isArray(data.sites)) {
        throw new TypeError('Périmètre Predictive Insights incohérent.');
      }
      assertCapabilities(data.capabilities);
      return data;
    }));
  }

  detail(company: number, equipment: number) {
    return this.http.get<InsightDetail>(`${this.endpoint}/${equipment}`, { params: { company_id: company } }).pipe(map(data => {
      if (data.company_id !== company || data.equipment?.id !== equipment ||
          data.observable_condition?.rules_version !== 'pi-ml-07-a-v1' ||
          data.observable_condition?.data_coverage?.operational_freshness !== 'NOT_QUALIFIED') {
        throw new TypeError('Détail Predictive Insights incohérent.');
      }
      assertCapabilities(data.capabilities);
      return data;
    }));
  }
}
