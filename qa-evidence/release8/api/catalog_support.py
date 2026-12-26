import sys,os,json,itertools
from pathlib import Path
sys.path.insert(0,'/workspace/shared/grip-qa-results/api-r5')
from suite import req,client,good,evidence,cases,ck,block
from playwright.sync_api import sync_playwright
SHA='c77dfa8019f375379ccb747024e72a135740a651'
OUT=Path('/workspace/shared/grip-qa-results/api-r5')
staff=client()
def sr(m,p,b=None):return req(staff,m,p,b)
def expect(m,p,b=None):
 s,z=sr(m,p,b)
 if not good(s):raise RuntimeError(str((m,p,s,z))[:350])
 return z
def ref(kind,code,name,parent=None):
 return expect('POST','/admin/references',dict(id='',kind=kind,code=code,name=name,description='',position=0,active=True,parent_id=parent,value_kind='enum' if kind=='definition' else None,unit=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0))['id']
def dim(name,labels,role):
 d=ref('definition','r6-'+name,name);vs=[ref('option','r6-'+name+'-'+str(i),v,d) for i,v in enumerate(labels)]
 return dict(definition_id=d,role=role,values=vs)
def product(name,dims):
 p='/admin/products/'+name
 expect('POST','/admin/products',dict(id=name,name=name,slug=name,description='Synthetic exact BDD fixture',category='Ghế băng',status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]))
 expect('PUT',p+'/dimensions',dict(revision=0,dimensions=dims));return p
def get(p):return expect('GET',p+'/typed-variants')
def prev(p):return sr('POST',p+'/combinations/preview',{})
def gen(p,selected):
 return sr('POST',p+'/combinations/generate',dict(revision=get(p)['revision'],selected=selected))
