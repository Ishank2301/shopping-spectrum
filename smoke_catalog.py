"""Check deployment identity, CORS and stale product selections."""
import json
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError

site = sys.argv[1].rstrip("/")
origin = "https://ishank2301.github.io"


def fetch(path, payload=None):
    req = Request(site + "/api/" + path, headers={"Content-Type":"application/json", "Origin":origin},
                  data=None if payload is None else json.dumps(payload).encode())
    with urlopen(req, timeout=60) as r:
        assert r.headers.get("Access-Control-Allow-Origin") == origin
        return json.load(r)


catalog = fetch("catalog")
item = catalog["products"][0]["id"]
data = dict(days=30, orders=3, spend=80, product=item, release=catalog["release"])
assert data["release"] and fetch("analyse", data)["release"] == data["release"]
for payload, expected in [(dict(data, release="0"*64), 409), (dict(data, product=10000000), 404)]:
    try:
        fetch("analyse", payload)
    except HTTPError as exc:
        assert exc.code == expected
    else:
        raise AssertionError("stale selection accepted")
