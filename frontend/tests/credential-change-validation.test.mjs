import assert from 'node:assert/strict';
import test from 'node:test';
import {credentialChangeErrors} from '../src/features/accountbiz/credential-change-validation.ts';

const current='fixture-old';
const valid={current:'',next:''};

test('ASCII new credential respects exact inclusive byte limits',()=>{
 assert.deepEqual(credentialChangeErrors(current,'a'.repeat(12)),valid);
 assert.deepEqual(credentialChangeErrors(current,'a'.repeat(128)),valid);
 assert.notEqual(credentialChangeErrors(current,'a'.repeat(11)).next,'');
 assert.notEqual(credentialChangeErrors(current,'a'.repeat(129)).next,'');
});

test('multibyte credentials follow byte rather than character/code-unit lengths',()=>{
 assert.deepEqual(credentialChangeErrors(current,'é'.repeat(6)),valid);
 assert.deepEqual(credentialChangeErrors(current,'é'.repeat(64)),valid);
 assert.notEqual(credentialChangeErrors(current,'é'.repeat(5)).next,'');
 assert.notEqual(credentialChangeErrors(current,'é'.repeat(65)).next,'');
 assert.deepEqual(credentialChangeErrors(current,'😀'.repeat(3)),valid);
 assert.deepEqual(credentialChangeErrors(current,'😀'.repeat(32)),valid);
 assert.notEqual(credentialChangeErrors(current,'😀'.repeat(33)).next,'');
});

test('current credential is required and cannot exceed the server byte limit',()=>{
 assert.notEqual(credentialChangeErrors('','synthetic-new').current,'');
 assert.notEqual(credentialChangeErrors('é'.repeat(65),'synthetic-new').current,'');
 assert.deepEqual(credentialChangeErrors('é'.repeat(64),'synthetic-new'),valid);
 assert.deepEqual(credentialChangeErrors('old','synthetic-new'),valid);
});

test('same credential is rejected but comparison does not trim or normalize',()=>{
 assert.notEqual(credentialChangeErrors('fixture-password','fixture-password').next,'');
 assert.deepEqual(credentialChangeErrors('fixture-password ','fixture-password'),valid);
 assert.deepEqual(credentialChangeErrors('é'.repeat(6),'e\u0301'.repeat(6)),valid);
});

test('validation errors never disclose the supplied credential text',()=>{
 const secretFixture='fixture-secret-that-is-only-test-data';
 const errors=credentialChangeErrors(secretFixture,secretFixture);
 assert.equal(Object.values(errors).some(message=>message.includes(secretFixture)),false);
});
