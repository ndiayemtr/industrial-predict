import { diagnosticMessage, diagnosticField, safeIngestionDetail, refusalReason, refusalDiagnosticMessage, ingestionMessages } from './ingestion-diagnostics';

describe('Confidential ingestion diagnostics', () => {
  it.each(['sensor_ref','observed_at','value','unit','quality'])('names the missing public column %s',column=>{
    const safe=safeIngestionDetail(422,{detail:{code:'CSV_HEADERS_INVALID',missing_columns:[column],message:'PRIVATE'}})!;
    expect(diagnosticMessage(String(safe['code']),undefined,safe['missing_columns']))
      .toBe(`La colonne obligatoire “${column}” est manquante dans le fichier CSV.`);
    expect(JSON.stringify(safe)).not.toContain('PRIVATE');
  });
  it('handles several missing columns and rejects arbitrary or malformed header metadata',()=>{
    expect(diagnosticMessage('CSV_HEADERS_INVALID',undefined,['quality','value'])).toContain('“value”, “quality”');
    for(const value of [['PRIVATE'],['value','PRIVATE'],['value','value'],[],null,'value',Array(6).fill('value')]){
      const safe=safeIngestionDetail(422,{detail:{code:'CSV_HEADERS_INVALID',missing_columns:value}})!;
      expect(safe['missing_columns']).toBeUndefined();
      expect(diagnosticMessage('CSV_HEADERS_INVALID',undefined,value)).toContain('Les colonnes sont absentes');
    }
    for(const status of [401,403,404,503]){
      expect(safeIngestionDetail(status,{detail:{code:'CSV_HEADERS_INVALID',missing_columns:['value']}})!['missing_columns']).toBeUndefined();
    }
    expect(safeIngestionDetail(422,{detail:{code:'CSV_NUMBER_FORMAT',missing_columns:['value']}})!['missing_columns']).toBeUndefined();
  });
  it('explains required value/quality without treating missing quality or zero as null',()=>{
    expect(diagnosticMessage('CSV_NUMBER_FORMAT','value')).toContain('vide ou null ne signifie pas zéro');
    expect(diagnosticMessage('CSV_CANONICAL_INVALID','quality')).toContain('zéro reste une valeur valide');
    expect(diagnosticMessage('CSV_HEADERS_INVALID')).toContain('obligatoires');
  });
  it('explains numeric CSV refusals in French without changing wire codes',()=>{
    expect(diagnosticMessage('CSV_NUMBER_FORMAT','value')).toContain('NaN');
    expect(diagnosticMessage('CSV_CANONICAL_INVALID','value')).toContain('double précision');
    expect(diagnosticMessage('CSV_CANONICAL_INVALID','observed_at')).not.toContain('perte de précision entière');
  });
  it('translates known codes and fields without changing backend keys', () => {
    expect(diagnosticField('sensor_ref')).toBe('Référence du capteur');
    expect(diagnosticField('observed_at')).toBe('Date d’observation');
    expect(diagnosticMessage('CSV_NUMBER_FORMAT')).toContain('séparateur décimal');
    expect(diagnosticMessage('INGESTION_EVENT_CONFLICT')).toContain('identifiant d’événement');
  });
  it('never reflects unknown server messages, fields or submitted values', () => {
    const body = { detail: { code: '<PRIVATE>', message: 'PRIVATE', token: 'PRIVATE',
      errors: [{ row: 2, field: 'PRIVATE', code: 'CSV_NUMBER_FORMAT', input: 'PRIVATE' }] } };
    expect(JSON.stringify(safeIngestionDetail(422, body))).not.toContain('PRIVATE');
    expect(diagnosticField('PRIVATE')).toBe('Donnée');
    expect(diagnosticMessage('PRIVATE')).not.toContain('PRIVATE');
  });
  it.each([401, 403, 404])('only preserves allowlisted code/correlation on HTTP %s', status => {
    const detail = safeIngestionDetail(status, { detail: {
      code: 'INGESTION_SENSOR_NOT_AUTHORIZED', company_id: 999, sensor_name: 'PRIVATE',
      correlation_id: '00000000-0000-0000-0000-000000000001',
      errors: [{ row: 2, field: 'sensor_ref', code: 'INGESTION_SENSOR_NOT_AUTHORIZED' }],
    } });
    expect(detail).toEqual({ code: 'INGESTION_SENSOR_NOT_AUTHORIZED', correlation_id: '00000000-0000-0000-0000-000000000001' });
  });
  it('bounds error diagnostics and rejects malformed row or correlation metadata', () => {
    const error = { row: 2, field: 'value', code: 'CSV_NUMBER_FORMAT' };
    expect((safeIngestionDetail(422, { detail: { errors: Array(30).fill(error) } })!['errors'] as unknown[]).length).toBe(20);
    const detail = safeIngestionDetail(422, { detail: { correlation_id: 'PRIVATE',
      errors: [null, { ...error, row: -1 }, { ...error, row: 1002 }, { ...error, code: 'PRIVATE' }] } });
    expect(detail).toEqual({ errors: [] });
  });
});


describe('ING-REFUS-01-FIX-01 display vocabulary',()=>{
  it('provides a short label for each public motif and rejects an unproved missing-column claim',()=>{
    for(const code of Object.keys(ingestionMessages)) {
      expect(refusalReason(code)).not.toBe('Acquisition refusée');expect(refusalReason(code).length).toBeLessThan(50);
    }
    expect(refusalReason('CSV_HEADERS_INVALID',['quality'])).toBe('Colonnes obligatoires manquantes');
    for(const columns of [[],null,['quality','PRIVATE'],['quality','quality'],'quality'])expect(refusalReason('CSV_HEADERS_INVALID',columns)).toBe('Colonnes CSV non conformes');
    expect(refusalReason('CSV_VALIDATION_FAILED',['quality'])).toBe('Données non conformes');
  });
  it('translates all five public CSV columns while preserving their exact technical names',()=>{
    const message=refusalDiagnosticMessage('CSV_HEADERS_INVALID',undefined,['sensor_ref','observed_at','value','unit','quality']);
    for(const label of ['Référence du capteur (sensor_ref)','Date d’observation (observed_at)','Valeur (value)','Unité (unit)','Qualité (quality)'])expect(message).toContain(label);
    expect(refusalDiagnosticMessage('CSV_HEADERS_INVALID',undefined,['PRIVATE'])).not.toContain('PRIVATE');
  });
});
