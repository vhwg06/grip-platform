"""Rebuild conservative project-wide evidence ledgers; do not certify parity."""
import csv,re,json,collections
from pathlib import Path
root=Path(__file__).resolve().parents[1]; docs=root/'docs'
def read(p):return list(csv.DictReader(open(p,newline='')))
def write(name,cols,rows):
 with open(docs/name,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rows)
def first(r,*keys):return next((r[k] for k in keys if r.get(k)), '')
def normal(r):
 return {'module':first(r,'module','figma_section'),'id':first(r,'id','node_id','node','srs_id','requirement'),
  'requirement_or_frame':first(r,'requirement_or_frame','frame','source_claim','requirement'),
  'route':first(r,'route','ui_route'),'component':first(r,'component','frontend'),'api':first(r,'api','api_db'),
  'migration':first(r,'migration','migrations'),'test':first(r,'test','related_tests','evidence_scope','evidence_scope_not_per_frame'),
  'functional_status':first(r,'functional_status','acceptance_status','coverage','status') or 'open',
  'evidence_or_gap':first(r,'evidence_or_gap','implementation_limit'),'source':first(r,'source'),
  'visual_acceptance':first(r,'visual_acceptance','visual_status') or 'unverified'}
base=read(docs/'figma-coverage.csv');mapped=collections.defaultdict(list)
for p in docs.glob('coverage-*-figma.csv'):
 for r in read(p):
  n=normal(r);n['worker_matrix']=p.name;mapped[n['id']].append(n)
for r in json.load(open(docs/'storefront-coverage.json')):
 detail=not '/ browse' in r['name'].lower()
 mapped[r['node']].append({'route':'#/products/:slug' if detail else '#/catalog','component':'Detail.svelte' if detail else 'Browse.svelte','api':'GET /catalog/products; GET /catalog/products/{slug}; POST /catalog/products/{slug}/resolve','migration':'see docs/coverage-storefront.md','test':'frontend/tests/storefront-browser.cjs; frontend/tests/storefront-live.cjs; backend/tests/catalog_public_acceptance.py','functional_status':r['status'],'visual_acceptance':'partial source comparison; no exact parity' if r['node']=='864:4562' else 'unverified','evidence_or_gap':r['notes'],'worker_matrix':'storefront-coverage.json'})
for r in base:
 m=mapped.get(r['node_id'],[])
 for k in ['route','component','api','migration','test','functional_status','evidence_or_gap','worker_matrix','visual_acceptance']:
  r[k]=' | '.join(dict.fromkeys(x.get(k,'') for x in m if x.get(k))) if m else 'open: missing worker frame mapping' if k=='functional_status' else 'unverified' if k=='visual_acceptance' else ''
write('MASTER-FIGMA.csv',list(base[0].keys()),base)
master=[]
for p in docs.glob('coverage-*-srs.csv'):
 for r in read(p):
  n=normal(r);n['worker_matrix']=p.name
  if not n['module']:n['module']=n['source'].split('/')[2] if n['source'].startswith('docs/srs/') else 'unspecified'
  master.append(n)
for line in (docs/'coverage-storefront.md').read_text().splitlines():
 if not line.startswith('| ') or line.startswith('| SRS ID'):continue
 v=[i.strip() for i in line.split('|')[1:-1]]
 if len(v)!=3 or not re.search(r'BR-|PUBLIC-|^P00|§',v[0]):continue
 master.append({'module':'catalog','id':v[0],'requirement_or_frame':v[1],'route':'#/catalog; #/products/:slug','component':'Browse.svelte / Detail.svelte','api':'GET /catalog/products; POST /catalog/products/{slug}/resolve','migration':'see worker ledger','test':'see docs/coverage-storefront.md evidence key','functional_status':'worker-scoped evidence; not whole requirement certification','evidence_or_gap':v[2],'source':'docs/srs/catalog/srs_001_product.md or reconciliation; see worker ledger','worker_matrix':'coverage-storefront.md'})
cols='module id requirement_or_frame route component api migration test functional_status evidence_or_gap source worker_matrix'.split()
write('MASTER-SRS.csv',cols,master)
registry=[];index=[]
def sourcefile(r):
 s=r.get('source','');return s.split('.md:')[0]+'.md' if '.md:' in s else s
