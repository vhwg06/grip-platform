/** Merchant-readable current technical evidence only. Never use this
 * presentation to reconstruct an editable value or a reference identity. */
type TechnicalEvidence={value:unknown;reference_name?:string|null};
const UNSET='Chưa có';
const UNAVAILABLE='Giá trị chưa xác nhận được';
function canonicalLengthLabel(value:unknown):string|undefined{
 if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).length!==2||!Object.hasOwn(value,'millimetres_scaled')||!Object.hasOwn(value,'scale'))return;
 const {millimetres_scaled:raw,scale}=value as {millimetres_scaled:unknown;scale:unknown};
 if(typeof raw!=='number'||!Number.isSafeInteger(raw)||raw<0||scale!==1_000_000)return;
 // Integer division avoids floating-point rounding at the largest safe
 // canonical values, preserving every stored micro-millimetre.
 const scaled=BigInt(raw),whole=scaled/1_000_000n,rest=scaled%1_000_000n;
 const fraction=rest.toString().padStart(6,'0').replace(/0+$/,'');
 return whole.toString()+(fraction?'.'+fraction:'')+' mm';
}
export function technicalValueLabel(kind:string,evidence:TechnicalEvidence|undefined):string{
 if(evidence===undefined)return UNSET;
 const value=evidence.value;
 if(kind==='number')return canonicalLengthLabel(value)??UNAVAILABLE;
 if(kind==='boolean')return typeof value==='boolean'?(value?'Có':'Không'):UNAVAILABLE;
 if(kind==='text')return typeof value==='string'&&value.trim()?value:UNAVAILABLE;
 if(kind==='enum'||kind==='master_reference'){
  // The authoritative read includes the retained human-readable label even
  // after retirement. Never substitute a code, UUID or guessed lookup.
  const label=evidence.reference_name;
  return typeof value==='string'&&value.trim()&&typeof label==='string'&&label.trim()?label:UNAVAILABLE;
 }
 return UNAVAILABLE;
}
