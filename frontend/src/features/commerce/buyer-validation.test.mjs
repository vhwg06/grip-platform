import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validBuyerPhone} from './buyer-validation.ts';
test('phone checks normalized ASCII digit count within current lookup contract',()=>{
  for(const value of ['090 123','       ','+ 0 9 0','090abc123456','1234567890123456789','0123456789'.padEnd(25,' ')+'0'])assert.equal(validBuyerPhone(value),false,value);
  for(const value of ['0123456','090 123 4567','+84 90 123 4567','123456789012345678'])assert.equal(validBuyerPhone(value),true,value);
});
