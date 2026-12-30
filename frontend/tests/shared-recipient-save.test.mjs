import test from 'node:test';
import assert from 'node:assert/strict';
import {sharedRecipientSavePath} from '../src/features/accountbiz/shared-recipient-save.ts';

const product={id:'p one',variants:[{id:'variant + one'},{id:'other'}]};
test('shared recipient save targets their own default list with the exact current selection',()=>{
 assert.equal(sharedRecipientSavePath({product_id:'p one',variant_id:'variant + one'},product),'/engagement/lists/default/items/p%20one?variant_id=variant%20%2B%20one');
 assert.equal(sharedRecipientSavePath({product_id:'p one',variant_id:''},product),'/engagement/lists/default/items/p%20one');
 assert.equal(sharedRecipientSavePath({product_id:'p one',variant_id:'stale'},product),undefined);
 assert.equal(sharedRecipientSavePath({product_id:'p other',variant_id:'other'},product),undefined);
 assert.equal(sharedRecipientSavePath({product_id:'p one',variant_id:'other'},undefined),undefined);
});
