"""SF-04 Cart UX: real local API, deterministic delayed/failing browser request.
Only the transport delay/failure is controlled; successful requests reach the actual API.
"""
import asyncio, os
from pathlib import Path
from playwright.async_api import async_playwright,expect
url=(os.environ.get("GRIP_URL") or os.environ["QA_WEB_URL"]).rstrip("/")
assert url.startswith(("http://127.0.0.1:","http://localhost:"))
screens=Path(os.environ.get("GRIP_SCREENSHOTS",os.getcwd()));screens.mkdir(parents=True,exist_ok=True)
key="grip.commerce.v1"
async def cart(page):
    return await page.evaluate("(key)=>JSON.parse(localStorage.getItem(key)||'{\"cart\":[]}').cart",key)
async def wait_cart(page,expected):
    await page.wait_for_function("""({key,expected})=>{const actual=JSON.parse(localStorage.getItem(key)||'{"cart":[]}').cart;return actual.length===expected.length&&expected.every(([id,qty])=>actual.some(x=>x.id==='moc'&&x.variantId===id&&x.quantity===qty))}""",arg={"key":key,"expected":expected})
    await asyncio.sleep(.2)
    assert sorted((x["variantId"],x["quantity"]) for x in await cart(page))==sorted(map(tuple,expected))
async def sku(page,label,qty):
    await page.locator("fieldset").get_by_text(label,exact=True).click()
    await expect(page.get_by_role("radio",name=label,exact=True)).to_be_checked()
    await page.locator('#purchase-quantity').fill(str(qty))
    await expect(page.get_by_role("button",name="Thêm vào giỏ",exact=True)).to_be_enabled()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(headless=True,executable_path=os.getenv("CHROMIUM"),args=["--no-sandbox"])
        for width in (390,1440):
            for mode in ("success","retry","discard"):
                page=await b.new_page(viewport={"width":width,"height":900});errors=[];responses=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("response",lambda r:responses.append(r.status) if "/catalog/products/moc/resolve" in r.url else None)
                entered=asyncio.Event();release=asyncio.Event()
                async def hold(route):
                    entered.set();await release.wait()
                    if mode=="success":await route.continue_()
                    else:await route.abort("failed")
                try:
                    await page.goto(url+"/#/products/moc")
                    await expect(page.get_by_role("heading",name="Ghế băng Mộc",level=1)).to_be_visible()
                    await sku(page,"Gỗ tự nhiên",1)
                    await page.get_by_role("button",name="Thêm vào giỏ",exact=True).click()
                    await wait_cart(page,[("natural",1)])
                    await sku(page,"Gỗ tối",2)
                    await page.route("**/api/v1/catalog/products/moc/resolve",hold,times=1)
                    await page.get_by_role("button",name="Thêm vào giỏ",exact=True).click()
                    await asyncio.wait_for(entered.wait(),timeout=5)
                    await page.locator("header a.cart").click()
                    panel=page.get_by_role("region",name="Yêu cầu thêm vào giỏ")
                    await expect(panel.get_by_role("status").filter(has_text="Đang thêm vào giỏ")).to_be_visible()
                    await expect(panel.get_by_text("Gỗ tối · Số lượng: 2",exact=False)).to_be_visible()
                    await expect(page.get_by_role("button",name="Tiếp tục")).to_be_disabled()
                    await wait_cart(page,[("natural",1)])
                    await page.screenshot(path=screens/f"pending-{width}-{mode}.png",full_page=True)
                    # A direct route must not bypass the unresolved cart operation.
                    await page.evaluate("location.hash='/checkout'")
                    await expect(page.get_by_role("heading",name="Giỏ hàng chưa được xác nhận đầy đủ")).to_be_visible()
                    await expect(page.get_by_role("button",name="Tiếp tục thanh toán")).to_have_count(0)
                    release.set()
                    if mode!="success":
                        await expect(panel.get_by_role("alert").filter(has_text="Không thể thêm vào giỏ")).to_be_visible()
                        await wait_cart(page,[("natural",1)])
                        await page.screenshot(path=screens/f"failed-{width}-{mode}.png",full_page=True)
                        if mode=="retry":
                            await panel.get_by_role("button",name="Thử lại",exact=True).click()
                        else:
                            await panel.get_by_role("button",name="Bỏ yêu cầu",exact=True).click()
                    expected=[("natural",1)] if mode=="discard" else [("natural",1),("dark",2)]
                    await wait_cart(page,expected)
                    await expect(panel).to_have_count(0)
                    await expect(page.get_by_role("button",name="Tiếp tục thanh toán")).to_be_visible()
                    await page.evaluate("location.hash='/cart'")
                    await expect(page.get_by_role("button",name="Tiếp tục")).to_be_enabled()
                    await wait_cart(page,expected)
                    await expect(page.get_by_role("link",name="Thoát",exact=True)).to_be_visible()
                    await expect(page.locator("header a.cart")).to_have_count(0)
                    assert 200 in responses and not errors,errors
                    assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    await page.screenshot(path=screens/f"resolved-{width}-{mode}.png",full_page=True)
                    print(f"PASS SF-04 Commerce {width}px {mode}: {expected}; direct checkout blocked while unresolved",flush=True)
                finally:
                    release.set();await page.close()
        await b.close()
asyncio.run(main())
