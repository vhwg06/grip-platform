import {test} from 'node:test';
import assert from 'node:assert/strict';
import {visibleAdminOrders,matchesOrder,QUEUE_FIRST,ACTIVE_ONLY} from '../src/features/admin/order-queue.ts';
const rows=[
 {id:'done',code:'DEMO-D',status:'delivered',customer_name:'Tên C',phone:'090 000 0003',created_at:'2026-01-03T12:00:00Z'},
 {id:'confirm',code:'DEMO-B',status:'confirmed',customer_name:'Tên B',customer_email:'demo-b@example.test',phone:'+84 90 000 0002',created_at:'2026-01-02T12:00:00Z'},
 {id:'pending',code:'DEMO-A',status:'pending',customer_name:'Tên A',phone:'0900000001',created_at:'2026-01-01T12:00:00Z'}
];
test('human order reference, name and formatted phone on authorized input projection',()=>{
 assert(matchesOrder(rows[0],' demo-d '));assert(matchesOrder(rows[1],'TÊN B'));
 assert(matchesOrder(rows[0],'(090) 000-0003'));assert(matchesOrder(rows[1],'0900000002'));assert(matchesOrder(rows[2],'+84 90 000 0001'));
 assert(matchesOrder(rows[1],' DEMO-B@EXAMPLE.TEST '));assert(!matchesOrder(rows[0],'demo-b@example.test'));assert(!matchesOrder(rows[0],'missing@example.test'));assert(!matchesOrder(rows[0],'0900000008'));assert(!matchesOrder(rows[0],'0'));
});
test('queue emphasizes active canonical states, All remains recent-first and search combines with status',()=>{
 assert.deepEqual(visibleAdminOrders(rows,'',QUEUE_FIRST).map(r=>r.id),['confirm','pending','done']);
 assert.deepEqual(visibleAdminOrders(rows,'','').map(r=>r.id),['done','confirm','pending']);
 assert.deepEqual(visibleAdminOrders(rows,'',ACTIVE_ONLY).map(r=>r.id),['confirm','pending']);
 assert.deepEqual(visibleAdminOrders(rows,'0900000003','delivered').map(r=>r.id),['done']);
 assert.equal(visibleAdminOrders(rows,'0900000003','pending').length,0);
 assert.deepEqual(rows.map(r=>r.id),['done','confirm','pending']);
});