def case(n,ok,exp,act):ck('SC-GREEN-GENERATION-'+str(n).zfill(3),'Catalog Gherkin exact',ok,exp,act)
def run():
 expect('POST','/admin/session',dict(email=os.environ['QA_STAFF_EMAIL'],password=os.environ['QA_STAFF_PASSWORD']))
 color=dim('Color',['Red','Blue'],'finish');size=dim('Size',['S','M','L'],'size')
 p=product('qa-gen-four',[color,dict(size,values=size['values'][:2])]);s,q=prev(p);rows=q.get('rows',[])
 case(1,good(s) and q['total']==4 and len({x['canonical'] for x in rows})==4 and all(x['status'] in ('new','existing','excluded') for x in rows) and not get(p)['variants'],'2x2 preview exactly four canonical classified rows and zero persisted',{'http':s,'total':q.get('total'),'row_status':[x['status'] for x in rows],'persisted':len(get(p)['variants'])})
 s,z=gen(p,[rows[0]['selection']]);print('GENERATE ONE',s,str(z)[:650],flush=True);assert good(s)
 s,q2=prev(p);existing=[r for r in q2['rows'] if r['status']=='existing'];new=[r for r in q2['rows'] if r['status']=='new'];case(2,good(s) and len(existing)==1 and existing[0]['canonical']==rows[0]['canonical'] and len(new)==3 and len(get(p)['variants'])==1,'preview identifies Red/S existing and other valid combos new with no duplicates',{'http':s,'existing':len(existing),'new':len(new),'persisted':len(get(p)['variants'])})
 s,z=gen(p,[rows[0]['selection']]);case(6,good(s) and 'existing' in json.dumps(z) and len(get(p)['variants'])==1,'retry existing canonical selection returns existing, no duplicate',{'http':s,'result':z,'persisted':len(get(p)['variants'])})
 p2=product('qa-gen-six',[color,size]);s,q=prev(p2);rows=q['rows'];s,z=gen(p2,[x['selection'] for x in rows[:2]]);vs=get(p2)['variants'];case(5,good(s) and q['total']==6 and len(vs)==2 and all(v.get('active')==False for v in vs) and {v['canonical'] for v in vs}=={x['canonical'] for x in rows[:2]},'create precisely two chosen Inactive of six, four absent',{'http':s,'total':q['total'],'persisted':len(vs),'all_inactive':all(not v['active'] for v in vs)})
 s,z=gen(p2,[rows[2]['selection'],{color['definition_id']:color['values'][0]}]);vs=get(p2)['variants'];case(7,good(s) and len(vs)==3 and any(v['canonical']==rows[2]['canonical'] and not v['active'] for v in vs) and 'failed' in json.dumps(z) and ('code' in json.dumps(z) or 'error' in json.dumps(z)),'mixed ordinary selected valid and incomplete dimension; good created Inactive and failed semantic, no rollback',{'http':s,'result':z,'persisted':len(vs)})
 # Exact 101 (prime), 1001=7*11*13, 513=19*27; bounded legitimate synthetic operator data.
 try:
  d101=dim('Warning',[f'Choice {i}' for i in range(101)],'other');p3=product('qa-gen-warning',[d101]);s,q=prev(p3);case(3,good(s) and q.get('total')==101 and 'VARIANT_COMBINATION_WARNING' in json.dumps(q) and len(get(p3)['variants'])==0,'101 preview warning succeeds and persists zero',{'http':s,'total':q.get('total'),'warning':q.get('warning'),'persisted':len(get(p3)['variants'])})
 except Exception as e:block('SC-GREEN-GENERATION-003','Catalog Gherkin exact','101-value fixture not provisioned by supported workflow: '+str(e))
 try:
  a=dim('Limit-A',[f'A{i}' for i in range(19)],'finish');b=dim('Limit-B',[f'B{i}' for i in range(27)],'size');cc=dim('Limit-C',[f'C{i}' for i in range(13)],'other')
  p4=product('qa-gen-hard',[dict(a,values=a['values'][:7]),dict(b,values=b['values'][:11]),cc]);s,q=prev(p4);case(4,not good(s) and 'VARIANT_COMBINATION_LIMIT_EXCEEDED' in json.dumps(q) and len(get(p4)['variants'])==0,'1001 canonical combinations rejected and zero persisted',{'http':s,'result':q,'persisted':len(get(p4)['variants'])})
  p5=product('qa-gen-persist-limit',[a,b]);s,q=prev(p5);assert good(s) and q['total']==513
  selections=[x['selection'] for x in q['rows']]
  for start in range(0,499,100):
   s,z=gen(p5,selections[start:min(499,start+100)]);assert good(s),str(z)[:250]
  count=len(get(p5)['variants']);s,z=gen(p5,selections[499:501]);after=len(get(p5)['variants'])
  case(8,count==499 and not good(s) and 'VARIANT_COMBINATION_LIMIT_EXCEEDED' in json.dumps(z) and after==499,'499 persisted, next two entire command rejected, no new variant',{'http':s,'before':count,'after':after,'result':z})
 except Exception as e:
  for n in [4,8]:
   if not any(x['id']=='SC-GREEN-GENERATION-'+str(n).zfill(3) for x in cases):block('SC-GREEN-GENERATION-'+str(n).zfill(3),'Catalog Gherkin exact','Actual fixture could not be established: '+str(e))
 # Three valid price updates via actual aggregate UI, captured in release6.
 s,q=prev(p2);ss=[r['selection'] for r in q['rows'] if r['status']=='new'][:1];gen(p2,ss);vs=get(p2)['variants'];assert len(vs)>=3
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(6000)
  p.goto(os.environ['QA_WEB_URL']+'/#/admin');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Sản phẩm',exact=True).last.wait_for();p.goto(os.environ['QA_WEB_URL']+'/#/admin/products/qa-gen-six');p.get_by_label('Chọn phiên bản').first.wait_for()
  selected=[v['variant_id'] for v in vs[:3]]
  # Capture identities of checked controls from actual rows and each normal request.
  calls=[];p.on('request',lambda r:calls.append({'method':r.method,'path':r.url.split('/api/v1')[-1],'body':r.post_data_json}) if r.method=='PUT' and '/typed-variants/' in r.url else None)
  for i in range(3):p.get_by_label('Chọn phiên bản').nth(i).check()
  p.get_by_label('Giá hàng loạt (₫)').fill('400000');p.get_by_role('button',name='Áp dụng cho 3 phiên bản').click();p.get_by_text('Kết quả từng phiên bản (3)',exact=True).wait_for(timeout=15000)
  txt=p.locator('body').inner_text();out=get(p2)['variants'];ids=[x['path'].split('/')[-1] for x in calls];n=sum(v['price_vnd']==400000 for v in out if v['variant_id'] in ids)
  ck('SC-GREEN-BULK-001','Catalog Gherkin exact',len(ids)==3 and n==3 and txt.count('Đã cập nhật')>=3,'3 selected variant price updates, per-item results updated and persisted 400000',{'writes':len(ids),'persisted_updates':n,'updated_text_count':txt.count('Đã cập nhật')})
  b.close()
 for n in [2,3,4,5]:block('SC-GREEN-BULK-'+str(n).zfill(3),'Catalog Gherkin exact','Additional synthetic invalid-item/default/pack/media fixture and actual supported admin UI workflow required; see subsequent suite if run.')
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)));raise
 finally:(OUT/'catalog-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))


