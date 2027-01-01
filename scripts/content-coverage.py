"""Conservatively map Content SRS obligations and design frame IDs to implementation and QA."""
import csv,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]; docs=root/'docs'
fields='module,id,requirement_or_frame,route,component,api,migration,test,coverage,evidence_or_gap,source'.split(',')
api_test='backend/tests/content_acceptance.py'
ui_test='frontend/tests/smoke-content.py'
unit_test='frontend/tests/content-domain.test.mjs'
routes={
 'public':('#/content; #/content/:slug','Content.svelte / Reading.svelte','GET /content; GET /content/{slug}; GET /content-media/{id}; GET /content-taxonomy; GET /catalog/products'),
 'edit':('#/admin/content/new; #/admin/content/:id','ContentAdmin.svelte','POST /admin/content; PUT /admin/content/{id}; POST /admin/editorial-media; POST /admin/content/taxonomy'),
 'list':('#/admin/content','ContentAdmin.svelte','GET /admin/content'),
 'preview':('#/admin/content/:id/preview','ContentAdmin.svelte / Reading.svelte','GET /admin/content/{id}; GET /catalog/products'),
 'act':('#/admin/content/:id','ContentAdmin.svelte','POST /admin/content/{id}/{publish|unpublish|archive}'),
 'schedule':('#/admin/content/:id','ContentAdmin.svelte','PUT /admin/content/{id}/schedule'),
 'feature':('#/admin/content/featured; #/admin/content/:id','ContentAdmin.svelte / Content.svelte','PUT /admin/content/{id}/feature; GET /content'),
}
def row(id,name,group,status,gap,test,source):
 route,component,api=routes[group]
 return dict(module='Content',id=id,requirement_or_frame=name,route=route,component=component,api=api,migration='0500_content.sql; 0501_content_taxonomy.sql; 0502_content_media.sql',test=test,coverage=status,evidence_or_gap=gap,source=source)
specific={}
def spec(ids,group,status,gap,test):
 for id in ids.split():specific[id]=(group,status,gap,test)
