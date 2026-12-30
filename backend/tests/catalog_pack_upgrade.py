"""Actual R9 stale Pack data upgraded to R10 additive migration (no historical mutation)."""
import os,sys,uuid,json,urllib.request,urllib.error,http.cookiejar
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'frontend/tests'))
from qa5_pack_fixture import seed
base=os.environ['GRIP_TEST_API'].removesuffix('/api/v1')
assert base.startswith('http://127.0.0.1:') and os.environ['DATABASE_URL'].endswith('/grip_test')
def call(c,method,path,data=None,want=200,headers=None):
 r=c.fetch('/api/v1'+path,method=method,**({'data':data} if data is not None else {}),headers=headers)
 assert r.status==want,(method,path,r.status,want,r.text()[:400])
 return r.json() if r.status!=204 else None
class Response:
 def __init__(self,r):self.status=r.status;self.ok=200<=r.status<300;self.raw=r.read()
 def json(self):return json.loads(self.raw)
 def text(self):return self.raw.decode(errors='replace')
class Client:
 def __init__(self):self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def fetch(self,path,method='GET',data=None,headers=None):
  h={'Accept':'application/json',**(headers or {})}
  if data is not None:h['Content-Type']='application/json'
  req=urllib.request.Request(base+path,method=method,headers=h,data=json.dumps(data).encode() if data is not None else None)
  try:r=self.opener.open(req,timeout=10)
  except urllib.error.HTTPError as e:r=e
  return Response(r)
phase=os.environ['QA_UPGRADE_PHASE'];state=Path(os.environ['QA_UPGRADE_STATE'])
staff,customer,guest=Client(),Client(),Client()
call(customer,'POST','/auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
if phase=='r9':
 call(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
 pid,slug,name,vid,sku,packid=seed(staff);item={'product_id':pid,'variant_id':vid,'quantity':2}
 biz=call(customer,'POST','/membership/businesses',{'name':'QA upgrade Pack'},201)['id']
 rid=call(customer,'POST','/business/requests',{'business_id':biz,'request_type':'order_assistance','summary':'R9 actual Pack quote','requirements':'Synthetic Pack qty2'},201)['id'];path='/business/requests/'+rid
 pr=call(staff,'POST','/admin'+path+'/proposal',{'summary':'R9 Pack','items':[item]})['proposals'][0]
 issued=call(staff,'POST','/admin'+path+'/quotation',{'proposal_id':pr['id']})['quotations'][0]
 accepted=call(customer,'POST',path+'/accept',{'quotation_id':issued['id']});historic=accepted['quotations'][0]['lines']
 ref=next(r for r in call(staff,'GET','/admin/references') if r['id']==packid)
 v={k:ref[k] for k in ('kind','code','description','position','active','selling_unit','base_unit','revision')};v.update(name='Bộ mới QA',quantity=6)
 call(staff,'PUT','/admin/references/'+packid,v)
 old=call(guest,'GET','/catalog/products/'+slug)['variants'][0];assert old['pack']=='Bộ 4 QA'
 option=next(x for x in call(guest,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-pickup')
 call(guest,'POST','/checkout/quote',{'items':[item],'zone':'HCM','option_id':option['id'],'slot':option['slots'][0]},409)
 state.write_text(json.dumps({'path':path,'slug':slug,'item':item,'packid':packid,'historical':historic,'biz':biz,'handoff':accepted['handoff']['id']}))
 print('PASS genuine R9 inconsistent current Pack fixture/old accepted quote',flush=True)
else:
 f=json.loads(state.read_text());path=f['path'];item=f['item'];historical=f['historical']
 v=call(guest,'GET','/catalog/products/'+f['slug'])['variants'][0];assert v['pack']=='Bộ mới QA' and v['pack_details']['reference_id']==f['packid'] and v['pack_details']['quantity']==6
 current=call(customer,'GET',path+'/handoff/current');assert current['lines'][0]['pack']=='Bộ mới QA' and current['lines'][0]['pack_details']['quantity']==6
 assert call(customer,'GET',path)['quotations'][0]['lines']==historical
 option=next(x for x in call(customer,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-pickup')
 q=call(customer,'POST','/checkout/quote',{'items':[item],'zone':'HCM','option_id':option['id'],'slot':option['slots'][0],'business_id':f['biz'],'handoff_id':f['handoff']})
 assert q['snapshot']['handoff']['pack_revalidation'][0]['reason']=='changed' and q['snapshot']['handoff']['lines']==historical
 body={'items':[item],'quote_id':q['id'],'customer_name':'QA upgrade Pack','phone':'0900000000','payment_method':'cod'};headers={'Idempotency-Key':str(uuid.uuid4())}
 call(customer,'POST','/orders',body,409,headers=headers)
 order=call(customer,'POST','/orders',{**body,'handoff_revalidation_accepted':True},201,headers=headers)
 assert order['items'][0]['pack']=='Bộ mới QA' and order['items'][0]['pack_details']['quantity']==6 and order['items'][0]['quantity']==2 and order['total_vnd']==240000
 assert call(customer,'GET',path)['quotations'][0]['lines']==historical
 print('PASS R10 migration restores current canonical Pack and B2B order, prior accepted historical unchanged',flush=True)
