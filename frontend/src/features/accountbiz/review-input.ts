export type ReviewInputField='rating'|'title'|'body';
export type ReviewInputErrors=Partial<Record<ReviewInputField,string>>;
type ReviewFields={rating:number;title:string;body:string};
type ReviewInput={ok:true;fields:ReviewFields}|{ok:false;errors:ReviewInputErrors};

// Match backend common::text_in: Rust trim's Unicode White_Space semantics,
// then count Unicode scalar values, not UTF-16 code units. Never normalize or
// truncate the actual text; reject unsupported code units before JSON transport.
const canonicalText=(value:string)=>value.replace(/^\p{White_Space}+|\p{White_Space}+$/gu,'');
const unsupported=(value:string)=>value.includes('\0')||/[\uD800-\uDFFF]/u.test(value);
const scalarLength=(value:string)=>Array.from(value).length;

export function reviewInput(rating:number,title:string,body:string):ReviewInput{
 const cleanTitle=canonicalText(title),cleanBody=canonicalText(body),errors:ReviewInputErrors={};
 if(!Number.isInteger(rating)||rating<1||rating>5)errors.rating='Chọn số sao từ 1 đến 5.';
 if(unsupported(title))errors.title='Tiêu đề chứa ký tự không được hỗ trợ.';
 else if(scalarLength(cleanTitle)>140)errors.title='Tiêu đề không được dài quá 140 ký tự.';
 if(unsupported(body))errors.body='Nội dung chứa ký tự không được hỗ trợ.';
 else if(!cleanBody)errors.body='Vui lòng nhập nội dung đánh giá.';
 else if(scalarLength(cleanBody)>4000)errors.body='Nội dung không được dài quá 4.000 ký tự.';
 if(Object.keys(errors).length)return {ok:false,errors};
 return {ok:true,fields:{rating,title:cleanTitle,body:cleanBody}};
}
