import test from 'node:test';
import assert from 'node:assert/strict';
import {publicReadySavedVariants} from '../src/features/accountbiz/public-ready-saved-variants.ts';

test('saved shopping exposes only canonical public-ready variants and their current selling metadata',()=>{
 const ready=[{id:'ready',price_vnd:180000,label:'Gỗ · Bộ 2',pack:'Bộ 2'},{id:'new',price_vnd:200000,label:'Gỗ · Bộ 4',pack:'Bộ 4'}];
 const legacy=[{id:'ready',available:false,price_vnd:100000,label:'Cũ',pack:'Cũ'},{id:'nonready',available:true,price_vnd:0}];
 const actual=publicReadySavedVariants(ready,legacy);
 assert.deepEqual(actual,[{...ready[0],available:false},{...ready[1],available:undefined}]);
 assert.equal(actual.some(v=>v.id==='nonready'),false);
 assert.equal(actual.find(v=>v.id==='ready').price_vnd,180000);
});
test('availability is copied only for an exact current variant and never inferred for missing/malformed data',()=>{
 const ready=[{id:'a'},{id:'b'},{id:'c'}];
 assert.deepEqual(publicReadySavedVariants(ready,[{id:'a',available:true},{id:'b',available:'yes'},{id:'d',available:false}]),[{id:'a',available:true},{id:'b',available:undefined},{id:'c',available:undefined}]);
 assert.deepEqual(publicReadySavedVariants([], [{id:'nonready',available:true}]),[]);
});
