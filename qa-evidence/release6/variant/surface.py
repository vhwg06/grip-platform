"""GRIP release6: user-facing catalog contract discovery, not a scenario PASS.

Run under the isolated QA launcher. Supply QA_LOGIN_PATH and QA_OPERATIONS_PATH
only when known from actual product navigation or QA. Relative, same-origin only.
Uses Playwright synchronously; never reads application source, storage or databases.
"""
import json, os, pathlib, re
from urllib.parse import urljoin, urlsplit
from playwright.sync_api import sync_playwright

def visible_controls(page):
    items = page.locator("a[href],button,label,select,[role=button]")
    out = []
    for i in range(min(items.count(), 240)):
        c = items.nth(i)
        if not c.is_visible(): continue
        label = " ".join((c.get_attribute("aria-label") or c.inner_text()).split())[:100]
        if not label or "@" in label: continue
        if label not in out: out.append(label)
    return out

def on_origin(base, path):
    link = urljoin(base.rstrip("/") + "/", path)
    if urlsplit(link).netloc != urlsplit(base).netloc or urlsplit(link).scheme != urlsplit(base).scheme:
        raise ValueError("Refuse navigation outside the assigned product origin")
    return link

def discover():
    base = os.environ["QA_WEB_URL"]
    staff_email, staff_password = os.environ["QA_STAFF_EMAIL"], os.environ["QA_STAFF_PASSWORD"]
    origins = {urlsplit(base).netloc, urlsplit(os.environ["QA_API_URL"]).netloc}
    observations = {"candidate":"acf89a0fc854db565cd49e562d9ab06cfadf5f53","scope":"surface discovery only","steps":[],"http":[]}
    with sync_playwright() as p:
        args = {"headless":True}
        if os.getenv("CHROMIUM"): args["executable_path"] = os.environ["CHROMIUM"]
        browser = p.chromium.launch(**args)
        page = browser.new_page()
        def record(resp):
            req = resp.request
            u = urlsplit(resp.url)
            if u.netloc not in origins or req.resource_type not in {"fetch","xhr"}: return
            if re.search(r"token|secret|password|verify|callback",u.path,re.I): return
            row = [req.method, u.path, resp.status]
            if row not in observations["http"]: observations["http"].append(row)
        page.on("response", record)
        def snapshot(label):
            observations["steps"].append({"step":label, "path":urlsplit(page.url).path,"controls":visible_controls(page)})
        def visit(path):
            page.goto(on_origin(base,path), wait_until="domcontentloaded")
            page.wait_for_timeout(600)
        try:
            visit("/")
            snapshot("storefront")
            if os.getenv("QA_LOGIN_PATH"):
                visit(os.environ["QA_LOGIN_PATH"])
            else:
                sign_in = page.get_by_role("link",name=re.compile(r"^(Đăng nhập|Sign in|Log in|Login)$",re.I))
                if sign_in.count() and sign_in.first.is_visible():
                    sign_in.first.click()
            snapshot("login entry")
            password = page.locator("input[type=password]:visible")
            email = page.locator("input[type=email]:visible")
            if email.count() == 1 and password.count() == 1:
                email.fill(staff_email)
                password.fill(staff_password)
                submit = page.get_by_role("button",name=re.compile(r"^(Đăng nhập|Sign in|Log in|Login)$",re.I))
                if submit.count() == 1:
                    submit.click()
                    page.wait_for_timeout(700)
                    snapshot("after staff login attempt")
                    if os.getenv("QA_OPERATIONS_PATH"):
                        visit(os.environ["QA_OPERATIONS_PATH"])
                        snapshot("known operations path")
                    else:
                        ops = page.get_by_role("link",name=re.compile(r"^(Quản trị|Quản lý sản phẩm|Admin|Back office|Catalog operations|Dashboard)$",re.I))
                        if ops.count() and ops.first.is_visible():
                            ops.first.click()
                            page.wait_for_timeout(600)
                            snapshot("operations navigation")
        finally:
            browser.close()
            out = pathlib.Path(os.environ.get("QA_WORKDIR",".")) / "qa-variant-surface.json"
            out.write_text(json.dumps(observations, ensure_ascii=False,indent=2))
            print("Surface record only, zero scenario verdicts:", out)
if __name__ == "__main__": discover()
