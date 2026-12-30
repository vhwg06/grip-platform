"""Read-only regression for anonymous legacy/canonical Catalog parity on a stable local fixture."""
import json
import os
import urllib.parse
import urllib.request

base = os.environ["GRIP_TEST_API"].rstrip("/").removesuffix("/api/v1")
parsed = urllib.parse.urlsplit(base)
assert parsed.scheme == "http" and parsed.hostname == "127.0.0.1" and parsed.port
assert not parsed.username and not parsed.password and not parsed.path and not parsed.query and not parsed.fragment

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise AssertionError("Unexpected redirect in local public Catalog regression")

client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

def get(path):
    with client.open(urllib.request.Request(base + "/api/v1" + path, headers={"Accept": "application/json"}), timeout=10) as response:
        assert response.status == 200
        return json.load(response)

def index(rows):
    items = {row["id"]: row for row in rows}
    assert len(items) == len(rows), "Duplicate identity"
    return items

def compare(legacy, canonical):
    model = canonical["model"]
    assert legacy["id"] == model["id"]
    assert legacy["slug"] == model["slug"]
    assert legacy["default_variant_id"] == model["default_variant_id"]
    assert legacy["price_vnd"] == model["price_vnd"]
    assert "stock" not in legacy and "revision" not in legacy
    actual = index(legacy["variants"])
    expected = index(canonical["variants"])
    assert actual.keys() == expected.keys(), "Legacy must contain exactly the canonical sale-ready Variant identities"
    assert legacy["default_variant_id"] in actual
    assert type(legacy["available"]) is bool
    for vid, variant in actual.items():
        assert "stock" not in variant
        assert type(variant["available"]) is bool
        assert variant["price_vnd"] > 0
        for key in ("price_vnd", "sku", "label", "finish", "size", "pack", "pack_details"):
            assert variant.get(key) == expected[vid].get(key), (vid, key)
    assert legacy["available"] == any(variant["available"] for variant in actual.values())

legacy = index(get("/products"))
canonical = get("/catalog/products?page=1&limit=100")
assert not canonical["has_more"] and len(legacy) <= 100, "Run with a bounded stable fixture"
models = index(canonical["items"])
assert legacy.keys() == models.keys(), "Legacy list must contain the same published sale-ready ProductModels"
assert legacy, "Nonempty fixture required for Variant coverage"
warm = index(get("/products"))
assert warm.keys() == legacy.keys()
for pid, listed in legacy.items():
    # Public legacy ID lookup has priority; canonical detail uses the published slug.
    detail = get("/catalog/products/" + urllib.parse.quote(models[pid]["slug"], safe=""))
    compare(listed, detail)
    compare(warm[pid], detail)
    compare(get("/products/" + urllib.parse.quote(pid, safe="")), detail)
print(f"PASS scoped read-only public compatibility parity on {len(legacy)} stable fixture models")
