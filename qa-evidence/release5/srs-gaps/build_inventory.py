from pathlib import Path
import re,csv,collections
B=Path('/workspace/shared/grip-qa-spec-r2/srs')
OUT=Path('/workspace/shared/grip-qa-results/srs-gaps-r2')
P={x:(B/x/f'02-grip-{name}-srs.md') for x,name in [('Account','account'),('Aftersales','aftersales'),('BusinessSolutions','business-solutions'),('Content','content'),('Engagement','engagement'),('Membership','membership'),('Order','order'),('Promotions','promotions')]}
P.update(catalog=B/'catalog/srs_001_product.md',checkout=B/'checkout/checkout_srs.md')
M={}
def assign(m,ids,st,ev,note):
 for id in ids.split():M[(m,id)]=(st,ev,note)
A='account-r2/REPORT.md'; C='commerce-r2/REPORT-release5.md'; D='admin-r2/REPORT.md'; X='api-r2/evidence/api-results.json'; V='visual-r2/report.md'; S='storefront-r2/regression-cases.json'
assign('Account','ACC-PUB-001 ACC-PUB-002 AS-01','PASS',X+' AUTH-CUSTOMER, SIGNOUT-CUSTOMER','Synthetic existing customer sign-in and current-session logout.')
assign('Account','ACC-PUB-003 ACC-PUB-005 ACC-DEL-002 ACC-DEL-003 ACC-DEL-004 ACC-DEL-005 ACC-CHK-002 AS-03 AS-05','PASS',A,'Named actual UI assertions; sampled normal flows.')
assign('Account','ACC-PUB-004 ACC-DEL-001 AS-04','PASS',X+' VIEW-/me/profile, VIEW-/me/addresses; '+A,'Own account view and saved address operations.')
assign('Account','ACC-SAV-001 ACC-SAV-002','UNTESTED',A+'; storefront-r2/timing-cases.json','Lists and cart persist; cross-session saved list continuity and full Account entrypoint not established.')
assign('Account','ACC-ADM-001','PASS',D+'; '+X+' AUTH-STAFF','Independent staff signed in through admin surface.')
assign('Account','ACC-ADM-002 ACC-ADM-CUS-001 AS-14','PASS',D+'; '+X+' SUPPORT-ROLE, SUPPORT-LOOKUP','Admin/support role and normal human directory search.')
assign('Account','ACC-ADM-ACC-001 AS-18','UNTESTED',D,'Distinct login and role observed; full separate administrator and customer management routes still need dedicated proof.')
assign('Account','ACC-SEC-001 ACC-SEC-003 ACC-ADM-ACC-005 AS-19 ACC-CHK-006 AS-09','CONDITIONAL','—','SRS gates behavior on governing/auth/access/save capabilities; establish supported policy then exercise if applicable.')
assign('Account','ACC-ORD-001 ACC-ORD-002 ACC-ORD-003 AS-10 AS-11','UNTESTED',A+'; '+X+' VIEW-/orders','Order endpoint and hub observed; not each entry/related-action condition.')
assign('Account','AS-02','UNTESTED',V,'Admin invalid login observed, not customer invalid sign-in scenario.')
assign('Aftersales','AFS-RET-002','PASS',C,'Two bought units; qty3 blocked; qty1 accepted; next form balance1.')
assign('Aftersales','AFS-RET-001 AFS-RET-003 AFS-RET-006 AFS-WAR-002 AFS-CASE-001 AFS-CASE-002 AFS-PUB-001','UNTESTED',C,'Return/warranty journey and distinct refs confirmed; complete normative permutations not proved.')
assign('Aftersales','AFS-ADM-001 AFS-ADM-002 AFS-ADM-005','PASS','admin-r2/returns.json','Human order ref search, source order/line and canonical refreshed approved state.')
assign('Aftersales','AFS-RET-004 AFS-RET-005 AFS-RET-007 AFS-DMG-002 AFS-PART-002 AFS-QLT-002 AFS-QLT-003 AFS-WAR-003','CONDITIONAL','—','Fixture/policy-supported resolution, methods or evidentiary requirements must be defined; not automatic defect.')
assign('BusinessSolutions','BUS-I01 BUS-I03 BUS-I05','PASS',A,'Real company request, retained shared version1/2 and accepted quote handoff into company-referenced cart.')
assign('BusinessSolutions','BUS-I04 BUS-I06 BUS-I07','UNTESTED',A+'; '+C,'Handoff exists; B2B placement and inventory/promotion revalidation not demonstrated end to end.')
assign('Content','CNT-PUB-001 CNT-PUB-002 CNT-ADM-EDT-003 AS-01 AS-03 AS-04','PASS',X+' DRAFT, PUBLISH, LIVE-DRAFT','New draft absent from public collection, explicit publication visible, edit preserves live title.')
assign('Content','CNT-ADM-EDT-002 CNT-SEO-003','UNTESTED',X+' DRAFT, REVISION','Draft visibility and normal competing edits verified; all unpublished/archived routes and complete draft validations not yet proved.')
assign('Content','CNT-DIS-002 AS-14','PASS',S+' guide-topic/guide-wrong-topic','Published guide classification works; sampled topic filtering.')
assign('Content','CNT-DIS-005 CNT-PUB-GDE-001','UNTESTED',S+' guide-search-detail','Guide search/detail works; broad search indexing and guide structure not fully proved.')
assign('Content','CNT-PUB-008','BLOCKED','—','Scheduled failure fixture not supplied.')
assign('Content','CNT-DIS-005 AS-18','CONDITIONAL',S+' guide-search-detail','Search/save integration depends on global search and Product Card Save capability.')
assign('Content','CNT-SEC-001 CNT-SEC-002 CNT-SEC-003 AS-22','UNTESTED',D,'Support content read denied; publisher/editor capability combinations not fully exercised.')
assign('Engagement','ENG-SAV-003 ENG-SAV-004 ENG-SAV-006 ENG-SAV-009 ENG-SHR-003 ENG-SHR-006 AS-04 AS-08','PASS',A,'Named list created/renamed, exact dark variant saved/added, recipient read-only and revoked share denied.')
assign('Engagement','ENG-REV-008 ENG-MOD-003 ENG-MOD-005 AS-12 AS-13 AS-16','PASS',A,'Eligible completed purchase, review pending hidden, approved visible aggregate, hidden removed.')
assign('Engagement','ENG-MOD-006 AS-15','UNTESTED',A,'Approved 2-star review; explicit one-star neutrality and reject moderation policy not covered.')
assign('Engagement','ENG-REV-002 AS-11','UNTESTED',A,'Pre-fulfillment UI no-review state; all documented normal eligibility conditions not verified.')
assign('Engagement','ENG-SAV-008 AS-05','UNTESTED',S+'; '+A,'Cart stock change and saved list exact SKU each verified; upstream price/stock changes displayed in saved list itself not proved.')
assign('Membership','MEM-I02 MEM-I03 MEM-I07','PASS',A,'Ownership transfer, member removal preserves personal Account, inactive company blocked.')
assign('Membership','MEM-I05 MEM-I06','UNTESTED',A,'Member invitation management hidden, owner transfer verified; all ordinary management operations and actor permutations not yet tested.')
assign('Order','ORD-PLC-001 ORD-PLC-002 ORD-PLC-003 AS-01','PASS',X+' DOUBLE-CLICK, RECEIPT, RETRY; '+C,'Successful placement snapshot, failed sandbox tender/validation no order, duplicate submit one purchase.')
assign('Order','ORD-SNP-001 ORD-SNP-003 ORD-SNP-004','PASS',X+' RECEIPT; '+C,'Actual receipt preserved exact line/totals and pickup venue/collector.')
assign('Order','ORD-PUB-ACC-001 ORD-PUB-ACC-002 AS-06 AS-09 AS-11','PASS',X+' OTHER-HISTORY; '+C,'Own orders/history; guest lookup; eligible cancellation and reschedule confirmed.')
assign('Order','ORD-PUB-ACC-003 AS-05','UNTESTED',X+' OTHER-HISTORY','Other fixture own history unchanged, but canonical AS-05 requires two different placed orders and direct actual history verification.')
assign('Order','ORD-ENG-004 AS-14','PASS',A,'No review before delivery; completed order enabled actual moderation journey.')
assign('Order','ORD-DOC-001 AS-13','CONDITIONAL',X+' REAL-TENDER','Canonical document availability conditional. Synthetic provider/document fixture needed before receipt/invoice access acceptance.')
assign('Order','ORD-DOC-002 ORD-DOC-003','UNTESTED',X+' RECEIPT','Order snapshot checked, not a canonical provider purchase document.')
assign('Order','ORD-FUL-001 AS-08','BLOCKED','—','Known two-group fulfillment fixture not supplied; do not claim one group certifies split.')
assign('Order','ORD-ACT-003 ORD-CAN-001 ORD-CAN-004 ORD-RSC-001 ORD-RSC-002 ORD-RSC-003','UNTESTED',C,'Happy paths confirmed; state-specific eligibility, stale operations and preserved unrelated group not proven.')
assign('Promotions','PRO-I02 PRO-I06','PASS',C+'; '+X+' COUPON-LAST, COUPON-EXHAUSTED, RETRY','Two real quotes; one redemption; disabled coupon rejects, no duplicate placement.')
assign('Promotions','PRO-I01 PRO-I04 PRO-I07','UNTESTED',C,'Regular and effective amounts, disabled/exhausted validated; future/expiry/conditions and historical order after later edit unverified.')
assign('catalog','BR-001 BR-006 BR-013','UNTESTED',D+'; '+S,'Typed dimension/enum/pack creation and selected combination generation shown; each domain rule and referenced BDD case needs specific acceptance.')
assign('catalog','BR-003 BR-007 BR-016','UNTESTED',X+' CATALOG, SKU-*; '+S,'Public model projection and two finishes verified; complete canonical typed identity/default and lifecycle permutations open.')
assign('catalog','BR-012 BR-017','PASS',D+'; admin-r2/publish-rerun.json','Targeted readiness errors, successful publication recheck and normal competing tab stale revision; full catalog BDD remains open.')
assign('catalog','BR-011 BR-010','UNTESTED',D+'; '+S,'Gallery primary, explicit default, typed SKU, stale revision observed; fallback/media and default transition permutations open.')
assign('checkout','C-I01 C-I03 C-I04 C-I06 C-I07 C-I10 C-I12 C-I13','PASS',X+' QUOTE-*, LAST-STOCK, DOUBLE-CLICK; '+C,'Targeted confirmed constraints, location and pricing, pickup alternate collector not ready-on-place, selected assembly and rejected tender/no partial order.')
assign('checkout','C-I02 C-I11','UNTESTED',X+' LAST-STOCK, VALIDATE-SLOT; '+C,'Stock constraint and slot validation independently checked; distinct fulfillment/stock contexts and service date modes still open.')
assign('checkout','C-I05','BLOCKED',X+' CAPACITY','Known last service capacity fixture unavailable; final merchandise unit is separate.')
assign('checkout','C-I08 C-I09','CONDITIONAL','Promotions/Membership reconciliation required','IKEA evidence model; resolve GRIP-specific timely identification and reward applicability; no assumption IKEA Family rewards are in scope.')
assign('Order','AS-05','PASS','srs-gaps-r2/cross-journeys.json SRS-GAP-ORDER-AS05','Two distinct customer accounts each purchased real synthetic order, normal own histories exactly one and disjoint. Does not certify every authorization boundary.')
assign('Order','ORD-PUB-ACC-003','UNTESTED','srs-gaps-r2/cross-journeys.json SRS-GAP-ORDER-AS05','Normal separate account histories verified; complete authorization isolation still not certified.')
assign('Promotions','PRO-I07','PASS','srs-gaps-r2/cross-journeys.json SRS-GAP-PRO-I07','Staff disables used coupon via UI; new quote 409; historical complete purchase snapshot and total unchanged. Sampled disable lifecycle.')
# Earlier quick-add attempts raced before the confirmation. Confirmed-cart regression passes;
# catalog cart-preservation and pre-confirmation navigation semantics are separately assessed.
assign('checkout','C-I08','AMBIGUOUS','checkout/06-membership-reconciliation.md','IKEA reference model membership benefits timing is not the same as GRIP optional BusinessContext, which introduces no member-only pricing. Confirm normative applicability; test GRIP explicit company selection separately.')
assign('checkout','C-I09','CONDITIONAL','checkout/05-promotions-reconciliation.md §7','No loyalty reward wallet introduced; absent separate approved rewards capability, scenario not applicable to V1. Do not count as pass or product fault.')
assign('catalog','SC-GREEN-MODEL-008','PASS','admin-r2/publish-rerun.json typed publication; storefront-r2/regression-cases.json publish-typed, pack-two-pdp','Actual valid typed draft published and readable public; outward state demonstrated, not transaction internals.')
assign('catalog','SC-GREEN-MODEL-007','UNTESTED','admin-r2/publish-rerun.json explicit invalid publication semantic 422','Sample readiness blockers and semantic fields checked; exact missing name/invalid category combination not asserted; no persistence internals examined.')
assign('catalog','SC-GREEN-MODEL-012','UNTESTED','admin-r2/publish-rerun.json actual stale editor rejected','Actual competing stale edit rejected; specific publish command against stale revision and no new mutation need matched BDD run.')
assign('catalog','SC-GREEN-PUBLIC-008','UNTESTED','storefront-r2/regression-cases.json page1/page2; api-r2/evidence/api-results.json PAGING','Pagination and category switching independently seen; exact same filtered-page combination required.')
assign('catalog','SC-GREEN-PUBLIC-004','UNTESTED','api-r2/evidence/api-results.json SKU-natural/SKU-dark','One finish exact resolution observed, not required Color/Size partial/incompatible/Inactive permutations.')
assign('catalog','SC-GREEN-GENERATION-005','UNTESTED','admin-r2/REPORT.md','Selected generation observed, not exact six-combination/two-created/four-unpersisted scenario.')
BD=Path('/workspace/shared/grip-qa-spec-bdd-924e743')
bdd={r['scenario_id']:r for r in csv.DictReader((BD/'BDD-SCENARIOS.csv').open())}
rows=[]
def add(m,id,kind,file,line,title,description=''):
 st,ev,note=M.get((m,id),('UNTESTED','—','No matching explicit independently executed release5 case established.'))
 rows.append(dict(module=m,key=m+':'+id,id=id,kind=kind,source=str(file.relative_to(B)),line=line,title=title,requirement_excerpt=description,status=st,evidence=ev,reason=note))
