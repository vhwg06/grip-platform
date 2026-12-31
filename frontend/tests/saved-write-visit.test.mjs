import assert from 'node:assert/strict';
import test from 'node:test';
import {createSavedWriteVisit,ownerSavedRoute,canRefreshSavedOwner,confirmedRedirectMessage} from '../src/features/accountbiz/saved-write-visit.ts';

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