spec('CNT-ADM-EDT-002 CNT-ADM-EDT-003 CNT-PUB-001 CNT-PUB-002 CNT-PUB-003 CNT-ARC-001 CNT-ARC-002 AS-01 AS-03 AS-04 AS-05 AS-20','act','verified behavior','Draft, explicit publish/unpublish, immutable published snapshot, archival; independent public and admin requests.',api_test+'; '+unit_test+'; '+ui_test)
spec('CNT-PUB-004 CNT-PUB-005 CNT-PUB-007 AS-06 AS-07 AS-08','schedule','verified behavior; timezone input UI partial','Persist UTC deadline and approved snapshot; future publication, expiry, cancellation and invalid time order tested. Dedicated timezone picker not present.',api_test+'; '+unit_test)
spec('CNT-PUB-008','schedule','partial','Scheduled invalid reference failure tested as TypeScript domain behavior; DB outage error handling requires failure injection.',unit_test)
spec('CNT-PUB-006','schedule','partial','Editor and list expose both schedule deadlines; specific schedule states need per-frame browser assertions.',ui_test)
spec('CNT-SEO-001 CNT-SEO-003','public','verified behavior','Slug ownership across draft/live/queued; draft/unpublished URL excluded; alias redirects not specified.',api_test+'; '+unit_test)
spec('CNT-SEO-002','public','partial','HTML title and description rendered client-side; indexable server-rendered metadata not verified.',ui_test)
spec('CNT-ADM-PRV-001 CNT-ADM-PRV-002 AS-02','preview','verified representative','Preview uses shared public rendering, guarded by staff route. Public draft invisibility checked separately.',api_test+'; '+ui_test)
spec('CNT-ADM-PRV-003','preview','partial','Canonical products resolved; per-variant/advisory coverage and source rendering unverified.',api_test)
spec('CNT-ADM-LST-001 CNT-ADM-LST-002 CNT-ADM-LST-003','list','partial','Inventory, text search and filters implemented; full state matrix not yet browser-asserted.',ui_test)
spec('CNT-ADM-EDT-001 CNT-ADM-EDT-004 CNT-BLK-003','edit','partial','Type, add/edit/reorder/remove allowed blocks; missing dedicated per-block browser assertions.',ui_test)
spec('CNT-BLK-002','edit','verified behavior','No arbitrary HTML/scripts; known block semantics.',unit_test+'; backend/src/content.rs unit tests')
spec('CNT-BLK-001','edit','partial','Typed media, heading, paragraph, product/set, CTA, related, callout; combined text+media not yet distinct.',unit_test)
spec('CNT-BLK-004 CNT-ADM-EDT-006 CNT-A11Y-001 AS-21','edit','verified representative','Required fields, block context validation, media alt, invalid references rejected. Screen-level field error fidelity unverified.',api_test+'; '+unit_test)
spec('CNT-TAX-001 AS-14','edit','verified behavior','Staff creates stable controlled taxonomy labels; unknown and duplicate assignment rejected. Public list, edit selection and tagged detail exercised live.',api_test+'; frontend/tests/live-content.py')
spec('CNT-TAX-002 CNT-TAX-003 CNT-DIS-002','public','verified representative','Topic labels distinct from semantic item type; validated discovery filtering.',ui_test+'; '+unit_test)
spec('CNT-CAT-001 CNT-CAT-002 CNT-ADM-EDT-005 AS-09','edit','partial','Typed product/set/category refs, searchable product filter, dynamic categories, server canonical visibility validation. Related content search and exact picker state QA remain.',api_test+'; '+ui_test)
spec('CNT-CAT-003 CNT-PUB-LND-002 CNT-PUB-ART-003 CNT-MED-002 AS-10 AS-17 AS-18','public','partial','Uses canonical Catalog ProductCard current projection and actions; dedicated Content commerce-change and Save tests needed.',api_test)
spec('CNT-CAT-004 AS-11','public','partial','Invalid product prevented at publish; read projection omits missing cards; public degraded screen needs independent assertion.',api_test+'; '+unit_test)
spec('CNT-CAT-005','edit','partial','No authoritative product price fields; editorial author guidance to discourage volatile claims needs work.',unit_test)
spec('CNT-REL-001 CNT-REL-002 CNT-REL-003 AS-12 AS-13','public','partial','Stable content-ID links selected from published projection; backend rejects unresolved/self references. Public archival degradation needs independent UI assertion.',ui_test)
spec('CNT-DIS-003 CNT-CUR-001 CNT-CUR-003','feature','verified representative','Feature rank separate from lifecycle. Dedicated staff featured/available inventory and rank ordering; one defined Ideas group. Browser test creates placement and observes public hub.',api_test+'; frontend/tests/live-content.py')
spec('CNT-CUR-002 AS-15 AS-16','feature','verified behavior','Unpublished/archived/draft items cannot become public via featured eligibility.',api_test+'; '+unit_test)
spec('CNT-DIS-004 CNT-DIS-005','public','partial','Public projection includes featured rank. Global Search block implementation being verified; dedicated Home consumption not currently established.',ui_test)
spec('CNT-TYPE-001 CNT-TYPE-002 CNT-TYPE-003 CNT-TYPE-004 CNT-DIS-001 CNT-PUB-ART-001 CNT-PUB-ART-002 CNT-PUB-GDE-001 CNT-PUB-GDE-002 CNT-PUB-LND-001 CNT-PUB-LND-003','public','partial','Public discovery, article/guide/landing shared semantic hierarchy. Original editorial asset/copy absent; detail and edge-state QA needed.',ui_test)
spec('CNT-PUB-GDE-003 AS-19','public','partial','Canonical Catalog/Business CTA present; downstream service integration must be verified.',ui_test)
spec('CNT-A11Y-002 CNT-A11Y-003','public','partial','H1/H2/H3 hierarchy, meaningful links; full WCAG browser audit pending.',ui_test)
# Explicit scoped browser/API evidence for the three digit-bearing A11Y IDs.
a11y_test='frontend/tests/content-reading-layout-browser.py'
spec('CNT-A11Y-001','edit','verified representative','Actual uploaded informative image: missing and whitespace alt publish422, saved/public/media state untouched; editor blocked, private preview warning, explicit meaningful alt save/publish and live image/readback. Other media variants and full visual acceptance remain open.',api_test+'; '+unit_test+'; '+a11y_test)
spec('CNT-A11Y-002','public','partial','Actual Article/Guide authored single h1 and ordered semantic h2/ol h3 outline at 390/1440. Structured authored blocks retained; broader heading edge cases and full WCAG audit remain open.',ui_test+'; '+a11y_test)
spec('CNT-A11Y-003','public','partial','Actual meaningful category/related/Business links and repeated generic Business CTA: authored name retained, visible associated destination/action description, distinct associations and actual normal-text contrast >=4.5, exact public intake/hub and private preview routes, keyboard navigation without request submission. Broader link contexts and full WCAG audit remain open.',ui_test+'; '+a11y_test+'; frontend/tests/content-business-origin-browser.py')
spec('CNT-SEC-001 CNT-SEC-002 CNT-SEC-003 AS-22','act','verified behavior','Backend staff guard protects create/edit/lifecycle; unauthorized public client rejected; production role provisioning separated.',api_test)
spec('CNT-MED-001','edit','verified representative','Bounded staff image upload, private preview, public-only eligibility and alt tested on live API/browser. Reusable generic library is optional; full image decode validation remains a hardening item.',api_test+'; frontend/tests/live-content.py')
srs=[]
for f in sorted((docs/'srs/Content').glob('*.md')):
 if not f.name.startswith(('02-','04-','05-')):continue
 for i,line in enumerate(f.read_text().splitlines(),1):
  match=re.match(r'^#{1,6}\s+((?:CNT-[A-Z0-9-]+-\d+|AS-\d+))\s*[—–-]\s*(.*)',line)
  if match:
   id,name=match.groups();group,status,gap,test=specific.get(id,('public','open','Individual obligation not yet mapped or tested.',''))
  elif re.match(r'^#{1,6}\s+\d+\b',line):
   id=f'{f.stem} §{re.search(r"\d+(?:\.\d+)*",line)[0]}';name=line.lstrip('# ')
   group='public';status='open';gap='Section-level obligations remain open; see individually mapped child requirements and cross-module reconciliation.';test=''
   if 'reconciliation' in f.name and 'Public Content' in name:
    status='partial';gap='Canonical product data, Business CTA supported; exact upstream integration, pricing and source visuals need independent acceptance.'
  else:continue
  srs.append(row(id,name,group,status,gap,test,f'docs/srs/Content/{f.name}:{i}'))
