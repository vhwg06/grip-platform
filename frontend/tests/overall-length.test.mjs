import test from 'node:test';
import assert from 'node:assert/strict';
import {overallLengthPayload} from '../src/features/admin/overallLength.ts';
import {overallLengthText} from '../src/lib/catalogMeasurements.ts';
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

test('public and private preview display only canonical supplied overall length, including zero',()=>{
 assert.equal(overallLengthText({overallLength:{value:12.5,unit:'mm'}}),'12.5 mm');
 assert.equal(overallLengthText({overallLength:{value:0,unit:'mm'}}),'0 mm');
 assert.equal(overallLengthText({overallLength:null}),null);
 assert.equal(overallLengthText(undefined),null);
 assert.equal(overallLengthText({overallLength:{value:2,unit:'cm'}}),null);
 assert.equal(overallLengthText({overallLength:{value:NaN,unit:'mm'}}),null);
});
