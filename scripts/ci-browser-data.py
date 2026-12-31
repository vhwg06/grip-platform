"""Provision synthetic browser inputs through the API on the CI runner."""
import http.cookiejar
import json
import os
import sys
import urllib.request
import uuid

API = "http://127.0.0.1:18080/api/v1"


def client():
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
    )


def request(session, path, data=None, headers=None):
    extra = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(
        API + path, json.dumps(data).encode() if data is not None else None, extra
    )
    with session.open(req, timeout=15) as response:
        return json.load(response) if response.status != 204 else None


def staff_accounts():
    staff = client()
    request(staff, "/admin/session", {"token": os.environ["ADMIN_TOKEN"]})
    for label, role in (("STAFF", "admin"), ("SUPPORT", "support")):
        request(staff, "/admin/staff-principals", {
            "email": os.environ[f"QA_{label}_EMAIL"],
            "password": os.environ[f"QA_{label}_PASSWORD"],
            "display_name": f"QA {role}",
            "role": role,
        })


def order_without_email():
    customer = client()
    request(customer, "/auth/login", {
        "email": os.environ["QA_CUSTOMER_EMAIL"], "password": os.environ["QA_CUSTOMER_PASSWORD"],
    })
    options = request(customer, "/checkout/options?zone=HCM")["options"]
    pickup = next(option for option in options if option["method"] == "pickup" and option["slots"])
    items = [{"product_id": "moc", "variant_id": "natural", "quantity": 1}]
    quote = request(customer, "/checkout/quote", {
        "items": items, "zone": "HCM", "option_id": pickup["id"], "slot": pickup["slots"][0],
    })
    placed = request(customer, "/orders", {
        "items": items, "quote_id": quote["id"], "customer_name": "CI buyer",
        "phone": "0900000031", "payment_method": "cod",
    }, {"Idempotency-Key": str(uuid.uuid4())})
    assert placed["customer_email"] is None
    print(json.dumps({"order_id": placed["id"]}))


def editorial():
    staff = client()
    request(staff, "/admin/session", {"token": os.environ["ADMIN_TOKEN"]})
    for slug, title, publish in (
        ("ci-public-article", "Bài viết kiểm thử CI", True),
        ("ci-editorial-draft", "Bản nháp kiểm thử CI", False),
    ):
        doc = request(staff, "/admin/content", {
            "slug": slug, "title": title, "kind": "article", "summary": "Nội dung kiểm thử.",
            "tags": ["Phòng ngủ"], "blocks": [
                {"kind": "heading", "value": "Nội dung kiểm thử"},
                {"kind": "paragraph", "value": "Dữ liệu tổng hợp trên runner GitHub."},
                {"kind": "media", "value": "/assets/storefront/21a9cbcb40e42432.webp",
                 "alt": "Ảnh minh họa"},
            ],
        })
        if publish:
            request(staff, f"/admin/content/{doc['id']}/publish", {"revision": doc["revision"]})


if __name__ == "__main__":
    {"staff": staff_accounts, "order": order_without_email, "editorial": editorial}[sys.argv[1]]()
