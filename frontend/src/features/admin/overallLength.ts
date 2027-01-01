import type {ProductMeasurements} from '../../lib/catalogMeasurements';
import {fixedLengthPayload} from './fixedLength.ts';
export type LengthUnit='mm'|'cm';
export type MeasurementSnapshot={revision:number;measurements:ProductMeasurements};
/** Explicit null is a deliberate clear; blank input is not a deletion. */
export function overallLengthPayload(raw:string,unit:string,clear:boolean,hasExisting:boolean):{value:number;unit:LengthUnit}|null{
 if(clear){if(!hasExisting)throw Error('Chưa có chiều dài đã lưu để bỏ.');return null;}
 if(unit!=='mm'&&unit!=='cm')throw Error('Chọn đơn vị mm hoặc cm.');
 const value=Number(raw);
 if(!raw.trim()||!Number.isFinite(value)||value<0)throw Error('Nhập chiều dài hợp lệ, không âm.');
 // Validate the parsed numeric value against the same decimal registry as
 // fixed attributes; equivalent input representations still normalize first.
 const length=fixedLengthPayload(String(value),unit);
 return {value:length.amount,unit:length.unit};
}

/** Compare a known command with its canonical mm response without floating
 * point multiplication changing the last accepted decimal digit. */
export function canonicalOverallLength(value:ReturnType<typeof overallLengthPayload>):ProductMeasurements['overallLength']{
 if(value===null)return null;
 const [whole,fraction='']=String(value.value).split('.');
 const scaled=(BigInt(whole||'0')*1_000_000n+BigInt(fraction.padEnd(6,'0')))*(value.unit==='cm'?10n:1n);
 if(scaled>9_223_372_036_854_775_807n)throw Error('Chiều dài vượt giới hạn cho phép.');
 const text=String(scaled/1_000_000n)+'.'+String(scaled%1_000_000n).padStart(6,'0');
 return {value:Number(text),unit:'mm'};
}
export function measurementSnapshotValid(v:unknown):v is MeasurementSnapshot{
 if(!v||typeof v!=='object')return false;
 const x=v as Partial<MeasurementSnapshot>,m=x.measurements;
 if(typeof x.revision!=='number'||!Number.isSafeInteger(x.revision)||x.revision<0||!m||typeof m!=='object'||!Object.hasOwn(m,'overallLength'))return false;
 const length=m.overallLength;
 return length===null||!!length&&length.unit==='mm'&&typeof length.value==='number'&&Number.isFinite(length.value)&&length.value>=0;
}
export function measurementMatches(v:MeasurementSnapshot,revision:number,expected:ProductMeasurements['overallLength']):boolean{
 if(!measurementSnapshotValid(v)||v.revision!==revision)return false;
 const actual=v.measurements.overallLength;
 return expected===null?actual===null:!!actual&&actual.unit===expected.unit&&actual.value===expected.value;
}
export type MeasurementParentRequest={productId:string;previousRevision:number;revision:number;confirmedWrite:boolean};
