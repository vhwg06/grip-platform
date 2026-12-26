import os,json,time,uuid,copy,urllib.request,urllib.error,urllib.parse,http.cookiejar,concurrent.futures
from pathlib import Path
from threading import Barrier
SHA='e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057'
OUT=Path('/workspace/shared/grip-qa-results/api-r2/evidence')
BASE=os.environ['QA_API_URL'].rstrip('/')
assert urllib.parse.urlparse(BASE).hostname in ('127.0.0.1','localhost')
cases=[]; evidence=[]
def client():return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
guest,customer,other,staff,support=[client() for _ in range(5)]
def req(c,m,p,b=None,h=None):
 try:r=c.open(urllib.request.Request(BASE+p,data=json.dumps(b).encode() if b is not None else None,method=m,headers={'Content-Type':'application/json',**(h or {})}),timeout=8)
 except urllib.error.HTTPError as e:r=e
 s=r.status
 try:d=json.loads(r.read())
 except:d=None
 r.close();evidence.append({'method':m,'path':p,'status':s});return s,d
def ck(id,ref,ok,expected,actual):
 d=dict(id=id,srs=ref,result='PASS' if ok else 'FAIL',expected=expected,actual=actual);cases.append(d);print(d,flush=True)
def block(id,ref,why):
 cases.append(dict(id=id,srs=ref,result='BLOCKED',reason=why))
def good(s):return 200<=s<300
def pair(fn,ids=(0,1)):
 gate=Barrier(2)
 def x(i):gate.wait(timeout=4);return fn(i)
 with concurrent.futures.ThreadPoolExecutor(2) as e:return list(e.map(x,ids))
def login():
 for c,role,path in [(customer,'CUSTOMER','/auth/login'),(other,'OTHER','/auth/login'),(staff,'STAFF','/admin/session'),(support,'SUPPORT','/admin/session')]:
  s,_=req(c,'POST',path,dict(email=os.environ['QA_'+role+'_EMAIL'],password=os.environ['QA_'+role+'_PASSWORD']))
  ck('AUTH-'+role,'Account/session',good(s),'own synthetic identity signs in',s)
def acct():
 st,_=req(guest,'GET','/me');ck('GUEST','Account/session',st==401,'guest session requires login',st)
 a,av=req(customer,'GET','/me');b,bv=req(other,'GET','/me');ck('DISTINCT','Account/session',a==b==200 and av!=bv,'separate signed-in sessions',{'http':[a,b],'different':av!=bv})
 for p in ['/me/addresses','/me/profile','/engagement/lists','/membership/businesses','/orders']:
  s,d=req(customer,'GET',p);ck('VIEW-'+p,'Account',s==200 and isinstance(d,(list,dict)),'own-account resource available',s)
 s,d=req(support,'GET','/admin/session');ck('SUPPORT-ROLE','Account/roles',s==200 and d.get('role')=='support','assigned support session',{'http':s,'role':d.get('role')})
 s,_=req(support,'GET','/admin/accounts?q=');ck('SUPPORT-LOOKUP','Account/roles',s==200,'support own landing page loads',s)
def browse():
 p='/catalog/products'
 s,d=req(guest,'GET',p+'?page=1&limit=12&sort=relevant');items=d['items'];total=d['total'];ck('CATALOG','Catalog/browse',s==200 and total>=len(items)>0,'available public products',{'http':s,'total':total,'page':len(items)})
 ids=[]
 for i in range(1,min(total,12)+1):
  s,z=req(guest,'GET',p+'?page='+str(i)+'&limit=1&sort=relevant');ids += [v['id'] for v in z['items']]
 ck('PAGING','Catalog/browse',len(ids)==len(set(ids))==min(total,12),'pagination distinct',{'ids':ids})
 s,z=req(guest,'GET',p+'?page='+str(total+1)+'&limit=1&sort=relevant');ck('PAST-END','Catalog/browse',s==200 and not z['items'] and not z['has_more'],'past catalog page empty',s)
 s,z=req(guest,'GET',p+'/moc');print('PRODUCT VARIANT FIELDS',sorted(z['variants'][0].keys()),flush=True)
 ck('DEFAULT','Catalog/variants',s==200 and bool(z.get('variants')),'PDP has selectable variants',s)
 for v in z['variants']:
  s,res=req(guest,'POST',p+'/moc/resolve',{'dimensions':{'finish':v['finish']}});ck('SKU-'+v['id'],'Catalog/exact SKU',s==200 and v['sku'] in json.dumps(res),'advertised finish resolves matching SKU',{'http':s,'matched':v['sku'] in json.dumps(res)})
 s,res=req(guest,'GET',p+'/moc/recommendations');ck('RECOMMEND','Catalog/recommendations',s==200,'recommendations load',s)
 for n in [1,0,-1,1000000]:
  s,d=req(guest,'POST','/cart/eligibility',dict(product_id='moc',variant_id='natural',requested_qty=n));ck('QTY-'+str(n),'C-I01',(good(s) and d.get('eligible')==True) if n==1 else (s in (400,409,422) or good(s) and not d.get('eligible')),'only available positive quantities eligible',{'http':s,'eligible':d.get('eligible')})
 for p in ['/content','/content-taxonomy']:
  s,d=req(guest,'GET',p);ck('PUBLIC-'+p,'Content/public',s==200 and isinstance(d,(list,dict)),'public delivery path',s)
 return z['variants'][0]['price_vnd']
