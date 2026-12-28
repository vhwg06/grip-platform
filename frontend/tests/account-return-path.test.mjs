import test from 'node:test';
import assert from 'node:assert/strict';
import {localReturnPath} from '../src/features/accountbiz/return-path.ts';
test('exact allowed catalog/search/collection/content return routes keep their query',()=>{
 for(const r of ['/search?q=Gh%E1%BA%BF','/collections','/catalog?category=bench','/products/moc','/content/reading'])assert.equal(localReturnPath(r),r);
});
test('outside sites and unrecognized routes never become return routes',()=>{
 for(const r of [null,'https://example.test/path','//example.test','/unknown','/searchable','/content\\site','/catalog\nother'])assert.equal(localReturnPath(r),'/account');
});
