import assert from 'node:assert/strict';
import test from 'node:test';
import {createOrderActionScope,matchesOrderRefresh,matchesCancellationResult} from './order-action-scope.ts';

test('attempt belongs to the exact original order and cancellation route',()=>{
 const scope=createOrderActionScope(),attempt=scope.start('order-a','/orders/order-a/cancel');
 assert.equal(scope.current(attempt,'/orders/order-a/cancel','order-a'),true);
 assert.equal(scope.current(attempt,'/orders/order-b/cancel','order-b'),false);
 assert.equal(scope.current(attempt,'/orders/order-a','order-a'),false);
 assert.equal(scope.current(attempt,'/orders/order-a/cancel',undefined),false);
});

test('leaving and returning to identical route does not reactivate an invalidated attempt',()=>{
 const scope=createOrderActionScope(),attempt=scope.start('order-a','/orders/order-a/cancel');
 scope.invalidate();
 assert.equal(scope.current(attempt,'/orders/order-a/cancel','order-a'),false);
 const revisit=scope.start('order-a','/orders/order-a/cancel');
 assert.equal(scope.current(attempt,'/orders/order-a/cancel','order-a'),false);
 assert.equal(scope.current(revisit,'/orders/order-a/cancel','order-a'),true);
});

test('new attempt supersedes original even for identical order and route',()=>{
 const scope=createOrderActionScope();
 const first=scope.start('order-a','/orders/order-a/cancel'),second=scope.start('order-a','/orders/order-a/cancel');
 assert.equal(scope.current(first,second.route,second.orderId),false);
 assert.equal(scope.current(second,second.route,second.orderId),true);
});

test('failure recovery refresh can only apply canonical data for the captured order',()=>{
 const scope=createOrderActionScope(),attempt=scope.start('order-a','/orders/order-a/cancel');
 assert.equal(matchesOrderRefresh(attempt,'order-a'),true);
 assert.equal(matchesOrderRefresh(attempt,'order-b'),false);
 assert.equal(matchesOrderRefresh(attempt,undefined),false);
});

test('success requires exact order and actual cancelled state',()=>{
 const scope=createOrderActionScope(),attempt=scope.start('order-a','/orders/order-a/cancel');
 assert.equal(matchesCancellationResult(attempt,{id:'order-a',status:'cancelled'}),true);
 assert.equal(matchesCancellationResult(attempt,{id:'order-b',status:'cancelled'}),false);
 assert.equal(matchesCancellationResult(attempt,{id:'order-a',status:'confirmed'}),false);
 assert.equal(matchesCancellationResult(attempt,undefined),false);
});