def options():
 s,z=req(customer,'GET','/checkout/options?zone=HCM')
 dl=next(o for o in z['options'] if o['method']=='delivery');pu=next(o for o in z['options'] if o['method']=='pickup')
 ck('OPTIONS','C-I03/C-I04',s==200 and dl['zone']==pu['zone']=='HCM' and dl['fee_vnd']!=pu['fee_vnd'],'location-specific fees',{'delivery':dl['fee_vnd'],'pickup':pu['fee_vnd']})
 return dl,pu
def body(dl,qty=1,model='moc',coupon=None):
 return dict(items=[dict(product_id=model,variant_id='natural',quantity=qty)],zone='HCM',option_id=dl['id'],slot=dl['slots'][0],assembly_lines=[],assembly_consent=False,alternate_collector=None,coupon_code=coupon,business_id=None,handoff_id=None)
def quote(c,b):
 s,z=req(c,'POST','/checkout/quote',b);return s,z
def ob(q,b):
 return dict(items=b['items'],quote_id=q['quote_id'],customer_name='Synthetic QA',phone='0900000000',delivery_address='123 Synthetic Street',payment_method='cod',note='QA functional')
def place(c,body,key=None):return req(c,'POST','/orders',body,{'Idempotency-Key':key or str(uuid.uuid4())})
def hist(c):return req(c,'GET','/orders')[1]
def quotes(price,dl,pu):
 b=body(dl);pick=body(pu)
 for tag,data,expected in [('DELIVERY',b,price+dl['fee_vnd']),('TWO-UNITS',body(dl,2),2*price+dl['fee_vnd']),('PICKUP',pick,price+pu['fee_vnd']),('ASSEMBLY',dict(b,assembly_lines=b['items'],assembly_consent=True),price+dl['fee_vnd']+dl['assembly_vnd'])]:
  s,z=quote(customer,data);actual=(z or {}).get('snapshot',{}).get('total_vnd')
  ck('QUOTE-'+tag,'C-I04/C-I10',good(s) and actual==expected,'exact merchandise and selected service fee from public API',{'http':s,'expected':expected,'total':actual})
 for tag,bad in [('ZONE',dict(b,zone='HN')),('SLOT',dict(b,slot='2039-01-01')),('PICK-ASSEMBLY',dict(pick,assembly_lines=pick['items'],assembly_consent=True)),('NO-CONSENT',dict(b,assembly_lines=b['items'])),('EMPTY',dict(b,items=[])),('ZERO',body(dl,0)),('NEGATIVE',body(dl,-1)),('OVER',body(dl,1000000)),('ASSEMBLY-QUANTITY',dict(b,assembly_lines=body(dl,2)['items'],assembly_consent=True))]:
  s,d=quote(customer,bad);ck('VALIDATE-'+tag,'C-I01/C-I03/C-I10/C-I11',s in (400,404,409,422),'invalid shopper selection rejected and recoverable',{'http':s,'message':(d or {}).get('error')})
 multi=body(dl,2);multi['items'].append(dict(product_id='moc',variant_id='dark',quantity=1));multi['assembly_lines']=body(dl,1)['items'];multi['assembly_consent']=True
 s,z=quote(customer,multi);snap=(z or {}).get('snapshot',{});ck('PARTIAL-ASSEMBLY','C-I10',good(s) and snap.get('total_vnd')==3*price+dl['fee_vnd']+dl['assembly_vnd'] and sum(a.get('quantity',0) for a in snap.get('assembly_lines',[]))==1,'assembly selected for one of three units; exact service quantity/price',{'http':s,'total':snap.get('total_vnd'),'assembly_line_quantity':sum(a.get('quantity',0) for a in snap.get('assembly_lines',[]))})
 s,hn=req(customer,'GET','/checkout/options?zone=HN')
 hnpu=next((o for o in hn.get('options',[]) if o['method']=='pickup'),None)
 if hnpu:
  pp=body(hnpu);pp['zone']='HN';pp['alternate_collector']='QA Alternate';s,z=quote(customer,pp)
  ck('PICKUP-COLLECTOR','C-I03/C-I06',good(s) and z['snapshot']['total_vnd']==price+hnpu['fee_vnd'],'pickup quote permits chosen named alternate collector',{'http':s,'total':(z or {}).get('snapshot',{}).get('total_vnd')})
 else:block('PICKUP-COLLECTOR','C-I03/C-I06','HN pickup not available in fixture')
 s,z=quote(customer,b);ck('QUOTE-RECOVERY','C-I01',good(s) and z['snapshot']['total_vnd']==price+dl['fee_vnd'],'valid quote after correction',s)
 if not good(s):return
 before=[len(hist(c)) for c in [customer,other]];o=ob(z,b);k=str(uuid.uuid4())
 r=pair(lambda i:place(customer,o,k));h=hist(customer);s,v=place(customer,o,k)
 placed=[d for code,d in r if good(code)]
 ck('DOUBLE-CLICK','Order/AS-01',len(h)==before[0]+1 and good(s) and bool(placed) and v['id']==placed[0]['id'] and len(hist(customer))==len(h),'overlapping identical buyer submissions produce one order and ordinary replay returns receipt',{'http':[x[0] for x in r]+[s],'orders_delta':len(h)-before[0]})
 if h:
  ck('RECEIPT','ORD-DOC-002',h[0]['total_vnd']==z['snapshot']['total_vnd'] and h[0]['checkout_snapshot']['lines']==z['snapshot']['lines'],'placed snapshot matches agreed checkout',{'quote_total':z['snapshot']['total_vnd'],'actual_total':h[0]['total_vnd']})
 ck('OTHER-HISTORY','Order/AS-05',len(hist(other))==before[1],'other customer own history unchanged',{'before':before[1],'after':len(hist(other))})
 s,d=req(guest,'GET','/checkout/payment-methods');ck('COD','C-I12',s==200 and 'cod' in json.dumps(d),'COD offered without real charging',s)
