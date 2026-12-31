import assert from 'node:assert/strict';
import test from 'node:test';
import {createCartSaveContext,createCartSaveOwnerContext,runDirectCartSave} from '../src/features/accountbiz/cart-save-context.ts';

const line=Object.freeze({key:'key',id:'product',name:'Product',price:100,quantity:2,variant:'Natural',variantId:'variant',configuration:'Natural',pack:'pack',packDetails:{reference_id:'p',name:'pack',selling_unit:'box',base_unit:'item',quantity:2}});
const origin='/cart';
function deferred(){let resolve,reject;const promise=new Promise((yes,no)=>{resolve=yes;reject=no});return {promise,resolve,reject};}
function setup(initialOwner='actor'){
 const cartContext=createCartSaveContext(origin,line);cartContext.observeLines([line]);
 const ownerContext=createCartSaveOwnerContext(initialOwner);
 const context={...cartContext,visitCurrent:()=>cartContext.visitCurrent()&&ownerContext.current(),lineCurrent:()=>cartContext.lineCurrent()&&ownerContext.current()};
 const read=deferred(),write=deferred(),calls=[];let owner=initialOwner??undefined;
 const setOwner=id=>{owner=id??undefined;ownerContext.observeOwner(owner)};
 const ports={
  refresh:current=>{calls.push('read');return read.promise.then(person=>{if(current()&&ownerContext.acceptViewer(person)){setOwner(person?.id);return person;}})},
  ensureEditable:()=>calls.push('editable'),
  owner:()=>owner,
  redirect:()=>calls.push('redirect'),
  save:async current=>{assert.equal(current(),true);calls.push('save');await write.promise;if(current())calls.push('confirmed move and notice');},
  fail:(error,mayRedirect)=>calls.push(mayRedirect?'failure current visit':'failure no redirect')
 };
 return {context,read,write,calls,ports,setOwner,getOwner:()=>owner};
}
const actor={id:'actor'};
const flush=()=>new Promise(resolve=>setImmediate(resolve));

test('pending viewer read cannot initiate stale Save or guest redirect after leaving and returning',async()=>{
 for(const person of [actor,null]){
  const f=setup(),result=runDirectCartSave(f.context,f.ports);
  f.context.observeRoute('/catalog');f.context.observeRoute(origin);f.read.resolve(person);
  await result;assert.deepEqual(f.calls,['read']);
 }
});
test('unmount and a changed/reintroduced selected line invalidate pre-write work',async()=>{
 for(const invalidate of [
  c=>c.invalidateVisit(),
  c=>{c.observeLines([{...line,quantity:3}]);c.observeLines([line]);},
  c=>{c.observeLines([]);c.observeLines([line]);},
  c=>{c.observeLines([{...line,variantId:'other'}]);c.observeLines([line]);},
  c=>{c.observeLines([{...line,packDetails:{...line.packDetails,quantity:6}}]);c.observeLines([line]);},
  c=>{c.observeLines([line,line]);c.observeLines([line]);},
 ]){
  const f=setup(),result=runDirectCartSave(f.context,f.ports);
  invalidate(f.context);f.read.resolve(actor);await result;assert.deepEqual(f.calls,['read']);
 }
});
test('unrelated cart additions and a change in non-frozen price do not invalidate exact selection',async()=>{
 const f=setup(),result=runDirectCartSave(f.context,f.ports);
 f.context.observeLines([{...line,price:150},{...line,key:'unrelated'}]);f.read.resolve(actor);await flush();
 f.write.resolve();await result;assert.deepEqual(f.calls,['read','editable','save','confirmed move and notice']);
});
test('the genuine current guest is redirected once, without starting any Save',async()=>{
 const f=setup(),result=runDirectCartSave(f.context,f.ports);f.read.resolve(null);await result;
 assert.deepEqual(f.calls,['read','editable','redirect']);
});
test('already-started successful Save can finish across navigation for unchanged owning line and actor',async()=>{
 const f=setup(),result=runDirectCartSave(f.context,f.ports);f.read.resolve(actor);await flush();
 f.context.observeRoute('/catalog');f.write.resolve();await result;
 assert.deepEqual(f.calls,['read','editable','save','confirmed move and notice']);
});
test('changed or reintroduced owning line and changed owner suppress stale confirmed move',async()=>{
 for(const invalidate of [
  f=>{f.context.observeLines([{...line,quantity:4}]);f.context.observeLines([line]);},
  f=>{f.context.observeLines([]);f.context.observeLines([line]);},
  f=>f.setOwner('other'),
  f=>{f.setOwner('other');f.setOwner('actor');}
 ]){
  const f=setup(),result=runDirectCartSave(f.context,f.ports);f.read.resolve(actor);await flush();
  invalidate(f);f.write.resolve();await result;assert.deepEqual(f.calls,['read','editable','save']);
 }
});
test('failures before or after the write are reported only to owning context, never stale redirect',async()=>{
 const freshRead=setup(),r1=runDirectCartSave(freshRead.context,freshRead.ports);
 freshRead.read.reject(Error('read'));await r1;assert.deepEqual(freshRead.calls,['read','failure current visit']);
 const staleRead=setup(),r2=runDirectCartSave(staleRead.context,staleRead.ports);
 staleRead.context.observeRoute('/catalog');staleRead.read.reject(Error('read'));await r2;assert.deepEqual(staleRead.calls,['read']);
 for(const staleVisit of [false,true]){
  const f=setup(),result=runDirectCartSave(f.context,f.ports);f.read.resolve(actor);await flush();
  if(staleVisit){f.context.observeRoute('/catalog');f.context.observeRoute(origin);}
  f.write.reject(Error('401 or ambiguous'));await result;
  assert.deepEqual(f.calls,['read','editable','save',staleVisit?'failure no redirect':'failure current visit']);
 }
 const f=setup(),result=runDirectCartSave(f.context,f.ports);f.read.resolve(actor);await flush();
 f.setOwner('other');f.write.reject(Error('write'));await result;assert.deepEqual(f.calls,['read','editable','save']);
});

