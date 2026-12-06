"""Solana DEX Leaderboard backend.

Ranks Solana DEXes by the volume, liquidity and activity of their top pools, using only
the CoinGecko Pro onchain API. The key is read from the environment, used server-side
only, and never sent to the browser, logged or returned.

Snapshot build (every number traces back to a CoinGecko response):
  1. /onchain/networks/solana/dexes                      -> the DEXes the API knows
  2. /onchain/networks/solana/dexes/{dex}/pools?sort=h24_volume_usd_desc, pages 1-2
                                                         -> each DEX's top 40 pools by 24h volume
The liquidity floor is applied in the browser, so every DEX shows volume with and without it.
"""
from __future__ import annotations

import asyncio
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://pro-api.coingecko.com/api/v3/onchain/networks/solana"
TTL = int(os.environ.get("DL_SNAPSHOT_TTL", "240"))   # seconds; raise locally to freeze a snapshot for recording
PAGES = 2                                             # 20 pools per page -> top 40 pools per DEX
FLOORS = (0, 1_000, 10_000, 50_000)


def _load_dotenv() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() == "COINGECKO_API_KEY" and v.strip():
                os.environ.setdefault("COINGECKO_API_KEY", v.strip().strip("'\""))


_load_dotenv()
KEY = os.environ.get("COINGECKO_API_KEY", "").strip()

app = FastAPI(title="Solana DEX Leaderboard", docs_url=None, redoc_url=None)
_cache: dict = {"t": 0.0, "data": None}
_lock = asyncio.Lock()


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


async def _get(client: httpx.AsyncClient, sem: asyncio.Semaphore, path: str, params: dict | None = None):
    async with sem:
        for attempt in range(3):
            r = await client.get(f"{BASE}{path}", params=params, headers={"x-cg-pro-api-key": KEY})
            if r.status_code == 429:
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            if r.status_code in (401, 403):
                raise PermissionError("CoinGecko rejected the API key")
            if r.status_code == 404:
                return {}
            r.raise_for_status()
            return r.json()
    return {}


def pool_row(item: dict) -> dict:
    a = item.get("attributes", {})
    tx, vol, chg = a.get("transactions") or {}, a.get("volume_usd") or {}, a.get("price_change_percentage") or {}
    return {
        "a": a.get("address"), "n": a.get("name"), "r": f(a.get("reserve_in_usd")) or 0.0,
        "v1": f(vol.get("h1")) or 0.0, "v24": f(vol.get("h24")) or 0.0,
        "b1": (tx.get("h1") or {}).get("buys") or 0, "s1": (tx.get("h1") or {}).get("sells") or 0,
        "b24": (tx.get("h24") or {}).get("buys") or 0, "s24": (tx.get("h24") or {}).get("sells") or 0,
        "c24": f(chg.get("h24")), "created": a.get("pool_created_at"),
    }


async def build() -> dict:
    sem = asyncio.Semaphore(10)
    calls = 0
    async with httpx.AsyncClient(timeout=25) as c:
        lst = await _get(c, sem, "/dexes", {"page": 1}); calls += 1
        dexes = [{"id": d["id"], "name": d["attributes"]["name"]} for d in lst.get("data", [])]

        async def one(d: dict, page: int):
            return d["id"], await _get(c, sem, f"/dexes/{d['id']}/pools", {"page": page, "sort": "h24_volume_usd_desc"})

        res = await asyncio.gather(*[one(d, p) for d in dexes for p in range(1, PAGES + 1)])
        calls += len(res)
    pools: dict[str, list] = {d["id"]: [] for d in dexes}
    for did, payload in res:
        pools[did] += [pool_row(i) for i in payload.get("data", [])]
    out = []
    for d in dexes:
        ps = sorted(pools[d["id"]], key=lambda p: -p["v24"])
        if ps and sum(p["v24"] for p in ps) > 0:
            out.append({**d, "pools": ps})
    return {"as_of": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "dexes": out, "floors": FLOORS, "default_floor": 10_000,
            "meta": {"dexes_listed": len(dexes), "calls": calls, "pools_per_dex": PAGES * 20, "ttl_s": TTL}}


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True, "key_configured": bool(KEY), "cached": _cache["data"] is not None}


@app.get("/api/snapshot")
async def snapshot() -> JSONResponse:
    if not KEY:
        return JSONResponse({"error": "key_not_configured", "message": "COINGECKO_API_KEY is not set on the server."}, status_code=503)
    if _cache["data"] and time.time() - _cache["t"] < TTL:
        return JSONResponse(_cache["data"], headers={"cache-control": f"public, s-maxage={TTL}, stale-while-revalidate=60"})
    async with _lock:
        if _cache["data"] and time.time() - _cache["t"] < TTL:
            return JSONResponse(_cache["data"])
        try:
            _cache["data"], _cache["t"] = await build(), time.time()
        except PermissionError as e:
            return JSONResponse({"error": "upstream_auth", "message": str(e)}, status_code=502)
        except Exception as e:
            if _cache["data"]:
                return JSONResponse(_cache["data"])
            return JSONResponse({"error": "upstream", "message": f"CoinGecko request failed ({type(e).__name__})."}, status_code=502)
    return JSONResponse(_cache["data"], headers={"cache-control": f"public, s-maxage={TTL}, stale-while-revalidate=60"})


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(ROOT / "static" / "index.html")


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
