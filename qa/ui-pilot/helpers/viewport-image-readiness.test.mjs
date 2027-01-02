import {test} from 'node:test';
import assert from 'node:assert/strict';
import {viewportImageReadiness} from './viewport-image-readiness.mjs';

// Deterministic browser-shaped objects only for this harness regression.
// The actual UI pilot always passes the real browser document to the exact
// same self-contained evaluator; no mocked images, events or timers there.
class Image extends EventTarget {
  constructor({complete=true,naturalWidth=1,decode='fulfilled',loading='',top=0}={}){
    super();Object.assign(this,{complete,naturalWidth,decodeOutcome:decode,loading,top,isConnected:true});
    this.decodeCalls=0;this.listeners=new Map();this.added=0;this.removed=0;
  }
  getBoundingClientRect(){return {width:100,height:100,top:this.top,bottom:this.top+100};}
  decode(){
    this.decodeCalls++;
    if(this.decodeOutcome==='pending')return new Promise(()=>{});
    return this.decodeOutcome==='rejected'?Promise.reject(new Error('synthetic decode rejection')):Promise.resolve();
  }
  addEventListener(type,fn,...args){super.addEventListener(type,fn,...args);this.listeners.set(type,fn);this.added++;}
  removeEventListener(type,fn,...args){assert.equal(this.listeners.get(type),fn);super.removeEventListener(type,fn,...args);this.listeners.delete(type);this.removed++;}
  ready(){this.complete=true;this.naturalWidth=10;this.dispatchEvent(new Event('load'));}
  broken(){this.complete=true;this.naturalWidth=0;this.dispatchEvent(new Event('error'));}
}
const microtasks=async()=>{for(let i=0;i<20;i++)await Promise.resolve();};
const deferred=()=>new Image({complete:false,naturalWidth:0,decode:'rejected',loading:'lazy'});
async function fixture(images,fn){
  const old={document:globalThis.document,innerHeight:globalThis.innerHeight,setTimeout:globalThis.setTimeout};
  const timers=[];
  const doc={fonts:{ready:Promise.resolve()},images,querySelectorAll:()=>[]};
  globalThis.document=doc;globalThis.innerHeight=1140;globalThis.setTimeout=(run,ms)=>{timers.push({run,ms});return timers.length;};
  const fire=()=>{assert.deepEqual(timers.map(t=>t.ms),[5000]);timers[0].run();};
  try{await fn({timers,fire,doc});}
  finally{for(const [key,value] of Object.entries(old)){if(value===undefined)delete globalThis[key];else globalThis[key]=value;}}
}
function assertClean(images,expectedAdded){
  for(const img of images){assert.equal(img.decodeCalls,1);assert.equal(img.added,expectedAdded);assert.equal(img.removed,expectedAdded);assert.equal(img.listeners.size,0);}
}
test('early decode rejection can observe the same real target load within the original deadline',async()=>{
  const images=[new Image(),deferred()],outside=new Image({top:1140});
  await fixture([...images,outside],async({timers})=>{
    let done=false;
    const result=viewportImageReadiness(true).then(r=>{done=true;return r;});
    await microtasks();
    assert.equal(done,false);assert.deepEqual(timers.map(t=>t.ms),[5000]);
    assert.equal(images[1].listeners.size,2);
    images[1].ready();
    assert.deepEqual(await result,{ready:true,review:null});
    assertClean(images,2);assert.equal(outside.decodeCalls,0);assert.equal(outside.added,0);
    assert.equal(timers.length,1);
  });
});
test('permanently incomplete original fails at the same single deadline',async()=>{
  const images=[new Image(),deferred()];
  await fixture(images,async({fire})=>{
    let done=false;
    const result=viewportImageReadiness(true).then(r=>{done=true;return r;});
    await microtasks();assert.equal(done,false);fire();
    const outcome=await result;assert.equal(outcome.ready,false);
    assert.equal(outcome.review.targetCount,2);assert.equal(outcome.review.final.incomplete,1);
    assert.deepEqual(outcome.review.decode,{fulfilled:1,rejected:1,pending:0});
    assertClean(images,2);
  });
});
test('error with naturalWidth zero is not success and a replacement does not change original targets',async()=>{
  const original=deferred(),images=[new Image(),original];
  await fixture(images,async({fire,doc})=>{
    let done=false;
    const result=viewportImageReadiness(true).then(r=>{done=true;return r;});
    await microtasks();original.broken();original.isConnected=false;
    const replacement=new Image();doc.images=[images[0],replacement];
    replacement.dispatchEvent(new Event('load'));
    await microtasks();assert.equal(done,false);fire();
    const outcome=await result;assert.equal(outcome.ready,false);
    assert.equal(outcome.review.final.completeZero,1);assert.equal(outcome.review.final.detached,1);
    assert.equal(outcome.review.targetCount,2);assert.equal(outcome.review.newViewportCount,1);
    assert.equal(outcome.review.retainedViewportCount,1);assert.equal(replacement.decodeCalls,0);
    assert.equal(replacement.added,0);assertClean(images,2);
  });
});
test('deadline before decode settlement never starts a second wait',async()=>{
  const images=[new Image(),new Image({complete:false,naturalWidth:0,decode:'pending'})];
  await fixture(images,async({fire})=>{
    const result=viewportImageReadiness(true);
    await microtasks();fire();
    const outcome=await result;assert.equal(outcome.ready,false);assert.equal(outcome.review.decode.pending,1);
    assertClean(images,0);
  });
});
test('other cases retain immediate old allSettled decision and no observation listeners',async()=>{
  const images=[new Image(),deferred()];
  await fixture(images,async({timers})=>{
    assert.deepEqual(await viewportImageReadiness(false),{ready:false,review:null});
    assert.deepEqual(timers.map(t=>t.ms),[5000]);assertClean(images,0);
  });
});
test('already ready after original decode remains immediate and does not install listeners',async()=>{
  const images=[new Image(),new Image()];
  await fixture(images,async({timers})=>{
    assert.deepEqual(await viewportImageReadiness(true),{ready:true,review:null});
    assert.deepEqual(timers.map(t=>t.ms),[5000]);assertClean(images,0);
  });
});
test('readiness between early settlement and listener installation is checked immediately',async()=>{
  class BecomesReady extends Image {
    addEventListener(type,fn,...args){
      super.addEventListener(type,fn,...args);
      // Model a readiness state change just as the passive observer installs,
      // without relying on a later event to make the observer resolve.
      if(type==='load'){this.complete=true;this.naturalWidth=10;}
    }
  }
  const images=[new Image(),new BecomesReady({complete:false,naturalWidth:0,decode:'rejected',loading:'lazy'})];
  await fixture(images,async({timers})=>{
    // Playwright serializes the standalone function itself; this additionally
    // checks that it remains callable without its module lexical environment.
    const serialized=Function('return ('+viewportImageReadiness.toString()+')')();
    assert.deepEqual(await serialized(true),{ready:true,review:null});
    assert.deepEqual(timers.map(t=>t.ms),[5000]);assertClean(images,2);
  });
});