test('authoritative unknown viewer discovery and known expired session retain current Save/sign-in semantics',async()=>{
 const unknown=setup(null),r1=runDirectCartSave(unknown.context,unknown.ports);
 unknown.read.resolve(actor);await flush();unknown.write.resolve();await r1;
 assert.equal(unknown.getOwner(),'actor');
 assert.deepEqual(unknown.calls,['read','editable','save','confirmed move and notice']);
 const known=setup(),r2=runDirectCartSave(known.context,known.ports);
 known.read.resolve(null);await r2;
 assert.equal(known.getOwner(),undefined);assert.deepEqual(known.calls,['read','editable','redirect']);
});

test('independent actor changes while pending read cannot be overwritten or launch stale Save',async()=>{
 for(const [initial,changes,reply] of [
  ['actor',['other'],actor],
  ['actor',['other','actor'],actor],
  ['actor',[null,'actor'],null],
  [null,['other'],actor],
  [null,['other',null],actor]
 ]){
  const f=setup(initial),result=runDirectCartSave(f.context,f.ports);
  for(const value of changes)f.setOwner(value);
  f.read.resolve(reply);await result;
  assert.deepEqual(f.calls,['read']);
  assert.equal(f.getOwner(),changes.at(-1)??undefined);
 }
});

test('known owner cannot be overwritten by a different authenticated /me response',async()=>{
 const f=setup(),result=runDirectCartSave(f.context,f.ports);
 f.read.resolve({id:'other'});await result;
 assert.deepEqual(f.calls,['read']);assert.equal(f.getOwner(),'actor');
});

test('same-owner refresh allowance cannot resurrect external owner transitions or post-send 401',async()=>{
 const ownerContext=createCartSaveOwnerContext('actor');
 assert.equal(ownerContext.acceptViewer(actor),true);ownerContext.observeOwner('actor');
 ownerContext.observeOwner('other');ownerContext.observeOwner('actor');
 assert.equal(ownerContext.current(),false);assert.equal(ownerContext.acceptViewer(actor),false);
 const f=setup(),result=runDirectCartSave(f.context,f.ports);f.read.resolve(actor);await flush();
 f.setOwner('other');f.setOwner('actor');f.write.reject(Error('401'));await result;
 assert.deepEqual(f.calls,['read','editable','save']);
});

test('malformed authoritative owner cannot become an expected publication',()=>{
 for(const person of [{id:''},{id:' '},{id:42},{}]){
  const gate=createCartSaveOwnerContext(null);assert.equal(gate.acceptViewer(person),false);assert.equal(gate.current(),false);
 }
});
