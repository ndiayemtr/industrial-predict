import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { map } from 'rxjs';
import { parseAnalytics } from './analytics.model';

@Injectable({providedIn:'root'})
export class AnalyticsApiService {
  private readonly http=inject(HttpClient);
  read(company:number,query:Record<string,string>){
    let params=new HttpParams().set('company_id',company);
    for(const key of ['site_id','equipment_id','start_time','end_time'])if(query[key])params=params.set(key,query[key]);
    return this.http.get<unknown>('/api/v1/analytics',{params}).pipe(map(value=>parseAnalytics(value,company,query)));
  }
}
