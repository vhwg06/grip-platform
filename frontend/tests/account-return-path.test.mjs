import test from 'node:test';
import assert from 'node:assert/strict';
import {localReturnPath} from '../src/features/accountbiz/return-path.ts';
test('exact allowed catalog/search/collection/content return routes keep their query',()=>{
 for(const r of ['/search?q=Gh%E1%BA%BF','/collections','/catalog?category=bench','/products/moc','/content/reading'])assert.equal(localReturnPath(r),r);
});
test('outside sites and unrecognized routes never become return routes',()=>{
 for(const r of [null,'https://example.test/path','//example.test','/unknown','/searchable','/content\\site','/catalog\nother'])assert.equal(localReturnPath(r),'/account');
});
import {canonicalCatalogEntryPath} from '../src/features/accountbiz/return-path.ts';
test('contextual Save alone maps bare/root catalog aliases consistently',()=>{
 for(const path of ['', '/'])assert.equal(localReturnPath(canonicalCatalogEntryPath(path)),'/catalog');
 assert.equal(localReturnPath(canonicalCatalogEntryPath('/?category=bench')),'/catalog?category=bench');
 for(const path of ['/catalog','/search?q=M%E1%BB%99c','/products/moc','/collections','/content/reading'])assert.equal(localReturnPath(canonicalCatalogEntryPath(path)),path);
 for(const path of ['//example.test','https://example.test','/unknown','/?bad\\name','/?bad\nname'])assert.equal(localReturnPath(canonicalCatalogEntryPath(path)),'/account');
 for(const path of [null,'','/'])assert.equal(localReturnPath(path),'/account');
});
