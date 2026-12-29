import { isMeasurementNumber, requireMeasurementNumber } from './measurement-number';
import { formatMeasurementValue } from './measurement-display';

describe('B-MES-02 finite binary64 values without coercion or display rounding',()=>{
  it('distinguishes null, omission and zero without a replacement',()=>{
    expect(()=>requireMeasurementNumber(null)).toThrow(/nulle/);
    expect(()=>requireMeasurementNumber(undefined)).toThrow(/absente/);
    expect(()=>requireMeasurementNumber(0)).not.toThrow();
    expect(()=>requireMeasurementNumber(-0)).not.toThrow();
  });
  it.each([0,-0,0.1,42.125,1.2345678901234567,Number.MIN_VALUE,Number.MAX_VALUE,2**53+2])('preserves %s',value=>{
    expect(isMeasurementNumber(value)).toBe(true);
    expect(formatMeasurementValue(value)).toBe(Object.is(value,-0)?'-0':String(value).replace('.',','));
  });
  it.each([NaN,Infinity,-Infinity,true,false,'42.125',null,undefined])('never coerces or displays invalid %s as a numeric result',value=>{
    expect(isMeasurementNumber(value)).toBe(false);
    expect(formatMeasurementValue(value as number)).toBe('Valeur numérique invalide');
  });
});
