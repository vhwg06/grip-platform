import test from 'node:test';
import assert from 'node:assert/strict';
import {allDimensions,chosenKey,chosenLabel,payloadFor} from '../src/features/storefront/configuration.ts';

const red={id:'red',finish:'Red',size:'200 mm',pack:'Bộ 4'};
const blue={id:'blue',finish:'Blue',size:'300 mm',pack:'Bộ 6'};
test('legacy PDP projection follows explicit default dimension presence and stable option order',()=>{
 const groups=allDimensions({defaultVariantId:'red',variants:[red,blue,{...red,id:'red-2'}]});
 assert.deepEqual(groups.map(g=>g.key),['finish','size','pack']);
 assert.deepEqual(groups.map(g=>g.options.map(o=>o.key)),[['Red','Blue'],['200 mm','300 mm'],['Bộ 4','Bộ 6']]);
 assert.deepEqual(groups.map(g=>chosenKey(red,g)),['Red','200 mm','Bộ 4']);
 assert.deepEqual(payloadFor(groups,{finish:'Blue',size:'300 mm',pack:'Bộ 6',quantity:'8'}),{finish:'Blue',size:'300 mm',pack:'Bộ 6'});
 assert.deepEqual(allDimensions({defaultVariantId:'missing',variants:[red]}),[]);
 const fixed=allDimensions({defaultVariantId:'one',variants:[{...red,id:'one',size:'',pack:''}]});
 assert.deepEqual(fixed.map(g=>g.key),['finish']);
});

const typed=[
 {definition_id:'finish-definition',code:'finish',label:'Hoàn thiện',role:'finish',values:[
  {key:'finish-red',label:'Đỏ',value:'ref-red',active:true},
  {key:'finish-blue',label:'Xanh',value:'ref-blue',active:true}
 ]},
 {definition_id:'size-definition',code:'size',label:'Kích thước',role:'size',values:[
  {key:'small',label:'200 mm',value:{amount:20,unit:'cm'},active:true},
  {key:'large',label:'300 mm',value:{amount:300,unit:'mm'},active:true}
 ]},
 {definition_id:'assembly-definition',code:'assembly',label:'Tùy chọn',role:'other',values:[
  {key:'no',label:'Không',value:false,active:true},
  {key:'yes',label:'Có',value:true,active:true}
 ]}
];
test('typed PDP never reinterprets authored IDs, labels or source values as legacy display strings',()=>{
 const groups=allDimensions({typedDimensions:typed,defaultVariantId:'red',variants:[red,blue]});
 assert.deepEqual(groups.map(g=>g.key),['finish-definition','size-definition','assembly-definition']);
 const v={typed_selection:{'finish-definition':'ref-blue','size-definition':{amount:200,unit:'mm'},'assembly-definition':false}};
 const picked=Object.fromEntries(groups.map(g=>[g.key,chosenKey(v,g)]));
 assert.deepEqual(picked,{'finish-definition':'finish-blue','size-definition':'small','assembly-definition':'no'});
 assert.deepEqual(groups.map(g=>chosenLabel(g,picked[g.key])),['Xanh','200 mm','Không']);
 assert.deepEqual(payloadFor(groups,picked),{'finish-definition':'ref-blue','size-definition':{amount:20,unit:'cm'},'assembly-definition':false});
 assert.deepEqual(allDimensions({typedDimensions:[],defaultVariantId:'red',variants:[red]}),[],'explicit empty typed schema cannot become legacy dimensions');
});
test('unmatched or missing typed choices remain unresolved instead of inventing values or quantity',()=>{
 const groups=allDimensions({typedDimensions:typed});
 const invalid={typed_selection:{'finish-definition':'Xanh','size-definition':{amount:201,unit:'mm'}}};
 assert.deepEqual(groups.map(g=>chosenKey(invalid,g)),['','','']);
 assert.equal(chosenLabel(groups[0],'missing'),'');
 assert.deepEqual(payloadFor(groups,{'finish-definition':'finish-red','size-definition':'missing','assembly-definition':'',quantity:'8',unrelated:'yes'}),{'finish-definition':'ref-red'});
 assert.deepEqual(payloadFor(groups,{}),{});
});
