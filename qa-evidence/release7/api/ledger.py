import csv,collections
from pathlib import Path
OUT=Path('/workspace/shared/grip-qa-results/api-r4')
SPEC=Path('/workspace/shared/grip-qa-spec-bdd-r7/BDD-SCENARIOS.csv')
R6='acf89a0fc854db565cd49e562d9ab06cfadf5f53';R7='9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd'
admin6='qa/release6-admin:qa-evidence/release6/admin/FINAL.md';admin7='qa/release7-admin:qa-evidence/release7/admin/FINAL.md'
var6='qa/release6-variant:qa-evidence/release6/variant/FINAL.md';var7='qa/release7-variant:qa-evidence/release7/variant/FINAL.md'
store6='qa/release6-storefront:qa-evidence/release6/storefront/REPORT.md';store7='qa/release7-storefront:qa-evidence/release7/storefront/REPORT.md + bdd-cases.json'
api6='qa/release6-api:qa-evidence/release6/api/catalog-results.json + REPORT.md'
api7='qa/release7-api:qa-evidence/release7/api/bulk-results.json + media-results.json'
S6={};S7={}
def setrows(M,p,ns,status,ref,detail=''):
 for n in ns:M[f'SC-GREEN-{p}-{n:03d}']=(status,ref,detail)
seq=lambda a,b:list(range(a,b+1))
setrows(S6,'MASTER',seq(1,7),'PASS',admin6);setrows(S6,'MASTER',[8],'PARTIAL',admin6)
setrows(S6,'MODEL',[3,6,11,12],'PASS',admin6)
setrows(S6,'MODEL',[2,5,9,10,14,15],'FAIL',admin6)
setrows(S6,'MODEL',[1,4,8,13],'PARTIAL',admin6,'MODEL013 partial deletion only, exact all lifecycles blocked.')
setrows(S6,'MODEL',[7,16],'BLOCKED',admin6)
setrows(S6,'VARIANT',[1,4,9],'PARTIAL',admin6);setrows(S6,'VARIANT',[10],'PASS',admin6)
setrows(S6,'VARIANT',[2,3,7,11,12],'PASS',var6);setrows(S6,'VARIANT',[5,6,13],'PARTIAL',var6);setrows(S6,'VARIANT',[8],'BLOCKED',var6)
setrows(S6,'PUBLIC',seq(1,8),'PASS',store6);setrows(S6,'PREVIEW',seq(1,4),'PASS',store6)
setrows(S6,'GENERATION',seq(1,8),'PASS',api6);setrows(S6,'BULK',[1],'PASS',api6);setrows(S6,'BULK',seq(2,5),'UNTESTED',api6,'Fixture/runtime reset; no exact execution.')
setrows(S7,'MASTER',[8],'PASS',var7)
setrows(S7,'MODEL',[2,5,8,9,10,12,13,14,15],'PASS',admin7)
setrows(S7,'MODEL',[1],'PARTIAL',admin7,'R7 correct name-derived slug; full aggregate ownership clause ungraded.')
setrows(S7,'VARIANT',[1,8],'PASS',admin7)
setrows(S7,'VARIANT',[4,5,6,9,13],'PASS',var7)
setrows(S7,'PUBLIC',seq(1,8),'PASS',store7);setrows(S7,'PREVIEW',seq(1,4),'PASS',store7)
setrows(S7,'BULK',[3],'PASS',api7,'Exact default guard mixed UI batch and last sale-ready semantic refusal both independently verified.')
setrows(S7,'BULK',[4],'PASS',api7,'Actual valid two-row UI assignments 200/200 and actual used per-item contract returns MASTER_INACTIVE/MASTER_KIND_MISMATCH 422. Canonical does not require different Pack payload in one mixed batch.')
setrows(S7,'BULK',[5],'PARTIAL',api7,'Two-row ordered same-model UI assignment succeeds; foreign owned synthetic ProductImage 422 INVALID_VARIANT_MEDIA_ASSIGNMENT and subsequent valid item 200, but exact mixed-row batch not exposed by shared picker.')
setrows(S7,'BULK',[2],'PASS','qa/release7-api:qa-evidence/release7/api/bulk-price-mixed-results.json','Same zero-price ordinary UI batch with min=0 valid: active last default 409 VARIANT_NOT_SALE_READY retained 120000, inactive 200 updated to0, visible per-item failure/updated; valid retained. No skipped item in exact two-row Given.')
rows=list(csv.DictReader(SPEC.open()))
for x in rows:
 id=x['scenario_id'];s,ev,n=S6[id]
 x.update(r6_candidate=R6,r6_status=s,r6_evidence=ev,r6_notes=n)
 if id in S7:
  t,ev7,n7=S7[id];x.update(r7_candidate=R7,r7_status=t,r7_evidence=ev7,r7_notes=n7,latest_status=t,latest_verified_candidate=R7)
 else:
  x.update(r7_candidate=R7,r7_status='NOT_RERUN',r7_evidence='',r7_notes='No exact R7 execution established; preserve separate prior evidence, no conversion to current pass.',latest_status=s,latest_verified_candidate=R6)
with (OUT/'catalog-62-ledger.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
print('R6',collections.Counter(x['r6_status'] for x in rows))
print('R7 current direct',collections.Counter(x['r7_status'] for x in rows))
print('Cumulative only',collections.Counter(x['latest_status'] for x in rows))
