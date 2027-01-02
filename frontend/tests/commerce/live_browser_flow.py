"""Local real-API browser test. Run under the ephemeral PG/Redis harness only."""
import os, re, hashlib, json, uuid
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_URL'].rstrip('/')
assert base.startswith(('http://127.0.0.1:','http://localhost:'))

# Native Return-ineligible reference, relative component evidence only.
# The historical item contains a synthetic order reference: never capture it.
# Set RETURN_NATIVE_CAPTURE_DIR to an existing disposable directory to retain
# the source and actual warning/action PNGs for manual visual comparison.
# Default CI emits only non-sensitive metadata, never base64 image chunks.
NATIVE={
    720:('987:8613',1060,'Screen-Return-item-Ineligible-Desktop-720__987-8613.svg','8baa0c4e2d6cb02daf85f9704a40d7d80a4c1a36',64,592,476,232,124),
    390:('987:8657',1160,'Screen-Return-item-Ineligible-Mobile-390__987-8657.svg','cc4795d6eaab08c7f0eb8a1f5369d5757aa3d0c9',24,342,516,252,342),
}
def native_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    dimensions=[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]
    capture_dir=os.environ.get('RETURN_NATIVE_CAPTURE_DIR')
    if capture_dir:
        target=Path(capture_dir)
        assert target.is_dir(), 'RETURN_NATIVE_CAPTURE_DIR must be an existing directory'
        (target/(node.replace(':','-')+'-'+kind+'.png')).write_bytes(data)
    metadata={'node':node,'kind':kind,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':dimensions}
    print('RETURN_NATIVE_PNG '+json.dumps(metadata,separators=(',',':')),flush=True)
    return metadata

def native_return_component(browser,page,item,warning,back,reason):
    viewport=page.viewport_size
    width=viewport['width'];node,height,filename,sha,x,card_w,warning_y,crop_h,cta_w=NATIVE[width]
    assert viewport=={'width':width,'height':height} and page.evaluate('devicePixelRatio')==1
    source=Path(__file__).resolve().parents[3]/'figma/07-module-aftersales'/filename
    data=source.read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
    svg=ET.fromstring(data)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,height)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    assert any(r.get('fill')=='#F1ECE4' and r.get('x')==str(x) and r.get('width')==str(card_w) for r in rects)
    assert any(r.get('fill')=='#FBF4E9' and float(r.get('x',0))==x+.5 and float(r.get('y',0))==warning_y+.5 for r in rects)
    assert any(r.get('fill')=='#805F24' and float(r.get('x',0))==x+.5 and float(r.get('width',0))==cta_w-1 and r.get('height')=='47' for r in rects)
    panel=page.locator('.return-ineligible');stack=panel.locator('.next-stack')
    expect(panel).to_be_visible()
    expect(item).to_have_count(1)
    expect(warning).to_have_count(1)
    expect(back).to_have_count(1)
    expect(warning.locator('p')).to_have_css('background-color','rgb(241, 236, 228)')
    expect(back).to_have_css('background-color','rgb(128, 95, 36)')
    expect(back).to_have_css('color','rgb(255, 255, 255)')
    expect(back).to_have_css('border-radius','8px')
    expect(back).to_have_css('justify-content','flex-start')
    # Only known synthetic state copy may enter this raster, never the
    # order metadata or any field values from the historical item.
    assert [line.strip() for line in stack.inner_text().splitlines() if line.strip()]==['Chưa đủ điều kiện trả hàng',reason,'Về đơn hàng']
    assert stack.locator('input,textarea,select,button,[role=button]').count()==0
    metrics={k:loc.bounding_box() for k,loc in [('item',item),('warning',warning),('reason',warning.locator('p')),('action',back),('stack',stack)]}
    assert all(metrics.values())
    i,w,r,a,z=(metrics[k] for k in ('item','warning','reason','action','stack'))
    assert abs(i['x']-x)<1 and abs(w['x']-x)<1 and abs(a['x']-x)<1
    assert abs(i['width']-card_w)<1 and abs(w['width']-card_w)<1
    assert abs(a['width']-cta_w)<1 and a['height']==48
    assert i['y']+i['height']<w['y'] and w['y']+w['height']<a['y']
    assert r['x']>w['x'] and r['y']>w['y'] and r['x']+r['width']<w['x']+w['width'] and r['y']+r['height']<=w['y']+w['height']
    assert z['x']>=0 and z['x']+z['width']<=width and z['y']>=0 and z['y']+z['height']<=height
    assert page.evaluate('window.scrollY')==0
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    # Native SVG opened directly in a separate offline context. Crop only
    # warning and action; preceding item metadata is intentionally excluded.
    source_context=browser.new_context(viewport=viewport,device_scale_factor=1,offline=True)
    try:
        source_page=source_context.new_page();source_page.goto(source.as_uri())
        assert source_page.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':height}
        source_png=source_page.screenshot(clip={'x':x,'y':warning_y,'width':card_w,'height':crop_h},animations='disabled')
    finally:
        source_context.close()
    actual_png=stack.screenshot(animations='disabled')
    screenshots=[native_png(node,'source-warning-action',source_png),native_png(node,'actual-warning-action',actual_png)]
    evidence={'node':node,'source_blob':sha,'viewport':viewport,'dpr':1,'state':'delivered-exhausted',
              'route':'/#/aftersales/new/:synthetic-order-id/return','fixture':'synthetic delivered moc/natural: purchased 2, returned 2',
              'commit':os.environ.get('GITHUB_SHA'),'metrics':metrics,'screenshots':screenshots,
              'scope':'warning/action relative component; item geometry only; raster review required'}
    capture_dir=os.environ.get('RETURN_NATIVE_CAPTURE_DIR')
    if capture_dir:
        (Path(capture_dir)/(node.replace(':','-')+'-return-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('RETURN_NATIVE_OBJECTIVE '+json.dumps(evidence,separators=(',',':')),flush=True)

# Native selected-date row only; the reference contains an illustrative
# time interval while the actual authority offers DATE-only slots.
RESCHEDULE_NATIVE={
    720:('968:5287',860,'Screen-Reschedule-fulfillment-Selection-Desktop-720__968-5287.svg','023ad85809b045865a21635053c54054f1c705db',64,376,592),
    390:('968:5288',920,'Screen-Reschedule-fulfillment-Selection-Mobile-390__968-5288.svg','2085d995e07d217de2a43ad755d585b81cbd478c',24,362,342),
}
def reschedule_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    filename=node.replace(':','-')+'-'+kind+'.png'
    capture=os.environ.get('RETURN_NATIVE_CAPTURE_DIR')
    if capture:
        target=Path(capture);assert target.is_dir()
        (target/filename).write_bytes(data)
    return {'kind':kind,'filename':filename,'sha256':hashlib.sha256(data).hexdigest(),
            'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]}

def capture_selected_date(browser,page,oid,slot):
    old=page.viewport_size;width=720 if old['width']==1440 else 390
    node,height,filename,sha,x,y,w=RESCHEDULE_NATIVE[width]
    assert old['height']==900 and old['width'] in (1440,390)
    native={'width':width,'height':height}
    source=Path(__file__).resolve().parents[3]/'figma/06-module-order'/filename
    data=source.read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
    svg=ET.fromstring(data)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,height)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    same=lambda r:float(r.get('x',0))==x+.5 and float(r.get('y',0))==y+.5 and r.get('width')==str(w-1) and r.get('height')=='47' and r.get('rx')=='7.5'
    assert any(same(r) and r.get('fill')=='#F1ECE4' for r in rects)
    assert any(same(r) and r.get('stroke')=='#805F24' for r in rects)
    assert re.fullmatch(r'\d{4}-\d{2}-\d{2}',slot)
    date_label='/'.join(reversed(slot.split('-')))
    assert urlsplit(page.url).fragment=='/orders/'+oid
    try:
        page.set_viewport_size(native)
        assert page.evaluate('devicePixelRatio')==1
        schedule=page.get_by_role('region',name='Đổi lịch giao nhận',exact=True)
        row=schedule.locator('.dates label.chosen');expect(row).to_have_count(1)
        radio=row.get_by_role('radio');expect(radio).to_be_checked();expect(radio).to_have_value(slot)
        expect(row.locator('strong')).to_have_text(date_label)
        expect(row.locator('span')).to_have_text('Đã chọn')
        assert ' '.join(row.inner_text().split())==date_label+' Đã chọn'
        assert row.locator('input').count()==1 and row.locator('strong').count()==1 and row.locator('span').count()==1
        assert row.locator('a,button,textarea,select,img,svg,iframe,canvas,[role=alert]').count()==0
        expect(row).to_have_css('background-color','rgb(241, 236, 228)')
        expect(row).to_have_css('border-top-color','rgb(128, 95, 36)')
        expect(row).to_have_css('border-radius','8px')
        expect(radio).to_have_css('opacity','0')
        # Actual keyboard focus invokes the product's native date reveal logic.
        radio.focus();page.keyboard.press('Space');expect(radio).to_be_checked()
        row.scroll_into_view_if_needed()
        box=row.bounding_box();assert box
        assert abs(box['x']-x)<=1 and abs(box['width']-w)<=1 and box['height']>=48
        assert box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width and box['y']+box['height']<=height
        # Actual native row is visible and not under the sticky action.
        assert row.evaluate("""(e)=>{
            const r=e.getBoundingClientRect(),within=(x,y)=>{const h=document.elementFromPoint(x,y);return !!h&&(h===e||e.contains(h))};
            return [[r.x+5,r.y+5],[r.x+r.width/2,r.y+r.height/2],[r.right-5,r.bottom-5]].every(([x,y])=>within(x,y));
        }""")
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        scroll=page.evaluate('window.scrollY')
        source_context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
        try:
            sp=source_context.new_page();sp.goto(source.as_uri())
            assert sp.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':height}
            source_png=sp.screenshot(clip={'x':x,'y':y,'width':w,'height':48},animations='disabled')
        finally:source_context.close()
        expect(radio).to_be_checked();expect(radio).to_have_value(slot)
        assert ' '.join(row.inner_text().split())==date_label+' Đã chọn' and row.bounding_box()==box
        actual_png=row.screenshot(animations='disabled')
        assert page.evaluate('window.scrollY')==scroll
        screenshots=[reschedule_png(node,'source-selected-date',source_png),reschedule_png(node,'actual-selected-date',actual_png)]
        evidence={'node':node,'source_blob':sha,'viewport':native,'dpr':1,
                  'route':'/#/orders/:synthetic-order-id','fixture':'real local synthetic pending COD delivery, selected offered date',
                  'state':'selected available delivery date','commit':os.environ.get('GITHUB_SHA'),
                  'source_crop':{'x':x,'y':y,'width':w,'height':48},'actual_crop':box,'actual_scroll_y':scroll,
                  'screenshots':screenshots,'metrics':{'checked':True,'input_opacity':'0','focus_within':row.evaluate("(e)=>e.matches(':focus-within')")},
                  'copy':{'source_sample':'29/08/2026 · 09:00–13:00 · Đã chọn','actual_sample':date_label+' · Đã chọn'},
                  'scope':'chosen offered date row only; actual DATE-only API has no time interval; dynamic date/focus/position differences; no frame parity'}
        capture=os.environ.get('RETURN_NATIVE_CAPTURE_DIR')
        if capture:
            (Path(capture)/(node.replace(':','-')+'-reschedule-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('RESCHEDULE_SELECTED_DATE_NATIVE '+json.dumps(evidence,separators=(',',':')),flush=True)
    finally:page.set_viewport_size(old)

DELIVERED_NATIVE={
    1440:('968:5281',1160,'Screen-Order-Detail-Completed-Desktop-1440__968-5281.svg','d536371668497596651b887fd3bac716258af9c9',64,214,1312,170),
    390:('968:5282',1260,'Screen-Order-Detail-Completed-Mobile-390__968-5282.svg','5f89b5e16a1c41a64f51f841fe7fc7a4bdefbf72',24,202,342,220),
}
def capture_delivered_hero(browser,page,oid):
    old=page.viewport_size;width=old['width']
    node,height,filename,sha,x,y,w,h=DELIVERED_NATIVE[width]
    assert old=={'width':width,'height':900}
    native={'width':width,'height':height}
    source=Path(__file__).resolve().parents[3]/'figma/06-module-order/public-order-detail-understand-and-act'/filename
    raw=source.read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==sha
    svg=ET.fromstring(raw)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,height)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    assert any(r.get('x')==str(x) and r.get('y')==str(y) and r.get('width')==str(w) and r.get('height')==str(h) and r.get('rx')=='14' and r.get('fill')=='#E6EFE7' for r in rects)
    assert urlsplit(page.url).fragment=='/orders/'+oid
    try:
        page.set_viewport_size(native)
        assert page.evaluate('devicePixelRatio')==1
        hero=page.locator('.panel.order-status-hero.completed-hero')
        expect(hero).to_have_count(1);expect(hero).to_be_visible()
        title=hero.locator('h2')
        status=hero.locator('.parent-status.completed-status')
        expect(title).to_be_visible();expect(title).to_have_text('Trạng thái đơn hàng');expect(status).to_have_text('Đã giao')
        expect(hero.locator('[role=status]')).to_have_count(0)
        assert ' '.join(hero.inner_text().split()).casefold()=='Trạng thái đơn hàng Đã giao'.casefold()
        assert hero.locator('h2').count()==1 and hero.locator('span').count()==1 and hero.locator('p,a,button,input,textarea,select,img,svg,iframe,canvas,[role=alert]').count()==0
        receipt=page.get_by_role('button',name='Tải xác nhận đơn hàng (.json)',exact=True)
        expect(receipt).to_be_enabled()
        assert hero.get_by_role('button',name='Tải xác nhận đơn hàng (.json)',exact=True).count()==0
        expect(hero).to_have_css('background-color','rgb(230, 239, 231)')
        expect(hero).to_have_css('border-radius','14px')
        hero.scroll_into_view_if_needed()
        box=hero.bounding_box();assert box
        assert box['x']>=0 and box['y']>=0 and box['width']>0 and box['height']>0 and box['x']+box['width']<=width and box['y']+box['height']<=height
        assert hero.evaluate("""(e)=>{
            const r=e.getBoundingClientRect();
            return [[r.x+6,r.y+6],[r.x+r.width/2,r.y+r.height/2],[r.right-6,r.bottom-6]].every(([x,y])=>{
                const hit=document.elementFromPoint(x,y);return !!hit&&(hit===e||e.contains(hit))
            });
        }""")
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        scroll=page.evaluate('window.scrollY')
        source_context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
        try:
            sp=source_context.new_page();sp.goto(source.as_uri())
            assert sp.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':height}
            source_png=sp.screenshot(clip={'x':x,'y':y,'width':w,'height':h},animations='disabled')
        finally:source_context.close()
        assert ' '.join(hero.inner_text().split()).casefold()=='Trạng thái đơn hàng Đã giao'.casefold()
        assert hero.bounding_box()==box and page.evaluate('window.scrollY')==scroll
        actual_png=hero.screenshot(animations='disabled')
        assert page.evaluate('window.scrollY')==scroll
        # Same existing bounded PNG writer and fixture directory as the
        # reschedule pair; no neighboring order content is exported.
        screenshots=[reschedule_png(node,'source-delivered-hero',source_png),reschedule_png(node,'actual-delivered-hero',actual_png)]
        evidence={'node':node,'source_blob':sha,'viewport':native,'dpr':1,'route':'/#/orders/:synthetic-order-id',
                  'fixture':'real local synthetic delivered COD; purchased two, first unit requested for return',
                  'state':'canonical delivered parent status after partial return','commit':os.environ.get('GITHUB_SHA'),
                  'source_crop':{'x':x,'y':y,'width':w,'height':h},'actual_crop':box,'actual_scroll_y':scroll,
                  'metrics':{'heading':title.bounding_box(),'status':status.bounding_box(),'background':hero.evaluate('(e)=>getComputedStyle(e).backgroundColor'),
                             'status_color':status.evaluate('(e)=>getComputedStyle(e).color'),'separate_receipt_available':True},
                  'screenshots':screenshots,'copy':{'shared_heading':'Trạng thái đơn hàng','shared_status':'Đã giao'},
                  'scope':'delivered status hero only; source sample date and embedded receipt action absent from actual generic hero; actual receipt available separately; no full-frame claim'}
        capture=os.environ.get('RETURN_NATIVE_CAPTURE_DIR')
        if capture:
            (Path(capture)/(node.replace(':','-')+'-delivered-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('DELIVERED_HERO_NATIVE '+json.dumps(evidence,separators=(',',':')),flush=True)
    finally:page.set_viewport_size(old)

CANCEL_NATIVE={
    720:('968:5285','Screen-Cancel-order-Confirmation-Desktop-720__968-5285.svg','4dfb8625810e6008bd980468a99461e8d8bbe148',92,484,536,48),
    390:('968:5286','Screen-Cancel-order-Confirmation-Mobile-390__968-5286.svg','e1bccd1489a04672cf3990568abb06fab21c639d',44,458,302,96),
}
def capture_cancel_actions(browser,page,oid):
    old=page.viewport_size;width=720 if old['width']==1440 else 390
    node,filename,sha,x,y,w,h=CANCEL_NATIVE[width]
    assert old['width'] in (1440,390) and old['height']==900
    native={'width':width,'height':720}
    source=Path(__file__).resolve().parents[3]/'figma/06-module-order'/filename
    raw=source.read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==sha
    svg=ET.fromstring(raw)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,720)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    kw,kh=(168,48) if width==720 else (302,44)
    cx,cy,cw,ch=(456,484,172,48) if width==720 else (44,510,302,44)
    assert any(float(r.get('x',0))==x+.5 and float(r.get('y',0))==y+.5 and r.get('width')==str(kw-1) and r.get('height')==str(kh-1) and r.get('fill')=='#FFFDF9' for r in rects)
    assert any(r.get('x')==str(cx) and r.get('y')==str(cy) and r.get('width')==str(cw) and r.get('height')==str(ch) and r.get('fill')=='#A63D32' for r in rects)
    assert urlsplit(page.url).fragment=='/orders/'+oid+'/cancel'
    try:
        page.set_viewport_size(native)
        assert page.evaluate('devicePixelRatio')==1
        actions=page.locator('.cancel-card .cancel-actions')
        expect(actions).to_have_count(1);expect(actions).to_be_visible()
        keep=actions.get_by_role('button',name='Giữ đơn hàng',exact=True)
        confirm=actions.get_by_role('button',name='Xác nhận hủy đơn',exact=True)
        expect(keep).to_be_enabled();expect(confirm).to_be_enabled()
        assert ' '.join(actions.inner_text().split())=='Giữ đơn hàng Xác nhận hủy đơn'
        assert actions.locator('button').count()==2
        assert actions.locator('a,input,textarea,select,img,svg,iframe,canvas,[role=alert]').count()==0
        expect(confirm).to_have_css('background-color','rgb(168, 61, 51)')
        expect(confirm).to_have_css('border-radius','8px')
        actions.scroll_into_view_if_needed()
        box=actions.bounding_box();k=keep.bounding_box();c=confirm.bounding_box()
        assert box and k and c and box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width and box['y']+box['height']<=720
        assert all(b['x']>=box['x'] and b['y']>=box['y'] and b['x']+b['width']<=box['x']+box['width'] and b['y']+b['height']<=box['y']+box['height'] for b in (k,c))
        if width==720:
            assert k['x']+k['width']<=c['x'] and k['y']==c['y'] and k['height']>=48 and c['height']>=48
        else:
            assert k['y']+k['height']<=c['y'] and k['x']==c['x'] and abs(k['width']-c['width'])<=1 and k['height']>=44 and c['height']>=44
        assert actions.evaluate("""(e)=>{
            const buttons=Array.from(e.querySelectorAll('button'));
            return buttons.every(b=>{const r=b.getBoundingClientRect();
                return [[r.x+5,r.y+5],[r.x+r.width/2,r.y+r.height/2],[r.right-5,r.bottom-5]].every(([x,y])=>{
                    const hit=document.elementFromPoint(x,y);return !!hit&&(hit===b||b.contains(hit));
                });
            });
        }""")
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        scroll=page.evaluate('window.scrollY')
        source_context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
        try:
            sp=source_context.new_page();sp.goto(source.as_uri())
            assert sp.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':720}
            source_png=sp.screenshot(clip={'x':x,'y':y,'width':w,'height':h},animations='disabled')
        finally:source_context.close()
        assert ' '.join(actions.inner_text().split())=='Giữ đơn hàng Xác nhận hủy đơn'
        assert actions.bounding_box()==box and page.evaluate('window.scrollY')==scroll
        actual_png=actions.screenshot(animations='disabled')
        assert page.evaluate('window.scrollY')==scroll
        screenshots=[reschedule_png(node,'source-cancel-actions',source_png),reschedule_png(node,'actual-cancel-actions',actual_png)]
        evidence={'node':node,'source_blob':sha,'viewport':native,'dpr':1,'route':'/#/orders/:synthetic-order-id/cancel',
                  'fixture':'real local synthetic pending COD eligible for cancellation','state':'eligible confirmation actions before cancel',
                  'commit':os.environ.get('GITHUB_SHA'),'source_crop':{'x':x,'y':y,'width':w,'height':h},'actual_crop':box,
                  'actual_scroll_y':scroll,'screenshots':screenshots,
                  'metrics':{'keep':k,'confirm':c,'keep_focus_visible':keep.evaluate("(e)=>e.matches(':focus-visible')"),
                             'confirm_focus_visible':confirm.evaluate("(e)=>e.matches(':focus-visible')"),
                             'source_destructive':'#A63D32','actual_destructive':confirm.evaluate('(e)=>getComputedStyle(e).backgroundColor')},
                  'copy':{'source':['Giữ đơn hàng','Xác nhận hủy'],'actual':['Giữ đơn hàng','Xác nhận hủy đơn']},
                  'scope':'only two generic confirmation controls/gap; copy and shade/layout residual; no order reference, context or full-frame claim'}
        capture=os.environ.get('RETURN_NATIVE_CAPTURE_DIR')
        if capture:
            (Path(capture)/(node.replace(':','-')+'-cancel-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('CANCEL_ACTIONS_NATIVE '+json.dumps(evidence,separators=(',',':')),flush=True)
    finally:page.set_viewport_size(old)

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,headless=True,args=['--no-sandbox'])
    for width in [1440,390]:
        page=browser.new_page(viewport={'width':width,'height':900},device_scale_factor=1)
        errors=[];case_writes=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:case_writes.append(r.url) if r.method=='POST' and (r.url.endswith('/support') or r.url.endswith('/returns')) else None)
        page.goto(base+'/#/cart')
        page.evaluate("""async()=>{const cfg=await import('/src/lib/api-config.ts');if(!cfg.isLive)throw Error('Live mode required');const {addToCart}=await import('/src/features/commerce/cart.ts');addToCart({id:'moc',variantId:'natural',name:'Ghế băng Mộc',price:3190000,variant:'Natural',quantity:2})}""")
        page.get_by_role('button',name='Tiếp tục',exact=True).click()
        page.get_by_label('Họ tên',exact=True).fill('QA Synthetic')
        page.get_by_label('Số điện thoại',exact=True).fill('0900001234')
        page.get_by_label('Khu vực nhận hàng').select_option('HCM')
        page.get_by_label('Hình thức nhận hàng').select_option('hcm-delivery')
        page.get_by_label('Lịch khả dụng').select_option(index=1)
        page.get_by_label('Địa chỉ giao hàng',exact=True).fill('QA địa chỉ tổng hợp')
        with page.expect_response(lambda r:r.url.endswith('/api/v1/checkout/quote') and r.request.method=='POST') as quoted:
            page.get_by_role('button',name='Tiếp tục thanh toán').click()
        assert quoted.value.ok and quoted.value.json()['snapshot']['total_vnd']==6460000
        assert quoted.value.request.post_data_json['items']==[{'product_id':'moc','variant_id':'natural','quantity':2}]
        page.get_by_role('checkbox',name='Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.',exact=True).check()
        page.get_by_role('button',name='Xem lại đơn hàng').click()
        with page.expect_response(lambda r:r.url.endswith('/api/v1/orders') and r.request.method=='POST') as placed:
            page.get_by_role('button',name='Đặt hàng').click()
        order=placed.value.json();assert placed.value.ok and order['total_vnd']==6460000
        assert order['items'][0]['quantity']==2 and order['items'][0]['variant_id']=='natural'
        expect(page.get_by_role('heading',name='Đặt hàng thành công',level=1,exact=True)).to_be_visible(timeout=15000)
        order_link=page.get_by_role('link',name='Xem chi tiết đơn hàng',exact=True)
        expect(order_link).to_have_attribute('href','#/orders/'+order['id'])
        order_link.click()
        expect(page.get_by_role('heading',name='Nhóm giao nhận')).to_be_visible()
        # ORD-RSC-003: read canonical original purchase and fulfillment,
        # then observe the genuine customer write and post-write readback.
        detail_path='/api/v1/orders/'+order['id']
        def read_order_json(path):
            r=page.request.get(base+path);assert r.status==200;return r.json()
        original_order=read_order_json(detail_path)
        original_fulfillment=read_order_json(detail_path+'/fulfillment')
        original_receipt=read_order_json(detail_path+'/receipt')
        assert original_order==order and len(original_fulfillment['groups'])==1
        assert original_receipt['kind']=='order_confirmation' and original_receipt['items']==order['items']
        assert original_receipt['snapshot']==order['checkout_snapshot'] and original_receipt['total_vnd']==order['total_vnd']
        target=original_fulfillment['groups'][0]
        assert target['status']=='preparing' and target['reschedule_slots']
        action_path=detail_path+'/fulfillments/'+target['id']+'/reschedule'
        reschedule_writes=[]
        def observe_reschedule(request):
            path=urlsplit(request.url).path
            if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
                reschedule_writes.append((request.method,path))
        page.on('request',observe_reschedule)
        page.get_by_role('button',name='Đổi lịch giao nhận').click()
        page.get_by_role('region',name='Đổi lịch giao nhận').get_by_role('radio').first.check()
        schedule=page.get_by_role('region',name='Đổi lịch giao nhận',exact=True)
        chosen=schedule.get_by_role('radio').first
        slot=chosen.input_value()
        assert slot==target['reschedule_slots'][0] and slot!=target['slot']
        expect(chosen).to_be_checked()
        capture_selected_date(browser,page,order['id'],slot)
        expect(chosen).to_be_checked();expect(chosen).to_have_value(slot)
        with page.expect_response(lambda r:urlsplit(r.url).path==detail_path and r.request.method=='GET') as reread_order:
            with page.expect_response(lambda r:urlsplit(r.url).path==detail_path+'/fulfillment' and r.request.method=='GET') as reread_fulfillment:
                with page.expect_response(lambda r:urlsplit(r.url).path==action_path and r.request.method=='POST') as changed:
                    page.get_by_role('button',name='Xác nhận đổi lịch').click()
        assert changed.value.status==200 and changed.value.request.post_data_json=={'slot':slot,'version':target['version']}
        assert reread_order.value.status==200 and reread_order.value.json()==original_order
        assert reread_fulfillment.value.status==200
        current=reread_fulfillment.value.json()
        assert changed.value.json()==current==read_order_json(detail_path+'/fulfillment')
        assert len(current['groups'])==1 and current['history']==original_fulfillment['history']
        new_group=current['groups'][0]
        assert new_group['slot']==slot and new_group['version']==target['version']+1
        assert new_group['events'][:-1]==target['events'] and len(new_group['events'])==len(target['events'])+1
        assert new_group['events'][-1]['event']=='rescheduled' and new_group['events'][-1]['slot']==slot
        mutable={'slot','version','events','reschedule_slots'}
        assert {k:v for k,v in new_group.items() if k not in mutable}=={k:v for k,v in target.items() if k not in mutable}
        assert new_group['allocations']==target['allocations'] and slot not in new_group['reschedule_slots']
        expect(page.get_by_text('Lịch giao nhận đã được cập nhật.')).to_be_visible()
        group=page.locator('article').filter(has=page.get_by_role('heading',name=target['label'],exact=True))
        expect(group).to_have_count(1)
        expect(group.get_by_text('Lịch hiện tại: '+slot,exact=True)).to_be_visible()
        expect(group.get_by_text('Đang chuẩn bị',exact=True)).to_be_visible()
        group.get_by_text('Lịch sử nhóm',exact=True).click()
        expect(group.get_by_text('Đã đổi lịch · '+slot,exact=False)).to_be_visible()
        assert read_order_json(detail_path)==original_order
        assert read_order_json(detail_path+'/receipt')==original_receipt
        with page.expect_download() as d:
            page.get_by_role('button',name='Tải xác nhận đơn hàng (.json)').click()
        assert d.value.suggested_filename.endswith('.json')
        assert json.loads(d.value.path().read_text(encoding='utf-8'))==original_receipt
        assert reschedule_writes==[('POST',action_path)]
        page.remove_listener('request',observe_reschedule)
        print(f'PASS ORD-RSC-003 {width}: exact actual reschedule200 and canonical reread, selected offered slot/version, one group event, unchanged Order and downloaded historical receipt, no other write',flush=True)
        code=page.get_by_role('heading',level=1).inner_text()
        oid=page.url.split('/')[-1]
        page.get_by_role('link',name='Hỗ trợ sau mua').click()
        missing=page.get_by_role('link',name='Thiếu sản phẩm trong đơn hàng',exact=True)
        expect(missing).to_have_attribute('href','#/aftersales/new/'+oid+'/missing')
        missing.click()
        expect(page).to_have_url(base+'/#/aftersales/new/'+oid+'/missing')
        expect(page.get_by_role('heading',name='Các đợt giao của đơn hàng',exact=True)).to_be_visible()
        expect(page.get_by_text('Sản phẩm này vẫn thuộc nhóm đang giao nhận.',exact=True)).to_be_visible()
        expect(page.get_by_role('button',name='Gửi yêu cầu hỗ trợ',exact=True)).to_have_count(0)
        assert not case_writes
        # Real pending parent is also a confirmed unavailable return. The
        # state-specific presentation must not expose any submission control.
        def blocked_return(order_id,purchased,reason,native=False):
            expect(page).to_have_url(base+'/#/aftersales/new/'+order_id+'/return')
            expect(page.get_by_role('heading',name='Không đủ điều kiện trả',level=1,exact=True)).to_be_visible()
            expect(page.get_by_text('Sản phẩm hiện không thể tạo yêu cầu trả hàng.',exact=True)).to_be_visible()
            item=page.locator('.item-card');warning=page.locator('.return-ineligible-note')
            expect(item.get_by_text('Số lượng đã mua',exact=True).locator('xpath=following-sibling::dd')).to_have_text(str(purchased))
            expect(item.get_by_text('Có thể trả',exact=True).locator('xpath=following-sibling::dd')).to_have_text('0')
            expect(item).to_have_css('background-color','rgb(241, 236, 228)')
            expect(warning.get_by_role('heading',name='Chưa đủ điều kiện trả hàng',exact=True)).to_be_visible()
            expect(warning.get_by_text(reason,exact=True)).to_be_visible()
            expect(warning).to_have_css('background-color','rgb(251, 244, 233)')
            expect(page.get_by_role('button',name='Gửi yêu cầu trả hàng',exact=True)).to_have_count(0)
            expect(page.get_by_role('spinbutton',name='Số lượng trả',exact=True)).to_have_count(0)
            expect(page.get_by_role('textbox',name='Lý do trả hàng')).to_have_count(0)
            back=page.locator('.return-ineligible-actions').get_by_role('link',name='Về đơn hàng',exact=True)
            expect(back).to_have_attribute('href','#/orders/'+order_id)
            assert warning.get_by_role('link',name='Về đơn hàng',exact=True).count()==0
            a=back.bounding_box();w=warning.bounding_box()
            assert a and w and abs(a['x']-w['x'])<.5 and a['y']>w['y']+w['height'] and a['height']==48
            assert abs(a['width']-(w['width'] if width==390 else 124))<.5,(a,w)
            if native:native_return_component(browser,page,item,warning,back,reason)
            back.focus();expect(back).to_be_focused()
        page.goto(base+'/#/aftersales/new/'+oid+'/return')
        blocked_return(oid,2,'Theo trạng thái hiện tại, đơn này chưa hỗ trợ trả hàng.')
        assert not case_writes
        page.goto(base+'/#/orders/track')
        # ORD-PUB-ACC-003/004: the public lookup is a read-only verification
        # POST, not a grant of private order access. Test the same live guest
        # fixture for correct context, wrong context, and an absent reference.
        order_before=page.request.get(base+'/api/v1/orders/'+oid);assert order_before.ok
        order_before=order_before.json()
        fulfillment_before=page.request.get(base+'/api/v1/orders/'+oid+'/fulfillment');assert fulfillment_before.ok
        fulfillment_before=fulfillment_before.json()
        lookup_calls=[];lookup_writes=[]
        def observe_lookup(request):
            path=urlsplit(request.url).path
            if path=='/api/v1/orders/lookup' and request.method=='POST':
                lookup_calls.append(path)
            elif path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
                lookup_writes.append((request.method,path))
        def lookup_response(response):
            return urlsplit(response.url).path=='/api/v1/orders/lookup' and response.request.method=='POST'
        page.on('request',observe_lookup)
        page.get_by_label('Mã đơn hàng').fill(code);page.get_by_label('Số điện thoại đặt hàng').fill('0900001234')
        with page.expect_response(lookup_response) as successful:
            page.get_by_role('button',name='Tra cứu').click()
        expect(page.get_by_role('heading',name=code)).to_be_visible()
        assert successful.value.status==200
        assert successful.value.request.post_data_json=={'reference':code,'phone':'0900001234'}
        projection=successful.value.json()
        assert set(projection)=={'code','status','created_at','total_vnd','items','fulfillment_groups'}
        assert projection['code']==code and projection['status']==order_before['status'] and projection['total_vnd']==order_before['total_vnd']
        assert projection['items']==[{'name':line['name'],'quantity':line['quantity'],'variant_label':line.get('variant_label')} for line in order_before['items']]
        assert projection['fulfillment_groups']==[{k:group[k] for k in ('label','method','slot','status')} for group in fulfillment_before['groups']]
        reference=page.get_by_label('Mã đơn hàng')
        phone=page.get_by_label('Số điện thoại đặt hàng')
        panel=page.locator('.tracking-error[role="status"]')
        result=page.locator('.tracking-focus .panel')
        expect(result).to_be_visible()
        for line in projection['items']:
            expect(result.get_by_text(line['name']+' · '+(line['variant_label'] or '')+' × '+str(line['quantity']),exact=True)).to_be_visible()
        assert all(value not in result.inner_text() for value in (oid,'0900001234','QA địa chỉ tổng hợp','QA Synthetic'))
        missing_ref='QA-NONEXISTENT-'+uuid.uuid4().hex[:16]
        assert missing_ref!=code and re.fullmatch(r'[A-Z0-9a-z-]{5,32}',missing_ref)
        failed_bodies=[];failed_views=[]
        for index,ref in enumerate([code,missing_ref]):
            reference.fill(ref);phone.fill('0900009999')
            expect(result).to_have_count(0)
            with page.expect_response(lookup_response) as failed:
                page.get_by_role('button',name='Tra cứu' if index==0 else 'Thử lại').click()
            assert failed.value.status==404
            assert failed.value.request.post_data_json=={'reference':ref,'phone':'0900009999'}
            failed_bodies.append(failed.value.json())
            expect(panel).to_be_visible()
            expect(panel.locator('strong')).to_have_text('Không thể mở đơn hàng')
            expect(panel.locator('p')).to_have_text('Kiểm tra lại mã đơn và số điện thoại rồi thử lại.')
            failed_views.append(panel.inner_text())
            expect(reference).to_have_value(ref)
            expect(phone).to_have_value('0900009999')
            expect(result).to_have_count(0)
            expect(page.get_by_role('heading',name=code,exact=True)).to_have_count(0)
            expect(page.get_by_role('button',name='Thử lại',exact=True)).to_be_enabled()
        assert failed_bodies==[{'error':'Không tìm thấy.'}]*2 and failed_views[0]==failed_views[1]
        reference.fill(code);phone.fill('0900001234')
        with page.expect_response(lookup_response) as corrected:
            page.get_by_role('button',name='Thử lại',exact=True).click()
        assert corrected.value.status==200 and corrected.value.json()==projection
        assert corrected.value.request.post_data_json=={'reference':code,'phone':'0900001234'}
        expect(page.get_by_role('heading',name=code,exact=True)).to_be_visible()
        expect(panel).to_have_count(0)
        assert all(value not in result.inner_text() for value in (oid,'0900001234','QA địa chỉ tổng hợp','QA Synthetic'))
        assert len(lookup_calls)==4 and not lookup_writes and not case_writes
        assert page.request.get(base+'/api/v1/orders/'+oid).json()==order_before
        assert page.request.get(base+'/api/v1/orders/'+oid+'/fulfillment').json()==fulfillment_before
        page.remove_listener('request',observe_lookup)
        print(f'PASS ORD-PUB-ACC-003/004 {width}x900 real lookup: verified context only, mismatch and missing identical 404/retry, no stale projection or mutation, corrected retry restores safe result',flush=True)
        cancel_detail='/api/v1/orders/'+oid
        def read_cancel_state(path):
            r=page.request.get(base+path);assert r.status==200;return r.json()
        cancel_before=read_cancel_state(cancel_detail)
        cancel_ful_before=read_cancel_state(cancel_detail+'/fulfillment')
        cancel_receipt=read_cancel_state(cancel_detail+'/receipt')
        assert cancel_before==order_before and cancel_ful_before==fulfillment_before
        assert cancel_before['can_cancel'] and cancel_before['status']=='pending' and not cancel_before['can_return']
        assert cancel_receipt['kind']=='order_confirmation' and cancel_receipt['items']==cancel_before['items']
        assert cancel_receipt['snapshot']==cancel_before['checkout_snapshot'] and cancel_receipt['total_vnd']==cancel_before['total_vnd']
        cancel_writes=[]
        def observe_cancel(request):
            path=urlsplit(request.url).path
            if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
                cancel_writes.append((request.method,path))
        page.on('request',observe_cancel)
        page.goto(base+'/#/orders/'+oid+'/cancel')
        page.get_by_role('button',name='Xác nhận hủy đơn').wait_for()
        card=page.locator('.cancel-card')
        expect(card.get_by_text('Đơn hàng sẽ dừng xử lý. Thao tác này không thể hoàn tác.',exact=True)).to_be_visible()
        expect(card.get_by_text('Hủy đơn không phải là xác nhận hoàn tiền.',exact=True)).to_be_visible()
        expect(card.get_by_role('heading',name='Nhóm giao nhận của đơn hàng',exact=True)).to_be_visible()
        expect(card.get_by_role('button',name='Xác nhận hủy đơn',exact=True)).to_be_enabled()
        keep=card.get_by_role('button',name='Giữ đơn hàng',exact=True)
        keep.focus();expect(keep).to_be_focused()
        with page.expect_response(lambda r:urlsplit(r.url).path==cancel_detail+'/fulfillment' and r.request.method=='GET') as kept_fulfillment:
            with page.expect_response(lambda r:urlsplit(r.url).path==cancel_detail and r.request.method=='GET') as kept:
                page.keyboard.press('Enter')
        assert kept.value.status==200 and kept.value.json()==cancel_before
        assert kept_fulfillment.value.status==200 and kept_fulfillment.value.json()==cancel_ful_before
        expect(page).to_have_url(base+'/#/orders/'+oid)
        expect(page.get_by_role('heading',name=cancel_before['code'],level=1,exact=True)).to_be_visible()
        # Keep remounts Fulfillment for the same Order; wait for the real
        # combined readback and actual parent guard clearance before leaving.
        expect(page.locator('.order-status-hero [role=status]')).to_have_count(0)
        for prior in cancel_ful_before['groups']:
            active_group=page.locator('article').filter(has=page.get_by_role('heading',name=prior['label'],exact=True))
            expect(active_group.get_by_text('Đang chuẩn bị',exact=True)).to_be_visible()
            expect(active_group.get_by_text('Lịch hiện tại: '+prior['slot'],exact=True)).to_be_visible()
        cancel_link=page.get_by_role('link',name='Hủy đơn hàng',exact=True)
        expect(cancel_link).to_be_visible();expect(cancel_link).to_have_attribute('href','#/orders/'+oid+'/cancel')
        assert not cancel_writes and read_cancel_state(cancel_detail)==cancel_before
        assert read_cancel_state(cancel_detail+'/fulfillment')==cancel_ful_before and read_cancel_state(cancel_detail+'/receipt')==cancel_receipt
        cancel_link.click()
        expect(page).to_have_url(base+'/#/orders/'+oid+'/cancel')
        expect(card.get_by_role('button',name='Xác nhận hủy đơn',exact=True)).to_be_enabled()
        capture_cancel_actions(browser,page,oid)
        assert page.viewport_size=={'width':width,'height':900} and not cancel_writes
        # Real cancellation succeeds; emulate only the subsequent GET outage.
        detail_url='**/api/v1/orders/'+oid
        def unavailable(route):
            if route.request.method=='GET':
                route.fulfill(status=503,content_type='application/json',body='{"error":"QA refresh unavailable"}')
            else:route.continue_()
        page.route(detail_url,unavailable)
        with page.expect_response(lambda r:r.url.endswith('/orders/'+oid+'/cancel') and r.request.method=='POST') as cancelled:
            page.get_by_role('button',name='Xác nhận hủy đơn').click()
        assert cancelled.value.ok and cancelled.value.json()['status']=='cancelled'
        expect(page.get_by_role('heading',name='Yêu cầu hủy đã thành công')).to_be_visible()
        page.unroute(detail_url,unavailable)
        with page.expect_response(lambda r:urlsplit(r.url).path==cancel_detail+'/fulfillment' and r.request.method=='GET') as refreshed_ful:
            with page.expect_response(lambda r:urlsplit(r.url).path==cancel_detail and r.request.method=='GET') as refreshed_order:
                page.get_by_role('button',name='Thử lại').click()
        expect(page.get_by_text('Đã hủy',exact=True).first).to_be_visible()
        assert cancelled.value.status==200 and refreshed_order.value.status==200 and refreshed_ful.value.status==200
        cancel_after=refreshed_order.value.json()
        assert cancel_after==cancelled.value.json()==read_cancel_state(cancel_detail)
        assert cancel_after=={**cancel_before,'status':'cancelled','can_cancel':False,'can_return':False}
        cancel_ful_after=refreshed_ful.value.json()
        assert cancel_ful_after==read_cancel_state(cancel_detail+'/fulfillment')
        assert len(cancel_ful_after['groups'])==len(cancel_ful_before['groups'])
        assert cancel_ful_after['history'][:-1]==cancel_ful_before['history'] and len(cancel_ful_after['history'])==len(cancel_ful_before['history'])+1
        assert cancel_ful_after['history'][-1]['status']=='cancelled'
        expect(page.locator('.order-status-hero .parent-status')).to_have_text('Đã hủy')
        for prior,current in zip(cancel_ful_before['groups'],cancel_ful_after['groups']):
            assert prior['status']=='preparing' and current['status']=='cancelled'
            assert current['version']==prior['version']+1 and current['reschedule_slots']==[]
            assert len(current['events'])==len(prior['events'])+1 and current['events'][:-1]==prior['events']
            assert current['events'][-1]['event']=='cancelled' and current['events'][-1]['slot']==prior['slot']
            assert current=={**prior,'status':'cancelled','version':prior['version']+1,'reschedule_slots':[],'events':current['events']}
            group=page.locator('article').filter(has=page.get_by_role('heading',name=current['label'],exact=True))
            expect(group).to_have_count(1)
            expect(group.get_by_text('Đã hủy',exact=True)).to_be_visible()
            group.get_by_text('Lịch sử nhóm',exact=True).click()
            expect(group.get_by_text('Đã hủy · '+current['slot'],exact=False)).to_be_visible()
        parent_history=page.locator('details').filter(has=page.get_by_text('Lịch sử đơn hàng',exact=True))
        expect(parent_history).to_have_count(1)
        parent_history.get_by_text('Lịch sử đơn hàng',exact=True).click()
        expect(parent_history.locator('li').last).to_contain_text('Đã hủy')
        expect(page.get_by_role('link',name='Hủy đơn hàng',exact=True)).to_have_count(0)
        expect(page.get_by_role('button',name='Đổi lịch giao nhận',exact=True)).to_have_count(0)
        assert read_cancel_state(cancel_detail+'/receipt')==cancel_receipt
        assert cancel_writes==[('POST',cancel_detail+'/cancel')]
        page.remove_listener('request',observe_cancel)
        print(f'PASS ORD-CAN-004 {width}: real keyboard Keep no mutation, one cancel200 with read outage, exact authentic retry canonical Order/groups/history/actions and unchanged COD receipt',flush=True)
        # Second local synthetic purchase follows verified delivery and user-facing aftersales.
        fixture=page.evaluate("""async()=>{
          const r=await fetch('/api/v1/checkout/options?zone=HCM').then(r=>r.json());
          const o=r.options.find(x=>x.id==='hcm-delivery');const items=[{product_id:'moc',variant_id:'natural',quantity:2}];
          const q=await fetch('/api/v1/checkout/quote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({items,zone:'HCM',option_id:o.id,slot:o.slots[0]})}).then(r=>r.json());
          const place=await fetch('/api/v1/orders',{method:'POST',headers:{'Content-Type':'application/json','Idempotency-Key':crypto.randomUUID()},body:JSON.stringify({items,quote_id:q.id,customer_name:'QA Synthetic',phone:'0900001234',delivery_address:'QA test address',payment_method:'cod'})});
          if(!place.ok)throw Error(await place.text());return place.json();
        }""")
        staff=p.request.new_context(base_url=base)
        assert staff.post('/api/v1/admin/session',data={"token":os.environ['ADMIN_TOKEN']}).status==204
        for state in ['confirmed','shipping','delivered']:
            response=staff.patch('/api/v1/admin/orders/'+fixture['id'],data={'status':state});assert response.ok,response.status
        staff.dispose()
        fixture_id=fixture['id'];line_id=fixture['items'][0]['line_id']
        assert fixture['items'][0]['quantity']==2 and fixture['items'][0]['variant_id']=='natural'
        page.goto(base+'/#/aftersales/new/'+fixture_id)
        damaged=page.get_by_role('link',name='Sản phẩm bị hư hỏng',exact=True)
        expect(damaged).to_have_attribute('href','#/aftersales/new/'+fixture_id+'/damaged')
        damaged.click()
        expect(page.get_by_role('heading',name='Sản phẩm bị hư hỏng',exact=True,level=1)).to_be_visible()
        expect(page.get_by_role('spinbutton',name='Số lượng bị ảnh hưởng',exact=True)).to_have_value('1')
        page.get_by_role('textbox',name='Mô tả vấn đề').fill('QA damaged item')
        with page.expect_response(lambda r:r.url.endswith('/orders/'+fixture_id+'/support') and r.request.method=='POST') as support:
            page.get_by_role('button',name='Gửi yêu cầu hỗ trợ',exact=True).click()
        assert support.value.ok
        assert support.value.request.post_data_json=={'line_id':line_id,'quantity':1,'intent':'damaged','description':'QA damaged item'}
        case=support.value.json()
        expect(page).to_have_url(base+'/#/aftersales/'+case['id'])
        expect(page.get_by_role('heading',name='Hồ sơ hỗ trợ sau mua',level=1,exact=True)).to_be_visible()
        expect(page.get_by_text('QA damaged item',exact=True)).to_be_visible()
        expect(page.get_by_role('link',name='Về đơn hàng',exact=True)).to_have_attribute('href','#/orders/'+fixture_id)
        def start_return():
            page.goto(base+'/#/aftersales/new/'+fixture_id)
            link=page.get_by_role('link',name='Bắt đầu trả hàng',exact=True)
            expect(link).to_have_attribute('href','#/aftersales/new/'+fixture_id+'/return');link.click()
            expect(page).to_have_url(base+'/#/aftersales/new/'+fixture_id+'/return')
        initial_order=page.request.get(base+'/api/v1/orders/'+fixture_id);assert initial_order.ok
        initial_order=initial_order.json()
        assert initial_order['id']==fixture_id and initial_order['status']=='delivered' and initial_order['can_return'] is True
        assert len(initial_order['items'])==1 and initial_order['items'][0]['line_id']==line_id and initial_order['items'][0]['quantity']==2
        return_ids=[]
        for remaining in [2,1]:
            start_return()
            expect(page.get_by_role('heading',name='Trả hàng',level=1,exact=True)).to_be_visible()
            quantity=page.get_by_role('spinbutton',name='Số lượng trả',exact=True)
            expect(quantity).to_have_attribute('max',str(remaining));expect(quantity).to_have_value('1')
            expect(page.get_by_text('Có thể trả',exact=True).locator('xpath=following-sibling::dd')).to_have_text(str(remaining))
            page.get_by_role('textbox',name='Lý do trả hàng').fill('QA partial return')
            with page.expect_response(lambda r:r.url.endswith('/orders/'+fixture_id+'/returns') and r.request.method=='POST') as returned:
                page.get_by_role('button',name='Gửi yêu cầu trả hàng',exact=True).click()
            assert returned.value.ok
            assert returned.value.request.post_data_json=={'line_id':line_id,'quantity':1,'reason':'QA partial return'}
            ret=returned.value.json();return_ids.append(ret['id'])
            expect(page).to_have_url(base+'/#/aftersales/'+ret['id'])
            expect(page.get_by_role('heading',name='Yêu cầu trả hàng',level=1,exact=True)).to_be_visible()
            expect(page.get_by_text('QA partial return',exact=True)).to_be_visible()
            expect(page.get_by_role('link',name='Về đơn hàng',exact=True)).to_have_attribute('href','#/orders/'+fixture_id)
            assert ret['order_id']==fixture_id and ret['line_id']==line_id and ret['quantity']==1
            assert ret['status']!='rejected'
            if remaining==2:
                # AFS-RET-002/003: one of two purchased units is requested for
                # return; neither the canonical Order nor its customer view
                # may present the whole purchase as returned.
                midpoint=page.request.get(base+'/api/v1/orders/'+fixture_id);assert midpoint.ok
                midpoint=midpoint.json()
                assert midpoint['id']==fixture_id and midpoint['status']=='delivered' and midpoint['can_return'] is True
                assert midpoint['items']==initial_order['items'] and midpoint['total_vnd']==initial_order['total_vnd']
                midpoint_returns=page.request.get(base+'/api/v1/returns');assert midpoint_returns.ok
                midpoint_returns=midpoint_returns.json()
                owned=[r for r in midpoint_returns if r['order_id']==fixture_id]
                assert len(owned)==1 and owned[0]['id']==ret['id'] and owned[0]['line_id']==line_id and owned[0]['quantity']==1
                midpoint_writes=[]
                def observe_midpoint(request):
                    path=urlsplit(request.url).path
                    if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
                        midpoint_writes.append((request.method,path))
                page.on('request',observe_midpoint)
                page.get_by_role('link',name='Về đơn hàng',exact=True).click()
                expect(page).to_have_url(base+'/#/orders/'+fixture_id)
                expect(page.get_by_role('heading',name=fixture['code'],level=1,exact=True)).to_be_visible()
                order_status=page.locator('.order-status-hero .parent-status')
                expect(order_status).to_be_visible()
                expect(order_status).to_have_text('Đã giao')
                history=page.locator('.historyline')
                expect(history).to_have_count(1)
                purchased=initial_order['items'][0]
                expect(history.get_by_text(purchased['name'],exact=True)).to_be_visible()
                pack=(purchased.get('pack') or '').strip()
                unit=((purchased.get('pack_details') or {}).get('selling_unit') or '').strip() or 'bộ'
                quantity_label=f'2 {unit} × {pack}' if pack else 'Số lượng: 2'
                expect(history.locator('small').filter(has_text=re.compile(r'^'+re.escape(quantity_label)+r' · '))).to_be_visible()
                # Native delivered hero is backed by the same current Order;
                # receipt stays separately accessible and historically exact.
                expect(page.get_by_role('button',name='Tải xác nhận đơn hàng (.json)',exact=True)).to_be_enabled()
                delivered_receipt=page.request.get(base+'/api/v1/orders/'+fixture_id+'/receipt')
                assert delivered_receipt.status==200
                delivered_receipt=delivered_receipt.json()
                assert delivered_receipt['kind']=='order_confirmation' and delivered_receipt['snapshot']==midpoint['checkout_snapshot']
                assert delivered_receipt['items']==midpoint['items'] and delivered_receipt['total_vnd']==midpoint['total_vnd']
                capture_delivered_hero(browser,page,fixture_id)
                assert page.viewport_size=={'width':width,'height':900}
                assert page.request.get(base+'/api/v1/orders/'+fixture_id).json()==midpoint
                assert page.request.get(base+'/api/v1/returns').json()==midpoint_returns
                assert len(case_writes)==2 and not midpoint_writes
                page.remove_listener('request',observe_midpoint)
                print(f'PASS AFS-RET-002/003 {width}x900 partial midpoint: delivered Order unchanged, historical quantity 2, one unit requested, still eligible; canonical pointer Back read-only',flush=True)
        assert len(set(return_ids))==2
        # Preserve the original 1440/390x900 pointer-click regression first;
        # the native 720/390-size keyboard check below supplements it.
        start_return()
        expect(page.get_by_role('heading',name='Chưa đủ điều kiện trả hàng',exact=True)).to_be_visible()
        expect(page.get_by_role('button',name='Gửi yêu cầu trả hàng',exact=True)).to_have_count(0)
        blocked_return(fixture_id,2,'Không còn số lượng đủ điều kiện trả cho sản phẩm này.')
        assert len(case_writes)==3
        # Following the only available order action must be read-only and
        # retain the exact canonical historical order and prior return IDs.
        saved_order=page.request.get(base+'/api/v1/orders/'+fixture_id);assert saved_order.ok
        saved_returns=page.request.get(base+'/api/v1/returns');assert saved_returns.ok
        page.locator('.return-ineligible-actions').get_by_role('link',name='Về đơn hàng',exact=True).click()
        expect(page).to_have_url(base+'/#/orders/'+fixture_id)
        expect(page.get_by_role('heading',name=fixture['code'],level=1,exact=True)).to_be_visible()
        assert page.request.get(base+'/api/v1/orders/'+fixture_id).json()==saved_order.json()
        assert page.request.get(base+'/api/v1/returns').json()==saved_returns.json()
        assert len(case_writes)==3
        assert page.evaluate("!JSON.stringify(localStorage).includes('0900001234')")
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        assert not errors,errors
        print(f'PASS {width}x900 exhausted return: pointer canonical Back, prior returns intact',flush=True)
        # Use the same real fulfilled order and the two existing successful
        # returns; no extra placement/return solely for visual evidence.
        authoritative=saved_order.json()
        assert authoritative['id']==fixture_id and authoritative['status']=='delivered' and authoritative['can_return'] is False
        assert len(authoritative['items'])==1 and authoritative['items'][0]['line_id']==line_id and authoritative['items'][0]['quantity']==2
        consumed=[r for r in saved_returns.json() if r['order_id']==fixture_id and r['line_id']==line_id and r['status']!='rejected']
        assert {r['id'] for r in consumed}==set(return_ids) and sum(r['quantity'] for r in consumed)==2
        native_w=390 if width==390 else 720
        page.set_viewport_size({'width':native_w,'height':NATIVE[native_w][1]})
        view_writes=[]
        def observe_native(request):
            path=urlsplit(request.url).path
            if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
                view_writes.append((request.method,path))
        page.on('request',observe_native)
        start_return()
        expect(page.get_by_role('heading',name='Chưa đủ điều kiện trả hàng',exact=True)).to_be_visible()
        expect(page.get_by_role('button',name='Gửi yêu cầu trả hàng',exact=True)).to_have_count(0)
        blocked_return(fixture_id,2,'Không còn số lượng đủ điều kiện trả cho sản phẩm này.',native=True)
        form=page.locator('.return-ineligible .intake-grid')
        expect(form).to_be_visible()
        historical=form.locator('.item-card')
        expect(historical.get_by_text(authoritative['items'][0]['name'],exact=True)).to_be_visible()
        variant_name=authoritative['items'][0].get('variant_label')
        if variant_name:expect(historical.get_by_text(variant_name,exact=True)).to_be_visible()
        expect(form.locator('input,select,textarea,button,[role=button]')).to_have_count(0)
        expect(form.get_by_role('link')).to_have_count(1)
        back=form.get_by_role('link',name='Về đơn hàng',exact=True)
        expect(back).to_be_focused()
        assert len(case_writes)==3 and not view_writes
        # Following the only available order action must be keyboard-usable,
        # read-only and retain the exact historical order and prior return IDs.
        page.keyboard.press('Enter')
        expect(page).to_have_url(base+'/#/orders/'+fixture_id)
        expect(page.get_by_role('heading',name=fixture['code'],level=1,exact=True)).to_be_visible()
        assert page.request.get(base+'/api/v1/orders/'+fixture_id).json()==saved_order.json()
        assert page.request.get(base+'/api/v1/returns').json()==saved_returns.json()
        assert len(case_writes)==3 and not view_writes
        page.remove_listener('request',observe_native)
        page.set_viewport_size({'width':width,'height':900})
        print(f'PASS native exhausted return {NATIVE[native_w][0]}: actual delivered quantity2→0, prior returns intact, no selection/submit/API writes, keyboard canonical Back',flush=True)
        assert page.evaluate("!JSON.stringify(localStorage).includes('0900001234')")
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        assert not errors,errors
        print(f'PASS {width}px live checkout, split-ready view, reschedule, receipt, missing-item gate, guest lookup, cancel, support and partial returns',flush=True)
        page.close()
    browser.close()
