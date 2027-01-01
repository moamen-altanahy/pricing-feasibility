"""The payload behind the nine-section status page at /status.

The page (ops/status.html) shows nine production items and refuses to draw a section without a
number or a link behind it. This module answers the one request that page makes: the CI record,
the checks this request just ran, and the axes recorded in docs/axes.json.

Every number comes from a runner's own output. A missing input stays absent, never guessed.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

from fastapi.responses import JSONResponse

_ROOT = Path(__file__).resolve().parent.parent
_CACHE = {"at": 0.0, "data": None, "source": "baked"}
_CACHE_SECONDS = 60


def _read_json(path: str, default):
    try:
        return json.loads((_ROOT / path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - a missing or broken file leaves the section pending
        return default


def _numbers_url() -> str | None:
    """CI commits its numbers to the repo; the raw file is the freshest copy without a deploy."""
    sections = _read_json("status-sections.json", {})
    if isinstance(sections, dict):
        url = sections.get("numbersUrl")
        if isinstance(url, str) and url.startswith("http"):
            return url
    return None


def _numbers():
    """Return (status record, where it came from). The baked copy is the fallback, never a guess."""
    now = time.time()
    if _CACHE["data"] is not None and now - _CACHE["at"] < _CACHE_SECONDS:
        return _CACHE["data"], _CACHE["source"]
    url = _numbers_url()
    if url:
        try:
            with urllib.request.urlopen(url, timeout=2) as fh:
                data = json.loads(fh.read().decode("utf-8"))
            if isinstance(data, dict) and isinstance(data.get("ci"), dict):
                data = data["ci"]
            _CACHE.update({"at": now, "data": data, "source": "live"})
            return data, "live"
        except Exception:  # noqa: BLE001 - offline or slow: the baked copy still answers
            pass
    data = _read_json("status.json", {"generated": False})
    if isinstance(data, dict) and isinstance(data.get("ci"), dict):
        data = data["ci"]
    _CACHE.update({"at": now, "data": data, "source": "baked"})
    return data, "baked"


def _commit() -> str | None:
    return (os.environ.get("VERCEL_GIT_COMMIT_SHA") or os.environ.get("GIT_COMMIT")
            or _read_json("status.json", {}).get("commit") or None)


def install(app, db_check=None, app_name: str = "pricing-feasibility") -> None:
    """Register /api/status. The page route stays with ops/kit_fastapi.py, which serves ops/status.html."""

    @app.get("/api/status", include_in_schema=False)
    def api_status():
        started = time.perf_counter()
        live = {
            "checkedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "status": "ok",
            "checks": {},
            "commit": _commit(),
        }
        if db_check is not None:
            try:
                db_check()
                live["checks"]["db"] = {"ok": True,
                                        "ms": round((time.perf_counter() - started) * 1000, 1)}
            except Exception as exc:  # noqa: BLE001 - the failing step is the useful part
                live["status"] = "degraded"
                live["checks"]["db"] = {"ok": False, "error": str(exc)[:200]}
        ci, source = _numbers()
        # the page prints the numbers as they are, so round here: 77.67695099818512 reads badly
        if isinstance(ci, dict):
            for group in ("coverage", "load"):
                block = ci.get(group)
                if isinstance(block, dict):
                    ci[group] = {k: (round(v, 1) if isinstance(v, float) else v) for k, v in block.items()}
        payload = {
            "app": app_name,
            "build": {"commit": _commit()},
            "ci": ci,
            "numbersSource": source,
            "live": live,
            "axes": _read_json("docs/axes.json", {}),
            "whatsNew": (ci or {}).get("whatsNew", [])[:12] if isinstance(ci, dict) else [],
        }
        return JSONResponse(payload, headers={"Cache-Control": "no-store",
                                              "Access-Control-Allow-Origin": "*"})
