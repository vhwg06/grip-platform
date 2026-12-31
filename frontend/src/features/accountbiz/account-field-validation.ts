type AccountInput<T>={ok:true;fields:T}|{ok:false;message:string};

// Rust text_in counts Unicode scalar values after White_Space trimming. Native
// HTML maxlength counts UTF-16 code units; live Account uses this contract.
function canonicalText(value:string):string{return value.replace(/^\p{White_Space}+|\p{White_Space}+$/gu,'');}
function validText(value:string,min:number,max:number):boolean{
 const count=Array.from(canonicalText(value)).length;
 return count>=min&&count<=max&&!value.includes('\0')&&!/[\uD800-\uDFFF]/u.test(value);
}
export function accountProfileInput(display_name:string,phone:string):AccountInput<{display_name:string;phone:string}>{
 if(!canonicalText(display_name))return {ok:false,message:'Vui lòng nhập họ tên.'};
 if(!validText(display_name,1,120)||!validText(phone,0,24))return {ok:false,message:'Kiểm tra họ tên và số điện thoại.'};
 return {ok:true,fields:{display_name:canonicalText(display_name),phone:canonicalText(phone)}};
}
export function accountAddressInput(label:string,contact:string,address:string):AccountInput<{label:string;contact:string;address:string}>{
 if(!canonicalText(label)||!canonicalText(contact)||!canonicalText(address))return {ok:false,message:'Nhập tên, người nhận và địa chỉ.'};
 if(!validText(label,1,60)||!validText(contact,1,120)||!validText(address,1,300))return {ok:false,message:'Kiểm tra tên địa chỉ, người nhận và địa chỉ.'};
 return {ok:true,fields:{label:canonicalText(label),contact:canonicalText(contact),address:canonicalText(address)}};
}
