import test from 'node:test';import assert from 'node:assert/strict';
import {copyShareLink} from '../src/features/accountbiz/share-clipboard.ts';
test('copy share link uses explicit local writer and dummy opaque ref only',async()=>{
 const writes=[];
 assert.equal(await copyShareLink('https://example.test/store/?ignore=true#/saved','dummy-ref?&',async value=>writes.push(value)),true);
 assert.deepEqual(writes,['https://example.test/store/#/saved?share=dummy-ref%3F%26']);
});
test('unavailable/rejected clipboard and unsafe page return false without inventing success',async()=>{
 assert.equal(await copyShareLink('https://example.test/','dummy-ref'),false);
 assert.equal(await copyShareLink('https://example.test/','dummy-ref',async()=>{throw new Error('dummy-denied')}),false);
 let called=false;assert.equal(await copyShareLink('file:///tmp/index.html','dummy-ref',async()=>{called=true}),false);assert.equal(called,false);
 assert.equal(await copyShareLink('https://example.test/','',async()=>{called=true}),false);assert.equal(called,false);
});
