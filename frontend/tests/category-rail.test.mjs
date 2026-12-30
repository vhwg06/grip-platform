import test from 'node:test';
import assert from 'node:assert/strict';
import {categoryRailAvailability} from '../src/features/storefront/rail-navigation.ts';

test('category rail navigation reflects the actual scroll bounds',()=>{
 assert.deepEqual(categoryRailAvailability(0,500,500),{back:false,forward:false});
 assert.deepEqual(categoryRailAvailability(0,500,1200),{back:false,forward:true});
 assert.deepEqual(categoryRailAvailability(350,500,1200),{back:true,forward:true});
 assert.deepEqual(categoryRailAvailability(699.75,500,1200),{back:true,forward:false});
 assert.deepEqual(categoryRailAvailability(0,1200,1200),{back:false,forward:false});
 assert.deepEqual(categoryRailAvailability(0,0,1200),{back:false,forward:false});
});
