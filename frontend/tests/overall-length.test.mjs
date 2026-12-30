import test from 'node:test';
import assert from 'node:assert/strict';
import {overallLengthPayload} from '../src/features/admin/overallLength.ts';
test('overall length editor submits the SRS value/unit, not free text or implicit removal',()=>{
 assert.deepEqual(overallLengthPayload('12.5','mm',false,false),{value:12.5,unit:'mm'});
 assert.deepEqual(overallLengthPayload('1.25','cm',false,true),{value:1.25,unit:'cm'});
 assert.deepEqual(overallLengthPayload('0','mm',false,false),{value:0,unit:'mm'});
 assert.equal(overallLengthPayload('','mm',true,true),null);
 assert.throws(()=>overallLengthPayload('','mm',false,true));
 assert.throws(()=>overallLengthPayload('','mm',true,false));
 assert.throws(()=>overallLengthPayload('20','kg',false,false));
 assert.throws(()=>overallLengthPayload('-1','mm',false,false));
});
