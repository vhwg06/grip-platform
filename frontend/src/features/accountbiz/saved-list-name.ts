type SavedListNameInput={ok:true;name:string}|{ok:false;message:string};

/** Match Rust common::text_in/engagement::validate_name without native
 * maxlength truncation or JS trim's different whitespace definition. */
export function savedListNameText(value:string):string{
 return value.replace(/^\p{White_Space}+|\p{White_Space}+$/gu,'');
}
export function savedListNameInput(value:string):SavedListNameInput{
 const name=savedListNameText(value);
 if(value.includes('\0')||/[\uD800-\uDFFF]/u.test(value))return {ok:false,message:'Tên danh sách chứa ký tự không được hỗ trợ.'};
 if(!name)return {ok:false,message:'Vui lòng nhập tên danh sách.'};
 if(Array.from(name).length>80)return {ok:false,message:'Tên danh sách không được dài quá 80 ký tự.'};
 if(name.toLowerCase()==='đã lưu')return {ok:false,message:'Tên “Đã lưu” dành cho danh sách mặc định. Chọn tên khác.'};
 return {ok:true,name};
}
