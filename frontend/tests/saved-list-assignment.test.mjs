import assert from 'node:assert/strict';
import test from 'node:test';
import {canAssignSavedSelection,canAssignOwnerSavedSelection} from '../src/features/accountbiz/saved-list-assignment.ts';

const exact={product_id:'model',variant_id:'chosen'},modelOnly={product_id:'model',variant_id:''};
const product={id:'model',defaultVariantId:'default',variants:[{id:'default',available:false},{id:'chosen',available:false}]};

test('exact public-ready saved variant is assignable even without current stock',()=>{
 assert.equal(canAssignSavedSelection(exact,product),true);
 assert.equal(canAssignSavedSelection(exact,{...product,defaultVariantId:'absent'}),true);
 assert.equal(canAssignSavedSelection(exact,{...product,variants:[{id:'default'}]}),false);
 assert.equal(canAssignSavedSelection(exact,undefined),false);
 assert.equal(canAssignSavedSelection(exact,{...product,id:'foreign'}),false);
 assert.equal(canAssignSavedSelection({...exact,product_id:''},product),false);
});
test('model-only saved reference requires actual ready default, not a fallback or stock',()=>{
 assert.equal(canAssignSavedSelection(modelOnly,product),true);
 assert.equal(canAssignSavedSelection(modelOnly,{...product,variants:[{id:'chosen',available:true}]}),false);
 assert.equal(canAssignSavedSelection(modelOnly,{...product,defaultVariantId:''}),false);
 assert.equal(canAssignSavedSelection(modelOnly,{...product,variants:[]}),false);
 assert.deepEqual(modelOnly,{product_id:'model',variant_id:''});
});
test('owner assignment requires unchanged linked source membership and distinct owned destination',()=>{
 const source={id:'source',selections:[exact,modelOnly]},destination={id:'dest'},lists=[source,destination];
 const check=(selection=exact,p=product,sourceId='source',current=source,dest='dest',owned=lists)=>canAssignOwnerSavedSelection(selection,p,sourceId,current,dest,owned);
 assert.equal(check(),true);
 assert.equal(check(modelOnly),true);
 assert.equal(check(exact,product,'old'),false);
 assert.equal(check(exact,product,'source',{...source,selections:[modelOnly]}),false);
 assert.equal(check(modelOnly,product,'source',{...source,selections:[exact]}),false);
 assert.equal(check(exact,product,'source',source,'source'),false);
 assert.equal(check(exact,product,'source',source,'foreign'),false);
 assert.equal(check(exact,product,'source',source,''),false);
 assert.equal(check(exact,product,'source',source,'dest',[destination]),false);
 assert.equal(check(exact,{...product,variants:[{id:'default'}]}),false);
 assert.equal(check(modelOnly,{...product,defaultVariantId:'stale'}),false);
});
