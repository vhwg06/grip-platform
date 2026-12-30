import test from 'node:test';
import assert from 'node:assert/strict';
import {fixedLengthPayload} from '../src/features/admin/fixedLength.ts';
test('fixed length editor submits decimal lengths and refuses incompatible or invalid input',()=>{
 assert.deepEqual(fixedLengthPayload('12.5','mm'),{amount:12.5,unit:'mm'});
 assert.deepEqual(fixedLengthPayload('1.25','cm'),{amount:1.25,unit:'cm'});
 assert.deepEqual(fixedLengthPayload('0','mm'),{amount:0,unit:'mm'});
 assert.deepEqual(fixedLengthPayload('0.123456','cm'),{amount:0.123456,unit:'cm'});
 for(const value of ['', ' ', '-1', '0.1234567', 'Infinity', '0xff'])assert.throws(()=>fixedLengthPayload(value,'mm'));
 assert.throws(()=>fixedLengthPayload('20','kg'));
});
