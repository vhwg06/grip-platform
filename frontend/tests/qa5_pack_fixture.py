"""Synthetic typed fixed Pack fixture using actual authorized API only."""
import uuid
def req(c,m,path,data=None):
 r=c.fetch("/api/v1"+path,method=m,data=data)
 assert r.ok,(m,path,r.status,r.text()[:500])
 return r.json() if r.status!=204 else None
def seed(staff):
 suffix=uuid.uuid4().hex[:6]
 packdef=req(staff,"POST","/admin/references",{"kind":"definition","code":"qa-pack-"+suffix,"name":"Quy cách QA","value_kind":"master_reference","target_kind":"pack"})
 pack=req(staff,"POST","/admin/references",{"kind":"pack","code":"qa-four-"+suffix,"name":"Bộ 4 QA","quantity":4,"selling_unit":"bộ","base_unit":"chiếc"})
 finish=req(staff,"POST","/admin/references",{"kind":"definition","code":"qa-finish-"+suffix,"name":"Hoàn thiện QA","value_kind":"enum"})
 red=req(staff,"POST","/admin/references",{"kind":"option","code":"qa-red-"+suffix,"name":"Red","parent_id":finish["id"]})
 pid="qa-fixed-pack-"+suffix;name="Ghế QA bộ cố định "+suffix
 model=req(staff,"POST","/admin/products",{"id":pid,"name":name,"category":"Ghế băng","description":"Synthetic fixed pack fixture","price_vnd":0,"stock":0,"status":"draft","image":"/assets/storefront/21a9cbcb40e42432.webp","variants":[]})
 root="/admin/products/"+pid
 req(staff,"PUT",root+"/fixed-values/"+packdef["id"],{"value":pack["id"],"revision":model["revision"]})
 revision=req(staff,"GET",root+"/dimensions")["revision"]
 revision=req(staff,"PUT",root+"/dimensions",{"revision":revision,"dimensions":[{"definition_id":finish["id"],"role":"finish","values":[red["id"]]}]})["revision"]
 sku="QA-PACK-"+suffix.upper()
 made=req(staff,"POST",root+"/variants/create",{"revision":revision,"selection":{finish["id"]:red["id"]},"sku":sku})
 variant=made["variant_id"];revision=made["revision"]
 req(staff,"PUT",root+"/typed-variants/"+variant,{"revision":revision,"price_vnd":120000,"stock":8,"active":True,"default_variant_id":variant})
 gallery=req(staff,"GET",root+"/gallery")
 req(staff,"PUT",root+"/gallery",{"revision":gallery["revision"],"media":[{"id":"qa-pack-main-"+suffix,"path":"/assets/storefront/21a9cbcb40e42432.webp","alt":"QA pack","primary_image":True}]})
 fresh=next(x for x in req(staff,"GET","/admin/products") if x["id"]==pid)
 req(staff,"PUT",root,{**{k:fresh[k] for k in ("id","name","slug","category","description","price_vnd","stock","image","revision","default_variant_id")},"preserve_variants":True,"status":"published","variants":[]})
 return pid,fresh["slug"],name,variant,sku.lower(),pack["id"]

def expect_checkout_pack_summary(page, width, stage, label, units, composition, total=None):
    """Assert current Pack summary in the actual active checkout state and both mobile modes."""
    import os
    from pathlib import Path
    from playwright.sync_api import expect
    review=stage=='review'
    route,heading={
        'buyer':('/checkout','Thông tin người mua' if width==390 else 'Thông tin người mua và giao hàng'),
        'payment':('/checkout/payment','Thanh toán'),
        'review':('/checkout/review','Kiểm tra và đặt hàng'),
    }[stage]
    expect(page).to_have_url(page.url.split('/#/')[0]+'/#'+route)
    expect(page.get_by_role('heading',name=heading,level=1,exact=True)).to_be_visible()
    summary=page.get_by_role('complementary',name='Tổng đơn hàng' if review else 'Đơn hàng',exact=True)
    expect(summary).to_be_visible()
    pack=f'{units} bộ × {label}'
    details=summary.locator('#checkout-summary-details')
    def content(container):
        expect(container.get_by_text(pack,exact=True)).to_be_visible()
        expect(container.get_by_text(f'1 bộ gồm {composition} chiếc',exact=True)).to_be_visible()
    def screenshot(mode):
        path=os.environ.get('GRIP_SCREENSHOTS')
        if path:
            folder=Path(path);folder.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=folder/f'pack-summary-{stage}-{width}-{mode}.png',full_page=True)
    if width==390 and not review:
        toggle=summary.get_by_role('button',name='Xem chi tiết',exact=True)
        expect(toggle).to_have_attribute('aria-expanded','false')
        expect(details).to_be_hidden()
        compact=summary.locator('.compact-lines')
        expect(compact).to_be_visible()
        content(compact)
        if total:expect(summary.locator('.compact-total')).to_contain_text(total)
        screenshot('compact')
        toggle.click()
        expect(summary.get_by_role('button',name='Thu gọn',exact=True)).to_have_attribute('aria-expanded','true')
        expect(details).to_be_visible()
        content(details.locator('.summary-items'))
        if total:expect(details.locator('.total dd')).to_contain_text(total)
        screenshot('expanded')
        summary.get_by_role('button',name='Thu gọn',exact=True).click()
        expect(toggle).to_have_attribute('aria-expanded','false')
        expect(details).to_be_hidden();content(compact)
    else:
        expect(details).to_be_visible()
        content(details.locator('.summary-items'))
        if total:expect(details.locator('.total dd')).to_contain_text(total)
        screenshot('details')
    return summary

def expect_checkout_pack_receipt(page, label, units, composition, order_id, business):
    """Check the native live receipt rather than demo fallback, and bind exact Order link."""
    import os
    from pathlib import Path
    from playwright.sync_api import expect
    panel=page.get_by_role('region',name='Đặt hàng thành công',exact=True)
    expect(panel).to_be_visible()
    expect(panel.get_by_role('heading',name='Đặt hàng thành công',level=1,exact=True)).to_be_visible()
    expect(page).to_have_url(page.url.split('/#/')[0]+'/#/checkout/success/'+order_id)
    packs=panel.get_by_role('region',name='Quy cách sản phẩm đã đặt',exact=True)
    line=packs.get_by_role('listitem').filter(has_text=f'{units} bộ × {label}').filter(has_text=f'1 bộ gồm {composition} chiếc')
    expect(line).to_be_visible()
    link=panel.get_by_role('link',name='Xem đơn hàng' if business else 'Xem chi tiết đơn hàng',exact=True)
    expect(link).to_have_attribute('href','#/orders/'+order_id)
    path=os.environ.get('GRIP_SCREENSHOTS')
    if path:
        page.screenshot(path=Path(path)/f"pack-receipt-{page.viewport_size['width']}.png",full_page=True)
    return link
