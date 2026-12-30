import test from 'node:test';
import assert from 'node:assert/strict';
import {bindCatalogOffer,currentCatalogOffer,catalogOfferExpiryDelay,watchCatalogOfferExpiry} from '../src/features/storefront/catalog-offer.ts';

const before=Date.parse('2028-01-01T00:00:00Z'),end='2028-01-01T00:01:00Z';
const quote={base:100000,effective:80000,name:'Automatic discount',validUntil:end};
const bound=bindCatalogOffer(quote,'model','variant');

test('Catalog effective price requires the same public product, exact variant and current regular price',()=>{
 assert.deepEqual(currentCatalogOffer(bound,'model','variant',100000,before),bound);
 assert.equal(currentCatalogOffer(bound,'another','variant',100000,before),undefined);
 assert.equal(currentCatalogOffer(bound,'model','another',100000,before),undefined);
 assert.equal(currentCatalogOffer(bound,'model',undefined,100000,before),undefined);
 assert.equal(currentCatalogOffer(bound,'model','variant',110000,before),undefined);
 assert.equal(bindCatalogOffer(quote,'model',undefined),undefined);
 assert.equal(bindCatalogOffer(undefined,'model','variant'),undefined);
});

test('Only a valid effective automatic discount survives, without rewriting the base',()=>{
 for(const effective of [-1,100000,100001,10000.5,NaN,Infinity]){
  assert.equal(currentCatalogOffer({...bound,effective},'model','variant',100000,before),undefined);
 }
 assert.equal(currentCatalogOffer({...bound,base:0,effective:0},'model','variant',0,before),undefined);
 assert.equal(currentCatalogOffer({...bound,base:1.5,effective:0},'model','variant',1.5,before),undefined);
 assert.equal(currentCatalogOffer({...bound,effective:0},'model','variant',100000,before)?.effective,0);
 assert.equal(bound.base,100000);
});

test('Known expiry suppresses an effective offer at the deadline, malformed time cannot create a discount',()=>{
 assert.ok(currentCatalogOffer(bound,'model','variant',100000,Date.parse(end)-1));
 assert.equal(currentCatalogOffer(bound,'model','variant',100000,Date.parse(end)),undefined);
 assert.equal(currentCatalogOffer(bound,'model','variant',100000,Date.parse(end)+1),undefined);
 assert.equal(currentCatalogOffer({...bound,validUntil:'invalid'},'model','variant',100000,before),undefined);
 assert.ok(currentCatalogOffer({...bound,validUntil:null},'model','variant',100000,before));
 assert.ok(currentCatalogOffer({...bound,validUntil:undefined},'model','variant',100000,before));
});

test('Expiry scheduling uses the authoritative absolute deadline and caps long timers',()=>{
 assert.equal(catalogOfferExpiryDelay(bound,before),60000);
 assert.equal(catalogOfferExpiryDelay(bound,before+59000),1000);
 assert.equal(catalogOfferExpiryDelay(bound,Date.parse(end)),undefined);
 assert.equal(catalogOfferExpiryDelay({...bound,validUntil:'invalid'},before),undefined);
 assert.equal(catalogOfferExpiryDelay({...bound,validUntil:null},before),undefined);
 assert.equal(catalogOfferExpiryDelay({...bound,validUntil:'2030-01-01T00:00:00Z'},before),2147483647);
 let expired=0;
 const cleanup=watchCatalogOfferExpiry({...bound,validUntil:'2000-01-01T00:00:00Z'},()=>expired++);
 assert.equal(expired,1);
 cleanup();
 const untimed=watchCatalogOfferExpiry({...bound,validUntil:null},()=>expired++);
 assert.equal(expired,1);
 untimed();
});
