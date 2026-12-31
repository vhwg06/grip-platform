export type Promo={id:string;name:string;kind:'coupon'|'automatic';code:string|null;effect:'percent'|'fixed'|'free_shipping';value:number;apply_to:'all'|'products'|'categories';target_ids:string[];minimum_vnd:number;usage_limit:number|null;usage_count:number;active:boolean;valid_from:string|null;valid_until:string|null};
export type PromoInput=Omit<Promo,'id'|'active'|'usage_count'>;
export function newPromo(kind:Promo['kind']):PromoInput{return {name:'',kind,code:kind==='coupon'?'':null,effect:'percent',value:10,apply_to:'all',target_ids:[],minimum_vnd:0,usage_limit:null,valid_from:null,valid_until:null};}
export function promoStatus(p:Promo,now=Date.now()){return !p.active?'Đã tắt':p.valid_from&&Date.parse(p.valid_from)>now?'Sắp tới':p.valid_until&&Date.parse(p.valid_until)<=now?'Đã hết hạn':'Đang áp dụng';}
export function validatePromo(d:PromoInput,all:Promo[],id=''){
 d.name=d.name.trim();d.code=d.kind==='coupon'?d.code?.trim().toUpperCase()||null:null;
 if(!d.name||d.kind==='coupon'&&!d.code)throw Error('Nhập tên và mã khuyến mãi.');
 if(d.code && all.some(p=>p.id!==id&&p.code===d.code))throw Error('Mã này đã được sử dụng.');
 if(d.effect==='free_shipping'){if(d.kind!=='coupon')throw Error('Miễn phí vận chuyển chỉ dành cho mã khuyến mãi.');d.value=0;}
 else if(!Number.isSafeInteger(d.value)||d.value<=0||d.effect==='percent'&&d.value>100)throw Error('Kiểm tra giá trị giảm.');
 if(!Number.isSafeInteger(d.minimum_vnd)||d.minimum_vnd<0)throw Error('Đơn tối thiểu phải là số tiền không âm.');
 if(d.kind==='automatic')d.usage_limit=null;
 if(d.usage_limit!=null&&(!Number.isSafeInteger(d.usage_limit)||d.usage_limit<1))throw Error('Giới hạn sử dụng tối thiểu là 1.');
 if(d.apply_to==='all')d.target_ids=[];else if(!d.target_ids.length)throw Error('Chọn ít nhất một sản phẩm hoặc danh mục.');
 if(d.valid_from&&d.valid_until&&Date.parse(d.valid_from)>=Date.parse(d.valid_until))throw Error('Ngày kết thúc phải sau ngày bắt đầu.');
 return d;
}

/** Local controls show minute precision. Keep the exact saved instant (including
 * its original offset/seconds/fraction) unless the operator changes this field. */
export type PromoValidityField={original:string|null;localMinute:string};
export function promoValidityField(original:string|null):PromoValidityField{
 if(!original)return {original,localMinute:''};
 const date=new Date(original);
 return {original,localMinute:new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16)};
}
export function promoValidityValue(value:string,baseline:PromoValidityField):string|null{
 if(value===baseline.localMinute)return baseline.original;
 return value?new Date(value).toISOString():null;
}