pat=re.compile(r'^#{2,5}\s+((?:ACC|AFS|CNT|ENG|ORD|BUS|MEM|PRO|AS)-[A-Z0-9-]+|C-I\d+)\s*(?:[—–-]\s*)?(.*)$')
for m,f in P.items():
 lines=f.read_text().splitlines()
 for i,l in enumerate(lines):
  q=pat.match(l)
  if q:
   id,title=q.groups();end=next((j for j in range(i+1,len(lines)) if lines[j].startswith('#')),len(lines))
   body=' '.join(x.strip() for x in lines[i+1:end] if x.strip() and x.strip()!='---')[:420]
   add(m,id,'BDD_SCENARIO' if id.startswith('AS-') else 'EXPLICIT_REQUIREMENT',f,i+1,title or id,body)
  if m=='catalog' and re.match(r'^\| BR-\d+',l):
   parts=[x.strip() for x in l.split('|') if x.strip()]
   add(m,parts[0],'BUSINESS_REQUIREMENT',f,i+1,parts[1],' | '.join(parts[2:]))
  if m=='catalog' and 'SC-GREEN-' in l and 'through' in l:
   x=re.search(r'(SC-GREEN-[A-Z]+)-(\d+) through (\d+)',l)
   if x:
    for n in range(int(x[2]),int(x[3])+1):
     id=x[1]+'-'+str(n).zfill(3)
     spec=bdd[id]; bf=BD/spec['spec_file']; start=int(spec['source_line'])-1; blines=bf.read_text().splitlines(); end=next((j for j in range(start+1,len(blines)) if blines[j].lstrip().startswith('@') or blines[j].lstrip().startswith('Rule:')),len(blines))
     desc=' '.join(t.strip() for t in blines[start+1:end] if t.strip())
     st,ev,note=M.get((m,id),('UNTESTED','—','Approved original normative Gherkin recovered, exact Given/When/Then not independently matched by recorded release5 evidence.'))
     rows.append(dict(module=m,key=m+':'+id,id=id,kind='CATALOG_BDD_SCENARIO',source='spec-bdd-924e743/'+spec['spec_file'],line=spec['source_line'],title=spec['original_scenario_name'],requirement_excerpt=desc,status=st,evidence=ev,reason=note))
