import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validBuyerPhone,buyerFieldErrors} from './buyer-validation.ts';
test('phone checks normalized ASCII digit count within current lookup contract',()=>{
  for(const value of ['090 123','       ','+ 0 9 0','090abc123456','1234567890123456789','0123456789'.padEnd(25,' ')+'0'])assert.equal(validBuyerPhone(value),false,value);
  for(const value of ['0123456','090 123 4567','+84 90 123 4567','123456789012345678'])assert.equal(validBuyerPhone(value),true,value);
});

const initial=Object.freeze({draft:Object.freeze({customer_name:'',email:'bad-email',phone:'090',delivery_address:''}),pickup:false,live:true,zone:'',optionId:'',slot:'',assemblySelected:false,assemblyConsentCurrent:false});
const errors=input=>Object.entries(buyerFieldErrors(input)).filter(([,message])=>message).map(([field])=>field);

test('buyer correction exposes actual localized errors without mutating the draft',()=>{
 const before=JSON.stringify(initial);
 const result=buyerFieldErrors(initial);
 assert.equal(result.name,'Vui lòng nhập họ tên.');assert.equal(result.email,'Email người mua không hợp lệ.');
 assert.equal(result.phone,'Số điện thoại chưa hợp lệ.');assert.equal(result.address,'Vui lòng nhập địa chỉ giao hàng.');
 assert.equal(result.zone,'Vui lòng chọn khu vực nhận hàng.');assert.equal(result.service,'');assert.equal(result.slot,'');
 assert.equal(JSON.stringify(initial),before);
});

test('incremental correction clears only resolved fields and reveals dependent service then date',()=>{
 const name={...initial,draft:{...initial.draft,customer_name:'Synthetic'}};
 assert.deepEqual(errors(name),['email','phone','address','zone']);
 const buyer={...name,draft:{...name.draft,email:'synthetic@example.test',phone:'0901234567'}};
 assert.deepEqual(errors(buyer),['address','zone']);
 const region={...buyer,zone:'region'};
 assert.deepEqual(errors(region),['address','service']);
 const service={...region,draft:{...region.draft,delivery_address:'Synthetic street'},optionId:'service'};
 assert.deepEqual(errors(service),['slot']);
 assert.deepEqual(errors({...service,slot:'2027-01-10'}),[]);
});

test('pickup omits only delivery address; contact and currently required service remain',()=>{
 const pickup={...initial,pickup:true};
 assert.deepEqual(errors(pickup),['name','email','phone','zone']);
 const ready={...pickup,draft:{customer_name:'Synthetic',email:'',phone:'0901234567',delivery_address:''},zone:'region',optionId:'collection',slot:'2027-01-10'};
 assert.deepEqual(errors(ready),[]);
});

test('assembly confirmation is required only for selected current live service',()=>{
 const base={...initial,draft:{customer_name:'Synthetic',email:'',phone:'0901234567',delivery_address:'Synthetic'},zone:'region',optionId:'service',slot:'2027-01-10'};
 assert.deepEqual(errors({...base,assemblySelected:true,assemblyConsentCurrent:false}),['assembly']);
 assert.deepEqual(errors({...base,assemblySelected:true,assemblyConsentCurrent:true}),[]);
 assert.deepEqual(errors({...base,assemblySelected:false,assemblyConsentCurrent:false}),[]);
 assert.deepEqual(errors({...base,live:false,zone:'',optionId:'',slot:'',assemblySelected:true,assemblyConsentCurrent:false}),[]);
});
