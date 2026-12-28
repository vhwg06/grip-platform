import os,json,re,time,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r16-visual');base=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];records=[]
def save(k,value):
 records.append(dict(case=k,**value));(o/'observations.json').write_text(json.dumps(records,ensure_ascii=False,indent=2));print(records[-1],flush=True)
def shot(p,n):
 f=o/(n+'.png');p.screenshot(path=str(f),animations='disabled');return {'path':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
def state(p):
 return p.evaluate("""()=>({viewport:[innerWidth,innerHeight],body:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],y:scrollY,headings:[...document.querySelectorAll('h1,h2,h3')].filter(e=>e.getClientRects().length).map(e=>[e.tagName,e.innerText,e.getBoundingClientRect().toJSON()]),controls:[...document.querySelectorAll('button,a,input,select,summary')].filter(e=>e.getClientRects().length&&e.getBoundingClientRect().width>0).map(e=>({text:e.innerText,aria:e.getAttribute('aria-label'),label:e.labels?.[0]?.innerText,type:e.type,disabled:e.disabled,checked:e.checked,value:e.type==='number'?e.value:null,box:{x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y,w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height}})),img:[...document.querySelectorAll('img')].filter(e=>e.getClientRects().length&&e.width>0).map(e=>({alt:e.alt,src:e.getAttribute('src')?.startsWith('data:')?'[inline icon omitted]':e.getAttribute('src'),width:e.width,height:e.height,loaded:e.complete&&e.naturalWidth>0,box:{x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y}})),live:[...document.querySelectorAll('[role=status],[role=alert],[aria-live]')].filter(e=>e.getClientRects().length).map(e=>[e.getAttribute('role'),e.getAttribute('aria-live'),e.innerText]),text:document.body.innerText})""")
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(1440,1800),(390,2600)]:
  for mode in ['success','error']:
   c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1);p=c.new_page();p.set_default_timeout(8000)
   p.goto(base+'/#/products/moc');p.get_by_role('radio',name='Gỗ tối').wait_for();p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click();p.wait_for_timeout(650)
   p.evaluate('scrollTo(0,0)');p.wait_for_timeout(150)
   assert p.get_by_role('spinbutton').input_value()=='2'
   save(f'{w}-{mode}-before',{'screenshot':shot(p,f'{w}-{mode}-before'),'state':state(p)})
   add=p.get_by_role('button',name='Thêm vào giỏ',exact=True)
   if mode=='error': c.set_offline(True)
   p.evaluate("""()=>{window.qaObserved=[];let last='';new MutationObserver(()=>{let a=[...document.querySelectorAll('button,[role=status],[role=alert],[aria-live]')].filter(e=>e.getClientRects().length).map(e=>e.innerText.trim()).filter(s=>/thêm|thử lại|lỗi|thất bại/i.test(s));let j=JSON.stringify(a);if(j!==last){window.qaObserved.push({t:performance.now(),texts:a});last=j}}).observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true})}""")
   add.click()
   # Natural local pending window. No delay, no traffic interception or fake response.
   if mode=='success':
    try:
     pending=p.get_by_role('button',name=re.compile('Đang thêm'))
     pending.wait_for(timeout=800)
     pn=shot(p,f'{w}-pending-natural');ps=state(p)
     save(f'{w}-pending-natural',{'screenshot':pn,'state':ps,'pending_visible_at_observation':any('Đang thêm' in x.get('text','') for x in ps['controls'])})
    except Exception as ex:save(f'{w}-pending-natural',{'status':'UNVERIFIED_NATURAL_WINDOW','reason':str(ex)[:300],'events':p.evaluate('window.qaObserved')})
   p.wait_for_timeout(650)
   p.evaluate('scrollTo(0,0)');p.wait_for_timeout(120)
   s=state(p);img=shot(p,f'{w}-{mode}-after');save(f'{w}-{mode}-after',{'screenshot':img,'state':s,'events':p.evaluate('window.qaObserved')})
   if mode=='error':
    c.set_offline(False)
    p.wait_for_timeout(400)
    retry=p.get_by_role('button',name='Thử lại',exact=True)
    if retry.count()==1 and retry.is_enabled():
     retry.click();p.wait_for_timeout(700);save(f'{w}-error-recovery',{'screenshot':shot(p,f'{w}-error-recovery'),'state':state(p)})
     p.get_by_role('link',name=re.compile('Giỏ hàng')).first.click();p.wait_for_timeout(800);save(f'{w}-error-recovery-cart',{'screenshot':shot(p,f'{w}-error-recovery-cart'),'state':state(p)})
    else:save(f'{w}-error-recovery',{'status':'UNVERIFIED_CONTROL','state':state(p)})
   c.close()
 b.close()
