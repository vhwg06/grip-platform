import test from 'node:test';
import assert from 'node:assert/strict';
import { resolveRoute } from '../src/lib/router.js';
test('home and navigation paths', () => {
  assert.equal(resolveRoute('').feature, 'storefront');
  assert.equal(resolveRoute('#/search?q=gh%E1%BA%BF').path, '/search?q=gh%E1%BA%BF');
  assert.equal(resolveRoute('#/collections').feature,'storefront');
  assert.equal(resolveRoute('#/not-a-route').feature, 'notFound');
});
test('nested routes select correct application shell', () => {
  for(const [path,feature] of [['#/account/saved','accountbiz'],['#/checkout/review','commerce'],['#/admin/products','admin'],['#/content','content']]) assert.equal(resolveRoute(path).feature,feature);
  assert.equal(resolveRoute('#/admin/products').admin, true);
  assert.equal(resolveRoute('#/checkout').admin, false);
});
test('aliases preserve nested targets and query', () => {
  assert.equal(resolveRoute('#/order/GR-10?tab=items').path,'/orders/GR-10?tab=items');
  assert.equal(resolveRoute('#/returns/new').path, '/aftersales/new');
});
