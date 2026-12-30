import test from 'node:test';
import assert from 'node:assert/strict';
import {createSavedActorEpoch,savedIntentWanted,mayApplySavedIntent,createSavedReadGate} from '../src/features/accountbiz/saved-actor-epoch.ts';

test('Saved account epochs reject stale snapshots across logout and even returning to the same account',()=>{
 const epoch=createSavedActorEpoch(),guest=epoch.capture();
 assert.equal(epoch.observe('a'),true);const a=epoch.capture();
 assert.equal(epoch.current(guest),false);assert.equal(epoch.current(a),true);assert.equal(epoch.observe('a'),false);assert.equal(epoch.current(a),true);
 epoch.observe(undefined);epoch.observe('b');const b=epoch.capture();
 assert.equal(epoch.current(a),false);assert.equal(epoch.current(b),true);
 epoch.observe('a');assert.equal(epoch.current(a),false);assert.equal(epoch.current(b),false);
});
test('Guest Save is positive and previous account remove intent cannot transfer',()=>{
 const epoch=createSavedActorEpoch(),guest=epoch.capture();epoch.observe('a');const a=epoch.capture();
 assert.equal(savedIntentWanted(guest,true),true);assert.equal(savedIntentWanted(a,true),false);assert.equal(savedIntentWanted(a,false),true);
 assert.equal(mayApplySavedIntent(guest,a,true),true);assert.equal(mayApplySavedIntent(guest,a,false),false);assert.equal(mayApplySavedIntent(a,a,false),true);
 epoch.observe('b');const b=epoch.capture();assert.equal(mayApplySavedIntent(a,b,false),false);assert.equal(mayApplySavedIntent(a,b,true),false);
 epoch.observe(undefined);assert.equal(mayApplySavedIntent(a,epoch.capture(),false),false);
 epoch.observe('a');assert.equal(mayApplySavedIntent(a,epoch.capture(),false),false);
});
test('private Saved list reads cannot publish after newer requests or actor invalidation',()=>{
 const epoch=createSavedActorEpoch();epoch.observe('a');const a=epoch.capture(),gate=createSavedReadGate();
 const old=gate.begin(()=>epoch.current(a));const recent=gate.begin(()=>epoch.current(a));
 assert.equal(old(),false);assert.equal(recent(),true);
 epoch.observe('b');assert.equal(recent(),false);
 const b=epoch.capture(),pending=gate.begin(()=>epoch.current(b));assert.equal(pending(),true);gate.invalidate();assert.equal(pending(),false);
});
