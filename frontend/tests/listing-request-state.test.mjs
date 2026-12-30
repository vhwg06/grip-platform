import test from 'node:test';
import assert from 'node:assert/strict';
import {listingRequestState} from '../src/features/storefront/listing-request-state.ts';

test('a listing exposes results and count only for the current filter key',()=>{
 assert.equal(listingRequestState('bench','',''),'pending');
 assert.equal(listingRequestState('bench','bench',''),'ready');
 assert.equal(listingRequestState('sofa','bench',''),'pending');
 assert.equal(listingRequestState('sofa','','bench'),'pending');
 assert.equal(listingRequestState('sofa','','sofa'),'failed');
 assert.equal(listingRequestState('sofa','sofa',''),'ready');
});
