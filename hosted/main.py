"""Serve a private, read-only SQLite catalog and fitted retail model."""
import math
import hashlib
from functools import lru_cache
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
DB = (ROOT / "retail.sqlite").as_uri() + "?mode=ro&immutable=1"
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=["https://ishank2301.github.io"],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


@lru_cache(maxsize=1)
def release_id(uri):
    from urllib.parse import urlsplit
    from urllib.request import url2pathname
    with Path(url2pathname(urlsplit(uri).path)).open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def query(sql, params=()):
    with closing(sqlite3.connect(DB, uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute(sql, params)]


@app.get("/")
def index():
    return FileResponse(ROOT / "index.html")


@app.get("/style.css")
def css():
    return FileResponse(ROOT / "style.css")


@app.get("/app.js")
def js():
    return FileResponse(ROOT / "app.js")


@app.get("/api/health")
def health():
    counts = query("""SELECT (SELECT COUNT(*) FROM product) AS products,
                      (SELECT COUNT(*) FROM segment) AS segments,
                      (SELECT COUNT(*) FROM pairings) AS matches,
                      (SELECT COUNT(*) FROM scaler) AS dimensions""")[0]
    if not counts["segments"] or not counts["products"] or counts["dimensions"] != 3:
        raise HTTPException(503, "Incomplete model")
    return {"status": "ok", "database": "sqlite", **counts}


@app.get("/api/catalog")
def catalog():
    return {"release": release_id(DB), **query("SELECT * FROM summary")[0],
            "products": query("SELECT id,name FROM product ORDER BY name")}


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    days: int = Field(ge=0, le=36500)
    orders: int = Field(ge=1, le=100000)
    spend: float = Field(ge=0, le=100000000)
    release: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    product: int = Field(ge=0, le=10000000)


@app.post("/api/analyse")
def analyse(profile: Profile):
    if profile.release and profile.release != release_id(DB):
        raise HTTPException(409, "Catalog changed. Refresh before comparing.")
    matches = query("""SELECT p.name, m.score FROM pairings m JOIN product p ON p.id=m.peer
                       WHERE m.product=? ORDER BY m.score DESC, p.name""", (profile.product,))
    if not matches and not query("SELECT 1 FROM product WHERE id=?", (profile.product,)):
        raise HTTPException(404, "Unknown product")
    stats = query("SELECT mean,scale FROM scaler ORDER BY position")
    vector = [(math.log1p(x) - row["mean"]) / row["scale"] for x, row in
              zip((profile.days, profile.orders, profile.spend), stats, strict=True)]
    centres = query("SELECT * FROM segment")
    distance, name = min((math.dist(vector, [c["recency"], c["frequency"], c["monetary"]]), c["name"])
                         for c in centres)
    return {"release": release_id(DB), "segment": name, "distance": distance, "matches": matches}
