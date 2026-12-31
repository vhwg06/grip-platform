import {test} from 'node:test';
import assert from 'node:assert/strict';
import {defaultSignInChrome} from '../src/lib/default-sign-in-chrome.ts';
import {resolveRoute} from '../src/lib/router.js';

test('only canonical default sign-in uses the focused presentation',()=>{
  const path=resolveRoute('#/account/sign-in').path;
  assert.ok(defaultSignInChrome(path));
  for(const route of [
    '#/account/sign-in?returnTo=%2Fcheckout%2Fdelivery',
    '#/account/sign-in?returnTo=%2Fsaved',
    '#/account/sign-in?source=catalog',
    '#/account/sign-in?returnTo=',
    '#/account/sign-in?',
    '#/account/sign-in/other',
    '#/account','#/account/addresses','#/account/saved',
    '#/account/register','#/login','#/register','#/saved',
    '#/business','#/orders','#/checkout/delivery','#/cart','#/admin',
    '#/catalog','#/products/moc','#/content','#/',
  ]) assert.equal(defaultSignInChrome(resolveRoute(route).path),null,route);
});

test('desktop Account action and both responsive exit links preserve destinations',()=>{
  const chrome=defaultSignInChrome('/account/sign-in');
  assert.deepEqual(chrome.desktop,{
    accountHref:'#/account',accountLabel:'Tài khoản',backHref:'#/catalog',backLabel:'← Quay lại',
  });
  assert.deepEqual(chrome.mobile,{backHref:'#/catalog',backLabel:'Quay lại'});
  assert.equal(chrome.desktop.backHref,chrome.mobile.backHref);
  assert.notEqual(chrome.desktop.backHref,'#/account/sign-in');
  assert.notEqual(chrome.desktop.backHref,chrome.desktop.accountHref);
});