for p in sorted((docs/'srs').rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(root).as_posix();mod=p.parent.name
 lines=p.read_text().splitlines();kind='structured source' if p.suffix=='.json' else 'research/design evidence' if any(x in p.name for x in ('research','ui-ux','guide')) else 'spec / reconciliation / governance'
 registry.append({'source':rel,'module':mod,'type':kind,'lines':len(lines)})
 if p.suffix!='.md':continue
 for ln,line in enumerate(lines,1):
  heading=re.match(r'^#{1,6}\s+(.+)',line);tableid=re.match(r'^\|\s*([A-Z][A-Z0-9-]+-\d{2,4})\s*\|',line)
  if not heading and not tableid:continue
  title=heading[1] if heading else line.strip();explicit=re.match(r'^([A-Z][A-Z0-9-]+-\d{2,4})(?:\s|$)',title)
  ident=explicit[1] if explicit else tableid[1] if tableid else f'{p.stem}:L{ln}'
  matches=[]
  for r in master:
   rid=r['id'];src=sourcefile(r)
   same=src==rel or (not rel.endswith('README.md') and r['module'].lower().replace(' ','')==mod.lower().replace(' ',''))
   if same and ((explicit or tableid) and re.search(r'(?<![A-Z0-9-])'+re.escape(ident)+r'(?![A-Z0-9-])',rid) or (heading and (r.get('requirement_or_frame','').strip().lower()==title.strip().lower() or src==rel and r.get('source','').endswith(':'+str(ln))))):matches.append(r)
  index.append({'source':rel,'line':ln,'section_id':ident,'heading_or_table_requirement':title,'scope':kind,'mapped_worker_rows':' | '.join(x['worker_matrix']+'#'+x['id'] for x in matches),'status':'worker evidence linked; review actual status' if matches else 'open: no direct obligation mapping'})
write('SRS-SOURCE-INDEX.csv',['source','line','section_id','heading_or_table_requirement','scope','mapped_worker_rows','status'],index)
write('SRS-REGISTRY.csv',['source','module','type','lines'],registry)
counts=collections.Counter(r['module'] for r in base);missing=[r for r in base if r['functional_status'].startswith('open: missing')];linked=sum(x['status'].startswith('worker') for x in index)
print(f'Figma frames={len(base)}, mapped={len(base)-len(missing)}, missing={len(missing)}; SRS worker rows={len(master)}; canonical source files={len(registry)}, indexed headings/table requirements={len(index)}, individually linked={linked}')
with open(docs/'ACCEPTANCE.md','w') as f:
 f.write('# GRIP acceptance dashboard\n\n**Status: incomplete. 100% SRS and Figma acceptance are not established.**\n\n')
 f.write('Source: [exact upstream SRS snapshot](SRS-SOURCE.txt), not changed during implementation. This dashboard inventories evidence; passing representative tests do not certify every acceptance clause. See each worker ledger for narrower test assertions and gaps.\n\n')
 f.write(f'* Canonical source files: **{len(registry)}**. [Registry](SRS-REGISTRY.csv), [section and requirement index](SRS-SOURCE-INDEX.csv) ({len(index)} entries; {linked} direct evidence links). The index includes research/governance headings as well as formal requirements; row count is not a requirement-percentage denominator.\n* [SRS implementation ledger](MASTER-SRS.csv): {len(master)} worker-scoped evidence rows (duplicates/cross-domain obligations expected), mixed verified/partial/open.\n* [Figma frame ledger](MASTER-FIGMA.csv): {len(base)} named frames and states; {len(base)-len(missing)} linked to candidate implementation, {len(missing)} missing direct mapping. **Zero whole-screen exact visual acceptances certified.** Figma Starter connector quota prevented reference access.\n\n')
 f.write('| Figma module | Frames | No mapping |\n|---|---:|---:|\n')
 for k,v in sorted(counts.items()):f.write(f'| {k} | {v} | {sum(r["module"]==k for r in missing)} |\n')
 f.write('\n## Required to certify 100%\n\n1. Supply source reference exports and original assets for all frames/states lacking them. Capture equivalent real data and viewport snapshots; compare geometry, typography, colors, interactions, loading/empty/errors.\n2. Resolve every open canonical requirement and scenario, including cross-domain ownership contracts. Test live Axum/PostgreSQL/Redis workflows, permissions, concurrency and failures; fixture mode alone is insufficient.\n3. Validate test evidence and update worker ledgers. Regenerate by running scripts/content-coverage.py and scripts/coverage.py with Python 3. Do not mark quota-limited design states matched.\n')
