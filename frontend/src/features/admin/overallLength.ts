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
