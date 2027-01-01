import { ChangeDetectionStrategy, Component, DestroyRef, effect, inject, input, signal, untracked } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { NbAlertModule, NbCardModule, NbButtonModule } from '@nebular/theme';
import { Subscription } from 'rxjs';
import { IngestionApiService, Page, Source } from './ingestion-api.service';
import { diagnosticMessage, diagnosticField, ingestionMessages, refusalReason, refusalDiagnosticMessage } from './ingestion-diagnostics';
import { formatUtcDateTime } from '../../shared/utils/datetime-display';

export interface Refusal {
  id: string; company_id: number; source_id: string | null;
  channel: 'REST_JSON' | 'CSV_PREVIEW' | 'CSV_CONFIRM'; status: number; code: string;
  received_at: string; retain_until: string;
  diagnostics: { position?: number; field?: string; missing_columns?: string[]; total_errors?: number;
    errors?: {row?: number; position?: number; field?: string; code: string}[] };
}
@Component({
  selector: 'app-ingestion-refusals', standalone: true,
  imports: [FormsModule, NbButtonModule, NbAlertModule, NbCardModule], changeDetection: ChangeDetectionStrategy.OnPush,
  styleUrl: './ingestion-refusals.scss',
  templateUrl: './ingestion-refusals.component.html',
})
export class IngestionRefusalsComponent {
  readonly company = input.required<number>();
  readonly refresh = input(0);
  readonly sources = input<Source[]>([]);
  private readonly api = inject(IngestionApiService);
  readonly page = signal<Page<Refusal> | null>(null);
  readonly detail = signal<Refusal | null>(null);
  readonly busy = signal(false);
  readonly error = signal('');
  message(code:string, field?:string, columns?:unknown) { return diagnosticMessage(code,field,columns); }
  reason(code:string, columns?:unknown) { return refusalReason(code,columns); }
  detailMessage(row:Refusal) { return refusalDiagnosticMessage(row.code,row.diagnostics.field,row.diagnostics.missing_columns); }
  statusLabel(status:number) {
    const labels:Record<number,string> = {400:'Demande invalide',401:'Identité non authentifiée',403:'Autorisation refusée',404:'Ressource indisponible',408:'Délai de transmission dépassé',409:'Conflit d’acquisition',413:'Limite de taille dépassée',415:'Format non pris en charge',422:'Données non conformes',429:'Fréquence maximale atteinte'};
    return labels[status] ?? (status >= 500 ? 'Résultat d’admission non confirmé' : 'Acquisition refusée');
  }
  resetFilters() {
    this.source = this.start = this.end = this.channel = this.code = '';
    this.load();
  }
  field(name:string) { return diagnosticField(name); }
  readonly formatTime = formatUtcDateTime;
  readonly reasons = Object.keys(ingestionMessages).sort();
  source = ''; start = ''; end = ''; channel = ''; code = '';
  private request = new Subscription();
  private generation = 0;
  private lastCompany = 0;
  private applied: Record<string,string|number> = {};
  constructor() {
    effect(() => {
      const company = this.company(); this.refresh();
      untracked(() => {
        if (company !== this.lastCompany) {
          this.lastCompany = company;
          this.request.unsubscribe(); this.generation++;
          this.source = this.start = this.end = this.channel = this.code = '';
          this.page.set(null); this.detail.set(null); this.load();
        } else this.load(this.page()?.page ?? 1, false);
      });
    });
    inject(DestroyRef).onDestroy(() => {this.generation++; this.request.unsubscribe();});
  }
  channelLabel(channel: string) {return channel === 'REST_JSON' ? 'API' : channel === 'CSV_PREVIEW' ? 'Aperçu CSV' : 'Confirmation CSV';}
  sourceName(id: string | null) {return id ? this.sources().find(s => s.id === id)?.name || id : 'Source non identifiée dans ce contexte';}
  load(page = 1, applyFilters = page === 1) {
    const query: Record<string,string|number> = applyFilters ? {source_id:this.source,channel:this.channel,code:this.code} : {...this.applied};
    if (applyFilters) {
      for (const [key,value] of [['start_time',this.start],['end_time',this.end]]) {
        if (!value) continue;
        const stamp = new Date(value + 'Z');
        if (!Number.isFinite(stamp.getTime())) {this.error.set('Période UTC invalide.'); return;}
        query[key] = stamp.toISOString();
      }
      if (query['start_time'] && query['end_time'] && query['start_time'] >= query['end_time']) {this.error.set('La fin doit être postérieure au début.'); return;}
      this.applied = {...query};
    }
    this.fetch<Page<Refusal>>('refusals',{...query,page,page_size:20},v=>this.page.set(v));
  }
  open(id:string) {this.fetch<{refusal:Refusal}>('refusals/'+id,{},v=>this.detail.set(v.refusal));}
  private fetch<T>(path:string,query:Record<string,string|number>,next:(v:T)=>void) {
    this.request.unsubscribe(); this.detail.set(null); this.busy.set(true); this.error.set('');
    const generation=++this.generation;
    this.request=this.api.call<T>(path,query).subscribe({next:v=>{if(generation===this.generation) next(v);},
      error:()=>{if(generation===this.generation) {this.page.set(null); this.busy.set(false); this.error.set('Journal indisponible ou accès refusé. Actualisez et vérifiez vos permissions.');}},
      complete:()=>{if(generation===this.generation) this.busy.set(false);}});
  }
}
