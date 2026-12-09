import { formatMeasurementUtc } from '../../measurements/utils/measurement-time';

export function maintenanceTime(raw:string|null):string {
 if(raw===null)return 'Non renseignée';
 if(/(Z|[+-]\d{2}:\d{2})$/.test(raw))return formatMeasurementUtc(raw).replace(/\.\d+(?= UTC$)/,'');
 const [date,sourceTime]=raw.split('T'),time=sourceTime.replace(/\.\d+$/,''),[year,month,day]=date.split('-');
 return `${day}/${month}/${year} à ${time} (fuseau non fourni)`;
}
// Expand the number's own decimal representation: no currency and no rounding.
function decimal(value:number):string {
 const [mantissa,exponent]=String(value).toLowerCase().split('e');
 if(exponent===undefined)return mantissa;
 const [whole,fraction='']=mantissa.split('.'),digits=whole+fraction,point=whole.length+Number(exponent);
 return point<=0?'0.'+'0'.repeat(-point)+digits:point>=digits.length?digits+'0'.repeat(point-digits.length):digits.slice(0,point)+'.'+digits.slice(point);
}
function canonical(value:string):string {
 const [whole,fraction='']=value.split('.');const tail=fraction.replace(/0+$/,'');
 return (whole.replace(/^0+(?=\d)/,'')||'0')+(tail?'.'+tail:'');
}
export function parseMaintenanceCost(raw:string):number|null {
 const value=raw.trim();if(!value)return null;
 if(!/^(?:(?:[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+|[0-9]+)(?:\.[0-9]+)?|\.[0-9]+)$/.test(value))
  throw new TypeError('Utilisez un montant positif ou nul, des groupes de trois chiffres et un point décimal (ex. 25 000.50).');
 const normalized=value.replace(/[ \u00a0\u202f]/g,''),number=Number(normalized);
 if(!Number.isFinite(number)||canonical(normalized)!==canonical(decimal(number)))
  throw new TypeError('Ce montant ne peut pas être transmis sans perte de précision.');
 return number;
}
export function maintenanceAmount(value:number|null):string {
 if(value===null)return 'Non renseigné';
 const [whole,fraction]=decimal(value).split('.');
 return whole.replace(/\B(?=(\d{3})+(?!\d))/g,'\u202f')+(fraction===undefined?'':','+fraction);
}
export function maintenanceMinutes(value:number|null):string { return value===null?'Non renseigné':`${maintenanceAmount(value)} min`; }
