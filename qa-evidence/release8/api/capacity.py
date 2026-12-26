import os,json
from pathlib import Path
from suite import *
SHA='c77dfa8019f375379ccb747024e72a135740a651';OUT=Path('/workspace/shared/grip-qa-results/api-r5')
def run():
 login()
 raw=os.environ.get('QA_FIXTURE_JSON','')
 # Only parse supplied synthetic QA fixture declaration. No private runtime config or direct infrastructure read.
 fixture=json.loads(raw);assert fixture.get('profile')=='capacity' and fixture.get('release')==SHA and fixture.get('capacity')==1
 def pick_keys(o):
  if isinstance(o,dict):return {k:pick_keys(v) for k,v in o.items() if not any(w in k.lower() for w in ('pass','secret','email','token','credential','cookie'))}
  if isinstance(o,list):return [pick_keys(v) for v in o]
  return o
 f=pick_keys(fixture)
 print('PUBLIC FIXTURE DECLARATION',json.dumps(f,ensure_ascii=False)[:1000],flush=True)
 s,opts=req(customer,'GET','/checkout/options?zone=HCM');assert s==200
 pickups=[o for o in opts['options'] if o['method']=='pickup'];assert pickups
 pu=next((o for o in pickups if o['id']=='hcm-pickup'),pickups[0]);assert pu['slots']
 # Exact capacity profile provides only one offered HCM pickup date, or explicitly names intended date.
 candidates=pu['slots'];print('PUBLIC PICKUP DATES',candidates,flush=True)
 explicit=fixture['slot'];assert fixture['service_id']==pu['id']
 if len(candidates)==1:slot=candidates[0]
 elif explicit and explicit in candidates:slot=explicit
 else:block('G10','C-I05','Fixture has several public offered dates and no exact last-slot identifier yet; avoid guessing.');return
 buyers=[customer,other];models=['moc','noma'];bodies=[dict(body(pu,1,m),slot=slot) for m in models]
 qs=[quote(c,b) for c,b in zip(buyers,bodies)];ck('G10-two-quotes','C-I05',all(good(s) for s,_ in qs),'two independent legitimate shopper quotes same available pickup slot before placement',{'http':[s for s,_ in qs],'slot':slot,'service_id':pu['id']})
 if not all(good(s) for s,_ in qs):return
 before=[len(hist(c)) for c in buyers]
 results=pair(lambda i:place(buyers[i],dict(ob(qs[i][1],bodies[i]),delivery_address='')))
 postcounts=[len(hist(c)) for c in buyers];wins=[i for i,(s,z) in enumerate(results) if good(s)];loss=[i for i,(s,z) in enumerate(results) if not good(s)]
 ck('G10-last-slot','C-I05',len(wins)==len(loss)==1 and results[loss[0]][0]==409 and sum(j-k for j,k in zip(postcounts,before))==1,'single configured last collection capacity; exactly one order and other recoverable stock-independent denial',{'http':[s for s,_ in results],'order_delta':[j-k for j,k in zip(postcounts,before)],'loser_reason':(results[loss[0]][1] or {}).get('error') if loss else None})
 if len(loss)!=1:return
 who=buyers[loss[0]];loser_model=models[loss[0]]
 s,newopts=req(who,'GET','/checkout/options?zone=HCM');remaining=[o for o in newopts['options'] if o['id']==pu['id']];still=any(slot in o['slots'] for o in remaining)
 st,again=quote(who,bodies[loss[0]])
 es,eligible=req(who,'POST','/cart/eligibility',dict(product_id=loser_model,variant_id='natural',requested_qty=1))
 ck('G10-recovery','C-I05',s==200 and (not still or st==409) and es==200 and eligible.get('eligible')==True,'full slot unavailable on fresh quote/options, losing merchandise still eligible',{'slot_still_offered':still,'requote_http':st,'merchandise_eligible':eligible.get('eligible'),'quote_reason':(again or {}).get('error')})
 alternatives=[(o,s0) for o in newopts['options'] for s0 in o['slots'] if o['id']!=pu['id'] or s0!=slot]
 if alternatives:
  opt,alt=alternatives[0];s,z=quote(who,dict(bodies[loss[0]],option_id=opt['id'],slot=alt))
  ck('G10-alternate','C-I05',good(s),'loser can preserve basket and choose currently advertised alternative for fresh quote',{'http':s,'alternative_service':opt['id'],'alternative_slot':alt})
 else:block('G10-alternate','C-I05','Fixture intentionally has no other advertised fulfillment service/date.')
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:700]));raise
 finally:(OUT/'capacity-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))

