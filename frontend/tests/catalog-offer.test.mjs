import test from 'node:test';
import assert from 'node:assert/strict';
import {bindCatalogOffer,currentCatalogOffer,pdpPricePresentation,currentPdpUnavailable,catalogOfferExpiryDelay,watchCatalogOfferExpiry} from '../src/features/storefront/catalog-offer.ts';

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

test('PDP prices exact selected default/alternate variant, preserving regular price and only a matching current offer',()=>{
 const selected={id:'variant',price_vnd:100000},alternate={id:'alternate',price_vnd:120000};
 assert.deepEqual(pdpPricePresentation('model',selected,undefined,false,false,false,before),{kind:'resolved',regular:100000,display:100000,offer:undefined});
 assert.deepEqual(pdpPricePresentation('model',selected,bound,false,false,false,before),{kind:'resolved',regular:100000,display:80000,offer:bound});
 assert.deepEqual(pdpPricePresentation('model',alternate,bound,false,false,false,before),{kind:'resolved',regular:120000,display:120000,offer:undefined});
 assert.equal(pdpPricePresentation('another',selected,bound,false,false,false,before).display,100000);
 assert.equal(pdpPricePresentation('model',{...selected,price_vnd:110000},bound,false,false,false,before).display,110000);
 assert.equal(pdpPricePresentation('model',selected,bound,false,false,false,Date.parse(end)).display,100000);
});
test('PDP unresolved combination and unavailable restored selection expose no numeric default or stale offer',()=>{
 assert.deepEqual(pdpPricePresentation('model',undefined,bound,false,true,false,before),{kind:'selection-required'});
 assert.deepEqual(pdpPricePresentation('model',undefined,bound,false,false,false,before),{kind:'unavailable'});
 assert.deepEqual(pdpPricePresentation('model',undefined,bound,true,true,false,before),{kind:'unavailable'});
 assert.deepEqual(pdpPricePresentation('model',{id:'variant',price_vnd:100000},bound,true,false,false,before),{kind:'unavailable'});
});

test('PDP hides known stale projection prices until explicit refresh, without conflating stock with selection identity',()=>{
 const selected={id:'variant',price_vnd:100000,available:false};
 assert.deepEqual(pdpPricePresentation('model',selected,bound,false,false,true,before),{kind:'refresh-required'});
 assert.deepEqual(pdpPricePresentation('model',selected,undefined,false,false,false,before),{kind:'resolved',regular:100000,display:100000,offer:undefined});
});

test('only exact current unavailable advisory hides PDP price; stock shortage and stale evidence keep current regular price',()=>{
 const product={id:'model'},selected={id:'variant',price_vnd:100000},evidence={product,variant:selected,reason:'unavailable'};
 const unavailable=currentPdpUnavailable(evidence,product,selected);
 assert.equal(unavailable,true);
 assert.equal(currentPdpUnavailable({...evidence,requestedQty:9},product,selected),true);
 assert.deepEqual(pdpPricePresentation('model',selected,bound,unavailable,false,false,before),{kind:'unavailable'});
 for(const [advisory,p,v] of [[undefined,product,selected],[evidence,{...product},selected],[evidence,product,{...selected}],[evidence,product,{id:'alternate',price_vnd:120000}],[{...evidence,reason:'out_of_stock'},product,selected],[{...evidence,reason:null},product,selected]]){
  assert.equal(currentPdpUnavailable(advisory,p,v),false);
  assert.deepEqual(pdpPricePresentation('model',selected,undefined,currentPdpUnavailable(advisory,p,v),false,false,before),{kind:'resolved',regular:100000,display:100000,offer:undefined});
 }
});
