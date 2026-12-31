import assert from 'node:assert/strict';
import test from 'node:test';
import {activeBusinessContext,businessContextKey} from '../src/features/accountbiz/business-context-selection.ts';

const owner={id:'a',status:'active',role:'owner',name:'Synthetic A'};
const member={id:'b',status:'active',role:'member',name:'Synthetic B'};
const inactive={id:'c',status:'inactive',role:'owner',name:'Synthetic C'};

test('one active business is selected using its actual role, not an inactive row or assumed ownership',()=>{
 assert.equal(activeBusinessContext([inactive,member],()=>assert.fail('no preference needed')),member);
 assert.equal(activeBusinessContext([inactive,owner],()=>assert.fail('no preference needed')),owner);
});

test('multiple active businesses require exact explicit preference and preserve canonical role',()=>{
 const rows=[owner,inactive,member];
 assert.equal(activeBusinessContext(rows,()=>null),null);
 assert.equal(activeBusinessContext(rows,()=>member.id),member);
 assert.equal(activeBusinessContext(rows,()=>owner.id),owner);
 assert.equal(activeBusinessContext(rows,()=>inactive.id),null);
 assert.equal(activeBusinessContext(rows,()=> 'unknown'),null);
});

test('no active context or unavailable preference never fabricates a business selection',()=>{
 assert.equal(activeBusinessContext([inactive],()=>assert.fail('no active rows')),null);
 assert.equal(activeBusinessContext([owner,member],()=>{throw Error('storage unavailable')}),null);
 assert.equal(activeBusinessContext([],()=>owner.id),null);
});

test('context preference keys are account-scoped and never treat a business ID as account identity',()=>{
 assert.equal(businessContextKey('fixture-account-a'),'grip:business-context:fixture-account-a');
 assert.notEqual(businessContextKey('fixture-account-a'),businessContextKey('fixture-account-b'));
});
