import test from 'node:test';
import assert from 'node:assert/strict';
import {canUsePackDimensionRole} from '../src/features/admin/packDimensionRole.ts';

test('explicit Pack role requires a Pack master reference; other roles unchanged',()=>{
 const ref=(target_kind)=>({value_kind:'master_reference',target_kind});
 assert.equal(canUsePackDimensionRole('pack',ref('pack')),true);
 assert.equal(canUsePackDimensionRole('pack',ref('material')),false);
 assert.equal(canUsePackDimensionRole('pack',ref('finish')),false);
 assert.equal(canUsePackDimensionRole('pack',ref(null)),false);
 assert.equal(canUsePackDimensionRole('pack',{value_kind:'enum',target_kind:null}),false);
 assert.equal(canUsePackDimensionRole('pack',{value_kind:'number',target_kind:null}),false);
 assert.equal(canUsePackDimensionRole('pack',undefined),false);
 assert.equal(canUsePackDimensionRole('other',ref('material')),true);
 assert.equal(canUsePackDimensionRole('finish',{value_kind:'enum',target_kind:null}),true);
});
