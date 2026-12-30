export type LengthUnit='mm'|'cm';
export type OverallLength={value:number;unit:'mm'};
export type ProductMeasurements={overallLength:OverallLength|null};
export type MeasurementSnapshot={revision:number;measurements:ProductMeasurements};
/** Explicit null is a deliberate clear; blank input is not a deletion. */
export function overallLengthPayload(raw:string,unit:string,clear:boolean,hasExisting:boolean):{value:number;unit:LengthUnit}|null{
 if(clear){if(!hasExisting)throw Error('Chưa có chiều dài đã lưu để bỏ.');return null;}
 if(unit!=='mm'&&unit!=='cm')throw Error('Chọn đơn vị mm hoặc cm.');
 const value=Number(raw);
 if(!raw.trim()||!Number.isFinite(value)||value<0)throw Error('Nhập chiều dài hợp lệ, không âm.');
 return {value,unit};
}