with (OUT/'inventory.csv').open('w') as out:
 w=csv.DictWriter(out,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
# Domain/UX sections and reconciliations remain open as additional requirements beyond ID register.
with (OUT/'unnumbered-sections.csv').open('w') as out:
 w=csv.writer(out);w.writerow(['module','source','line','section','classification','status','note'])
 for m,f in P.items():
  for i,l in enumerate(f.read_text().splitlines(),1):
   if re.match(r'^#{1,3}\s+\d+[.]\s',l):
    name=re.sub(r'^#+\s+','',l);lower=name.lower()
    context=any(t in lower for t in ('purpose','terminology','boundary','ownership','scope','non-goals','non-scope','final product position','final module definition','open decisions','traceability','legacy removal','research','actors','principle','invariants','acceptance scenarios'))
    w.writerow([m,str(f.relative_to(B)),i,name,'CONTEXT_OR_POLICY_REVIEW' if context else 'SECTION_REQUIRES_DECOMPOSITION','NOT_A_CASE_COUNT','No pass assigned at heading level; individually map normative clauses to independent product scenarios.'])
 for f in sorted(B.rglob('*.md')):
  if f in P.values():continue
  name=f.name.lower();kind='RECONCILIATION_OR_CROSS_MODULE_CONTRACT' if any(t in name for t in ('reconciliation','contract','dependency','semantic')) else 'SUPPORTING_REFERENCE_OR_UX'
  w.writerow([str(f.relative_to(B)).split('/')[0],str(f.relative_to(B)),1,f.name,kind,'REVIEW_REQUIRED','Identify normative adopted decisions vs research/exclusions; no heading counted as acceptance.'])
print('ROWS',len(rows),'BY_KIND',collections.Counter(r['kind'] for r in rows),'BY_STATUS',collections.Counter(r['status'] for r in rows))
for m in P:print(m,collections.Counter(r['status'] for r in rows if r['module']==m))
