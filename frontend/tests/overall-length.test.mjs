import test from 'node:test';
import assert from 'node:assert/strict';
import {overallLengthPayload,canonicalOverallLength,measurementSnapshotValid,measurementMatches} from '../src/features/admin/overallLength.ts';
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

test('measurement acknowledgement uses exact scaled canonical mm and explicit clear',()=>{
 assert.deepEqual(canonicalOverallLength(overallLengthPayload('0.123456','cm',false,true)),{value:1.23456,unit:'mm'});
 assert.deepEqual(canonicalOverallLength(overallLengthPayload('20','cm',false,true)),{value:200,unit:'mm'});
 assert.deepEqual(canonicalOverallLength(overallLengthPayload('0','mm',false,true)),{value:0,unit:'mm'});
 assert.equal(canonicalOverallLength(overallLengthPayload('','mm',true,true)),null);
 assert.throws(()=>canonicalOverallLength(overallLengthPayload('9223372036855','mm',false,true)));
});
test('measurement readback rejects stale or malformed revisions and mismatched canonical values',()=>{
 const expected={value:200,unit:'mm'},ack={revision:11,measurements:{overallLength:expected}};
 assert.equal(measurementSnapshotValid(ack),true);
 assert.equal(measurementMatches(ack,11,expected),true);
 assert.equal(measurementMatches(ack,10,expected),false);
 assert.equal(measurementMatches(ack,11,{value:201,unit:'mm'}),false);
 assert.equal(measurementMatches(ack,11,null),false);
 for(const bad of [null,{revision:11,measurements:{}},{revision:-1,measurements:{overallLength:null}},{revision:1.5,measurements:{overallLength:null}},{revision:11,measurements:{overallLength:{value:20,unit:'cm'}}}])assert.equal(measurementSnapshotValid(bad),false);
 assert.equal(measurementMatches({revision:11,measurements:{overallLength:null}},11,null),true);
});
