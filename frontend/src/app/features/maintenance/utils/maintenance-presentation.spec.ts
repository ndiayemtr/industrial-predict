import { maintenanceAmount,maintenanceMinutes,maintenanceTime,parseMaintenanceCost } from './maintenance-presentation';
describe('Maintenance presentation without currency or precision loss',()=>{
 it.each([['25 000',25000],['25\u00a0000.50',25000.5],['25\u202f000.123456',25000.123456],['0',0],['.000001',0.000001],['',null]])('normalizes %s into the numeric API contract',(raw,value)=>expect(parseMaintenanceCost(raw)).toBe(value));
 it.each(['2 50','25 00','1,234','25,50','1.234,56','-1','NaN','Infinity','1e3','1\t000','9007199254740993','0.10000000000000001','1'.repeat(310)])('rejects invalid, ambiguous or lossy %s',raw=>expect(()=>parseMaintenanceCost(raw)).toThrow(TypeError));
 it.each([[25000,'25\u202f000'],[123456.789012,'123\u202f456,789012'],[0,'0'],[0.000000000000000000000001,'0,000000000000000000000001'],[null,'Non renseigné']])('formats %s without rounding',(value,expected)=>expect(maintenanceAmount(value)).toBe(expected));
 it('labels declared minutes without deriving an execution duration',()=>{expect(maintenanceMinutes(60)).toBe('60 min');expect(maintenanceMinutes(null)).toBe('Non renseigné');});
 it('keeps naive dates distinguishable and offset dates in UTC while hiding fractions in business text',()=>{
  expect(maintenanceTime('2026-12-08T17:30:00.123456+01:00')).toBe('08/12/2026 à 16:30:00 UTC');
  expect(maintenanceTime('2026-12-08T16:30:00.123456')).toBe('08/12/2026 à 16:30:00 (fuseau non fourni)');expect(maintenanceTime(null)).toBe('Non renseignée');
  expect(maintenanceTime('2026-12-08T23:59:59.999999Z')).toBe('08/12/2026 à 23:59:59 UTC');
 });
});
