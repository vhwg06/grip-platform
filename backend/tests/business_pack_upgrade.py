"""Actual R8→R9 private synthetic upgrade fixture; no historical row edits."""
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
phase=os.environ['QA_UPGRADE_PHASE']; state=Path(os.environ['QA_UPGRADE_STATE'])
staff,customer=Client(),Client()
call(customer,'POST','/auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
if phase=='r8':
 call(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
 pid,slug,name,variant,sku,packid=seed(staff)
 item={'product_id':pid,'variant_id':variant,'quantity':2}
 biz=call(customer,'POST','/membership/businesses',{'name':'QA legacy quote business'},201)['id']
 rid=call(customer,'POST','/business/requests',{'business_id':biz,'request_type':'order_assistance','summary':'Legacy typed Pack','requirements':'Synthetic actual R8 accepted quote'},201)['id']
 path='/business/requests/'+rid
 proposal=call(staff,'POST','/admin'+path+'/proposal',{'summary':'Actual R8 proposal','items':[item]})['proposals'][0]
 q=call(staff,'POST','/admin'+path+'/quotation',{'proposal_id':proposal['id']})['quotations'][0]
 accepted=call(customer,'POST',path+'/accept',{'quotation_id':q['id']})
 historical=accepted['quotations'][0]['lines'];assert 'pack' not in historical[0] and 'pack_details' not in historical[0] and q['total_vnd']==240000
 state.write_text(json.dumps({'path':path,'biz':biz,'handoff':accepted['handoff']['id'],'historical':historical,'item':item,'packid':packid}))
 print('PASS created genuine R8 accepted quotation missing Pack fields',flush=True)
else:
 f=json.loads(state.read_text());path=f['path'];historical=f['historical'];item=f['item']
 current=call(customer,'GET',path+'/handoff/current');line=current['lines'][0];assert line['pack']=='Bộ 4 QA' and line['pack_details']['reference_id']==f['packid'] and line['pack_details']['quantity']==4
 assert call(customer,'GET',path)['quotations'][0]['lines']==historical
 option=next(x for x in call(customer,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-pickup')
 q=call(customer,'POST','/checkout/quote',{'items':[item],'zone':'HCM','option_id':option['id'],'slot':option['slots'][0],'business_id':f['biz'],'handoff_id':f['handoff']})
 handoff=q['snapshot']['handoff'];assert handoff['revalidation_required'] and handoff['pack_revalidation'][0]['reason']=='legacy_unknown' and handoff['pack_revalidation'][0]['quoted_pack'] is None and handoff['lines']==historical
 body={'items':[item],'quote_id':q['id'],'customer_name':'QA legacy Pack','phone':'0900000000','payment_method':'cod'};headers={'Idempotency-Key':str(uuid.uuid4())}
 call(customer,'POST','/orders',body,409,headers=headers)
 order=call(customer,'POST','/orders',{**body,'handoff_revalidation_accepted':True},201,headers=headers)
 assert order['items'][0]['pack']=='Bộ 4 QA' and order['items'][0]['pack_details']['quantity']==4 and order['total_vnd']==240000
 assert call(customer,'GET',path)['quotations'][0]['lines']==historical
 print('PASS upgraded R9 current Pack exact, legacy unknown explicit acknowledgement, original accepted quote remains missing fields',flush=True)