def races(dl):
 buyers=[customer,other]
 def elig(n):return req(guest,'POST','/cart/eligibility',dict(product_id='moc',variant_id='natural',requested_qty=n))[1]
 lo,hi=1,20
 if elig(lo).get('eligible') and elig(hi).get('reason')=='insufficient_quantity':
  while hi-lo>1:
   n=(hi+lo)//2
   if elig(n).get('eligible'):lo=n
   else:hi=n
  if lo>1:
   b=body(dl,lo-1);s,z=quote(customer,b)
   if good(s):s,_=place(customer,ob(z,b));ck('LAST-STOCK-PREP','C-I01',good(s),'normal synthetic purchase reduces remaining units',{'http':s,'qty':lo-1})
  if elig(1).get('eligible') and not elig(2).get('eligible'):
   b=body(dl);q=[quote(c,b) for c in buyers];n=[len(hist(c)) for c in buyers]
   if all(good(s) for s,_ in q):
    r=pair(lambda i:place(buyers[i],ob(q[i][1],b)));new=sum(len(hist(c))-v for c,v in zip(buyers,n));ck('LAST-STOCK','C-I01/C-I02',new==1 and sum(good(s) for s,_ in r)==1 and not elig(1).get('eligible'),'exactly one final merchandise unit allocated',{'http':[s for s,_ in r],'orders_delta':new})
   else:block('LAST-STOCK','C-I01','Both normal quotes not available')
  else:block('LAST-STOCK','C-I01','Could not establish one remaining item without direct fixtures')
 else:block('LAST-STOCK','C-I01','No bounded natural last-unit stock fixture')
 promo=dict(name='QA single use',kind='coupon',code='QALIMIT1',effect='percent',value=10,apply_to='all',target_ids=[],minimum_vnd=0,usage_limit=1,valid_from=None,valid_until=None)
 s,z=req(staff,'POST','/admin/promotions',promo)
 if good(s) and z and z.get('id'):
  s,_=req(staff,'POST','/admin/promotions/'+z['id']+'/activate');ck('COUPON-PREP','Promotion §9',good(s),'staff activates one-use coupon',s)
  b=body(dl,model='noma',coupon='QALIMIT1');q=[quote(c,b) for c in buyers]
  if all(good(s) for s,_ in q):
   n=[len(hist(c)) for c in buyers];totals=[z['snapshot']['total_vnd'] for _,z in q];r=pair(lambda i:place(buyers[i],ob(q[i][1],b)));new=sum(len(hist(c))-v for c,v in zip(buyers,n))
   ck('COUPON-LAST','Promotion §9',new==1 and sum(good(s) for s,_ in r)==1 and all(z['total_vnd']==totals[0] for s,z in r if good(s)),'one successful purchase consumes one-use coupon at agreed price',{'http':[s for s,_ in r],'orders_delta':new})
   s,z=quote(other,b);ck('COUPON-EXHAUSTED','Promotion §9',s==409,'exhausted code does not quote a discounted purchase',s)
  else:block('COUPON-LAST','Promotion §9','Unable to construct valid quotes from active coupon')
 else:block('COUPON-LAST','Promotion §9','Coupon provisioning unavailable through prior supported admin contract')
 b=body(dl,model='cella');s,z=quote(other,b)
 if good(s):
  k=str(uuid.uuid4());o=ob(z,b);n=len(hist(other));bad,_=place(other,dict(o,customer_name=''),k);mid=len(hist(other));s,_=place(other,o,k);end=len(hist(other));ck('RETRY','Order/transaction recovery',bad in (400,409,422) and mid==n and good(s) and end==n+1,'correct normal recipient form with same key; single order',{'http':[bad,s],'delta':[mid-n,end-n]})