figma=[]
for f in csv.DictReader(open(docs/'figma-coverage.csv')):
 if f['module']!='Content':continue
 n=f['frame'];a=n.lower()
 if 'content admin' not in a:group='public'
 elif 'inventory' in a:group='list'
 elif 'featured' in a:group='feature'
 elif 'preview' in a:group='preview'
 elif 'schedule' in a:group='schedule'
 elif any(x in a for x in ['publish','archive']) and not any(x in a for x in ['draft','no changes']):group='act'
 else:group='edit'
 gap='Corresponding route/state implementation exists; actual frame appearance and viewport-specific behavior not compared to source. '
 if 'cancel schedule' in a:gap+='Dedicated cancellation confirmation implemented; API tested; exact state screenshot unverified.'
 elif 'featured' in a:gap+='Dedicated featured/available inventory and rank ordering implemented; drag reorder and exact geometry unverified.'
 elif 'picker' in a:gap+='Human-readable filtered product picker and dynamic category list; exact state unverified.'
 elif 'loading' in a or 'failure' in a:gap+='Generic busy/error UI; specific network/throttle failure capture not yet run.'
 elif 'degraded' in a:gap+='Unavailable reference omits product card; no separate screen/viewport screenshot.'
 else:gap+='Metadata and geometry only.'
 figma.append(row(f['node_id'],n,group,'partial; visual unverified',gap,ui_test+'; '+api_test,'Figma 514:557'))
for target,rows in [('coverage-content-srs.csv',srs),('coverage-content-figma.csv',figma)]:
 with open(docs/target,'w',newline='') as f:
  w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
 print(target,len(rows))
