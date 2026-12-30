import test from 'node:test';
import assert from 'node:assert/strict';
import {chooseSelectionPrefix,hasProjectedChoice,projectedSelectionChoices} from '../src/lib/catalogSelection.ts';
const color={key:'color',choices:[
 {key:'sage-id',label:'Sage',active:true},
 {key:'black-id',label:'Than',active:false},
 {key:'unused-id',label:'Chưa có phiên bản',active:true}
]};
const size={key:'size',choices:[
 {key:'small',label:'200 mm',value:{amount:20,unit:'cm'}},
 {key:'large',label:'300 mm',value:{amount:300,unit:'mm'}}
]};
const pack={key:'pack',choices:[{key:'same-pack',label:'Bộ 4'}]};
const groups=[color,size,pack];
const variants=[
 {color:'sage-id',size:'small',pack:'same-pack'},
 {color:'black-id',size:'large',pack:'same-pack'}
];
const keyFor=(v,g)=>v[g.key]??'';
test('preview and public picker share ordered compatibility and retain stable ready keys',()=>{
 const picked={color:'sage-id',size:'small',pack:'same-pack'};
 const projected=projectedSelectionChoices(groups,variants,picked,color,color.choices,keyFor,true);
 assert.deepEqual(projected.map(o=>[o.key,o.compatible]),[['sage-id',true],['black-id',true]]);
 assert.equal(projected[1].active,false); // a retained historical selection is still projected
 assert.equal(hasProjectedChoice(variants,color,'unused-id',keyFor),false);
 assert.equal(color.choices.length,3); // private configured values remain intact
 const initial=projectedSelectionChoices(groups,variants,picked,size,size.choices,keyFor);
 assert.deepEqual(initial.map(o=>[o.key,o.compatible]),[['small',true],['large',false]]);
 assert.deepEqual(initial[0].value,{amount:20,unit:'cm'});
 const next=chooseSelectionPrefix(groups,variants,picked,'color','black-id',keyFor);
 assert.deepEqual(next,{color:'black-id',size:'',pack:'same-pack'}); // clear only incompatible downstream
 assert.deepEqual(picked,{color:'sage-id',size:'small',pack:'same-pack'});
 const options=projectedSelectionChoices(groups,variants,next,size,size.choices,keyFor,true);
 assert.deepEqual(options.map(o=>[o.key,o.compatible]),[['small',false],['large',true]]);
 assert.deepEqual(chooseSelectionPrefix(groups,variants,next,'size','large',keyFor),{color:'black-id',size:'large',pack:'same-pack'});
});
test('absence of a ready projection or an explicit default never invents a Variant or downstream choice',()=>{
 assert.deepEqual(projectedSelectionChoices(groups,[],{},color,color.choices,keyFor,true),[]);
 assert.equal(hasProjectedChoice([],color,'sage-id',keyFor),false);
 const empty={};
 assert.deepEqual(projectedSelectionChoices(groups,variants,empty,size,size.choices,keyFor,true).map(o=>o.compatible),[true,true]);
 assert.deepEqual(chooseSelectionPrefix(groups,variants,empty,'color','sage-id',keyFor),{color:'sage-id'});
 assert.deepEqual(empty,{});
 assert.deepEqual(chooseSelectionPrefix(groups,[],empty,'color','sage-id',keyFor),{color:''});
 assert.deepEqual(projectedSelectionChoices(groups,variants,empty,{key:'unknown'},color.choices,keyFor,true),[]);
});
