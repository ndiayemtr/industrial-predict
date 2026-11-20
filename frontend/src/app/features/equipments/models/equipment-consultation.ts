import { InjectionToken, Signal } from '@angular/core';
import { EquipmentsState } from './equipments-state.model';

/** Optional company-wide read-only context for the existing business page. */
export interface EquipmentConsultation {
  equipmentState: Signal<EquipmentsState>;
  companyLabel: Signal<string>;
  siteLabel(siteId: number): string;
  refreshEquipments(): void;
}

export const EQUIPMENT_CONSULTATION = new InjectionToken<EquipmentConsultation>('Company equipment consultation');
