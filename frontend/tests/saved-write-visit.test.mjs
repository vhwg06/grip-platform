import assert from 'node:assert/strict';
import test from 'node:test';
import {createSavedWriteVisit,ownerSavedRoute,canRefreshSavedOwner,confirmedRedirectMessage,savedNameAction,sameSavedNameAction} from '../src/features/accountbiz/saved-write-visit.ts';

test('raw route exactness and monotonic visit reject late same-account list navigation and ABA',()=>{
 const tracker=createSavedWriteVisit(),first='#/saved?list=one',second='#/saved?list=two',ticket=tracker.capture(first);
 assert.equal(tracker.current(ticket,first),true);
 assert.equal(tracker.current(ticket,second),false);
 tracker.observe(second);
 assert.equal(tracker.current(ticket,first),false);
 tracker.observe(first);
 assert.equal(tracker.current(ticket,first),false);
 const later=tracker.capture(first);
 tracker.observe(first);
 assert.equal(tracker.current(later,first),true);
 assert.equal(tracker.current(later,first+'&manage=1'),false);
});
test('known owning readback can refresh a current owner list but never obsolete actor/shared/other/intentional-copy route',()=>{
 for(const route of ['#/saved','#/saved?list=two','#/account/saved','#/engagement/saved'])assert.equal(ownerSavedRoute(route),true);
 for(const route of ['#/saved?share=synthetic','#/saved?share=','#/engagement/reviews','#/cart','#/account'])assert.equal(ownerSavedRoute(route),false);
 assert.equal(canRefreshSavedOwner(true,true,true,false),true);
 for(const state of [[false,true,true,false],[true,false,true,false],[true,true,false,false],[true,true,true,true]])assert.equal(canRefreshSavedOwner(...state),false);
});
test('explicit known-success redirect receipt belongs only to exact destination and actor, not a later unrelated list',()=>{
 const receipt={route:'#/saved?list=new',visit:2,actor:{ownerId:'one',generation:1},message:'Đã lưu thay đổi.'};
 const destination={route:receipt.route,visit:2};
 assert.equal(confirmedRedirectMessage(receipt,destination,true),receipt.message);
 assert.equal(confirmedRedirectMessage(receipt,{...destination,route:'#/saved?list=other'},true),'');
 assert.equal(confirmedRedirectMessage(receipt,{...destination,visit:4},true),'');
 assert.equal(confirmedRedirectMessage(receipt,destination,false),'');
 assert.equal(confirmedRedirectMessage(undefined,destination,true),'');
});

test('naming action is explicit and validates current owning source/target before any write',()=>{
 const owner={ownerId:'owner',ownerRoute:true,share:null,remoteReady:false,selectedId:'list-one',linked:{id:'list-one',is_default:false},ownedIds:['list-one','list-two']};
 const shared={...owner,ownerRoute:false,share:'fixture-share',remoteReady:true,linked:undefined};
 assert.deepEqual(savedNameAction('create',owner),{kind:'create'});
 assert.deepEqual(savedNameAction('rename',owner),{kind:'rename',id:'list-one'});
 assert.deepEqual(savedNameAction('copy',shared),{kind:'copy',share:'fixture-share'});
 for(const [mode,context] of [['',owner],['delete',owner],['share',owner],['create',shared],['copy',owner],['copy',{...shared,remoteReady:false}],['copy',{...shared,ownerRoute:true}],['rename',shared],['rename',{...owner,linked:{id:'list-one',is_default:true}}],['rename',{...owner,selectedId:'list-two'}],['rename',{...owner,ownedIds:['list-two']}],['rename',{...owner,linked:undefined}],['rename',{...owner,ownerId:undefined}],['create',{...owner,ownerId:undefined}],['copy',{...shared,ownerId:undefined}]])assert.equal(savedNameAction(mode,context),undefined);
});
test('opened naming action cannot retarget another list or share when the form becomes stale',()=>{
 assert.equal(sameSavedNameAction({kind:'create'},{kind:'create'}),true);
 assert.equal(sameSavedNameAction({kind:'copy',share:'one'},{kind:'copy',share:'one'}),true);
 assert.equal(sameSavedNameAction({kind:'copy',share:'one'},{kind:'copy',share:'two'}),false);
 assert.equal(sameSavedNameAction({kind:'rename',id:'one'},{kind:'rename',id:'one'}),true);
 assert.equal(sameSavedNameAction({kind:'rename',id:'one'},{kind:'rename',id:'two'}),false);
 assert.equal(sameSavedNameAction({kind:'rename',id:'one'},{kind:'create'}),false);
});
