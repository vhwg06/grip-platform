/** Fixed attributes use the typed length registry, with millimetres as canonical storage. */
export function fixedLengthPayload(raw:string,unit:string):{amount:number;unit:'mm'|'cm'}{
 if(unit!=='mm'&&unit!=='cm')throw Error('Chọn đơn vị mm hoặc cm.');
 const value=raw.trim();
 if(!/^(?:\d+(?:\.\d{0,6})?|\.\d{1,6})$/.test(value))throw Error('Nhập độ dài không âm, tối đa 6 chữ số thập phân.');
 const amount=Number(value);
 if(!Number.isFinite(amount))throw Error('Độ dài không hợp lệ.');
 return {amount,unit};
}