def editorial():
 doc=dict(slug='qa-release5-editorial',title='Editorial A',summary='Public summary',kind='article',tags=[],blocks=[dict(kind='paragraph',value='Initial paragraph')],seo_title='',seo_description='')
 row=lambda:next((x for x in req(staff,'GET','/admin/content')[1] if x['slug']==doc['slug']),None)
 pub=lambda:next((x for x in req(guest,'GET','/content')[1] if x['slug']==doc['slug']),None)
 s,z=req(staff,'POST','/admin/content',doc);cur=row()
 if not cur:block('EDITORIAL','CNT-PUB-001','Unable to create draft through supported editor workflow');return
 ck('DRAFT','CNT-SEO-003',good(s) and pub() is None,'new draft absent from public list',s)
 p='/admin/content/'+cur['id'];rev=cur['revision'];r=pair(lambda i:req(staff,'PUT',p,dict(doc,title='Editorial '+str(i),revision=rev)));cur=row()
 ck('REVISION','CNT-ADM-EDT-002',sum(good(s) for s,_ in r)==1 and any(s==409 for s,_ in r) and cur['revision']>rev,'concurrent normal same-revision saves not silently lost',{'http':[s for s,_ in r],'revision':cur['revision']})
 s,_=req(staff,'POST',p+'/publish',dict(revision=cur['revision']));live=pub();ck('PUBLISH','CNT-PUB-002',good(s) and live and live['title']==cur['title'],'published revision visible',s)
 if live:
  s,_=req(staff,'PUT',p,dict(doc,title='Unpublished next title',revision=row()['revision']));ck('LIVE-DRAFT','CNT-ADM-EDT-003',good(s) and pub()['title']==live['title'],'editing published draft preserves live revision',s)
def logout():
 for c,session,profile,tag in [(customer,'/auth/session','/me/profile','CUSTOMER'),(staff,'/admin/session','/admin/session','STAFF'),(support,'/admin/session','/admin/session','SUPPORT')]:
  a,_=req(c,'GET',profile);b,_=req(c,'DELETE',session);d,_=req(c,'GET',profile);ck('SIGNOUT-'+tag,'Account/logout',a==200 and good(b) and d==401,'current session ends',{'http':[a,b,d]})
def run():
 login();acct();price=browse();dl,pu=options();quotes(price,dl,pu);races(dl);editorial();logout()
 block('CAPACITY','C-I05','Last external collection service slot capacity not furnished')
 block('OUTAGE','Order/recovery','No fixture for operational outage')
 block('REAL-TENDER','C-I12','External real tender and invoice providers outside QA')
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS-STOP',result='HARNESS_ERROR',detail=repr(e)));raise
 finally:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'api-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))
