import assert from 'node:assert/strict';
import test from 'node:test';
import {assemblyConsentKey,currentAssemblyConsent,clearStaleAssemblyConsent,assemblyQuoteMatches} from './assembly-consent.ts';
const cart=[
 {id:'moc',variantId:'dark',quantity:2,variant:'Gỗ tối',configuration:'Dark'},
 {id:'moc',variantId:'natural',quantity:1,variant:'Gỗ tự nhiên',configuration:'Natural'}
];
const base={zone:'HCM',option_id:'hcm-delivery',method:'delivery',slot:'2026-12-28',assembly_unit_fee_vnd:150000,assembly_lines:[{product_id:'moc',variant_id:'dark',quantity:2}],assembly_consent_key:null,alternate_collector:''};
const accepted=()=>({...base,assembly_consent_key:assemblyConsentKey(base,cart)});
const snapshot={assembly_consent:true,assembly_vnd:300000,fulfillment:{id:base.option_id,zone:base.zone,method:base.method,slot:base.slot},assembly_service:{schedule_mode:'same_day_delivery',slot:base.slot},assembly_lines:[{product_id:'moc',variant_id:'dark',quantity:2,unit_fee_vnd:150000,total_vnd:300000}]};
test('consent binds service, date, fee and selected exact line/quantity',()=>{
 const f=accepted();assert.equal(currentAssemblyConsent(f,cart),true);
 for(const changed of [{slot:'2026-12-29'},{zone:'HN'},{option_id:'hn-delivery'},{method:'pickup'},{assembly_unit_fee_vnd:160000},{assembly_lines:[{product_id:'moc',variant_id:'natural',quantity:1}]},{assembly_lines:[{product_id:'moc',variant_id:'dark',quantity:1}]}]){
   const edited={...f,...changed};assert.equal(currentAssemblyConsent(edited,cart),false);
   const invalid=clearStaleAssemblyConsent(edited,cart);assert.equal(invalid.assembly_consent_key,null);
   assert.equal(currentAssemblyConsent({...f,assembly_consent_key:invalid.assembly_consent_key},cart),false,'returning to original terms cannot resurrect consent');
 }
});
test('selected purchase quantity/config change revokes acceptance, unrelated change preserves it',()=>{
 const f=accepted();
 assert.equal(currentAssemblyConsent(f,[{...cart[0],quantity:3},cart[1]]),false);
 assert.equal(currentAssemblyConsent(f,[{...cart[0],configuration:'changed'},cart[1]]),false);
 assert.equal(currentAssemblyConsent(f,[cart[0],{...cart[1],quantity:2}]),true);
 assert.equal(assemblyConsentKey(base,[{...cart[0],quantity:1},cart[1]]),null);
});
test('authoritative quote must match consented service, slot, fee and quantities',()=>{
 const f=accepted();assert.equal(assemblyQuoteMatches(f,cart,snapshot),true);
 assert.equal(assemblyQuoteMatches(f,cart,{...snapshot,assembly_vnd:320000,assembly_lines:[{...snapshot.assembly_lines[0],unit_fee_vnd:160000,total_vnd:320000}]}),false);
 assert.equal(assemblyQuoteMatches(f,cart,{...snapshot,fulfillment:{...snapshot.fulfillment,slot:'2026-12-29'}}),false);
 assert.equal(assemblyQuoteMatches({...f,assembly_consent_key:null},cart,snapshot),false);
 assert.equal(assemblyQuoteMatches({...f,assembly_lines:[]},cart,{...snapshot,assembly_vnd:0,assembly_lines:[]}),true);
});
