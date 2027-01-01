"""Read-only, API-token-protected operations dashboard."""
from __future__ import annotations

import hmac
import json
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from core.persistence import engine, ping
from core.cache import Cache

load_dotenv()
_bearer = HTTPBearer(auto_error=False)
_summary_cache = Cache()

_DASHBOARD_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Telegram Bot Operations</title>
<style>
body{font:15px system-ui;margin:0;background:#101318;color:#edf2f7}main{max-width:980px;margin:48px auto;padding:24px}
h1{font-size:25px}input,button{padding:11px;border-radius:8px;border:1px solid #394352;background:#171d26;color:#fff}
button{cursor:pointer}section{margin:18px 0;padding:18px;border:1px solid #303947;border-radius:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}
.metric{font-size:28px;font-weight:700}.muted{color:#a7b2c2}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style></head><body><main>
<h1>Telegram Bot · Operations</h1>
<p class="muted">Read-only dashboard. Enter the API token; it is kept only in this browser tab.</p>
<section><input id="token" type="password" autocomplete="off" placeholder="Dashboard API token" style="width:min(420px,70%)">
<button id="load">Connect</button><p id="status" class="muted">Not connected</p></section>
<section><div class="grid" id="metrics"></div></section>
<section><h2>Recent audit events</h2><pre id="audit" class="muted">No data loaded.</pre></section>
</main><script>
const $=id=>document.getElementById(id);
$("load").addEventListener("click",async()=>{
 const token=$("token").value; $("status").textContent="Loading...";
 try{
  const r=await fetch("/api/summary",{headers:{Authorization:"Bearer "+token}});
  if(!r.ok) throw new Error(r.status===401?"Invalid token":"Request failed: "+r.status);
  const d=await r.json();
  $("metrics").replaceChildren();
  for(const [k,v] of Object.entries(d.metrics)){
   const box=document.createElement("div"); box.className="section";
   const n=document.createElement("div"); n.className="metric"; n.textContent=String(v);
   const l=document.createElement("div"); l.className="muted"; l.textContent=k;
   box.append(n,l); $("metrics").append(box);
  }
  $("audit").textContent=d.recent_audit.map(x=>`${x.created_at} · ${x.chat_id} · ${x.actor_id} · ${x.action} · ${x.outcome}`).join("\n")||"No audit events.";
  $("status").textContent="Connected";
 }catch(e){$("status").textContent=e.message}
});
</script></body></html>"""


def _require_token(credentials: HTTPAuthorizationCredentials | None = Security(_bearer)) -> None:
    expected = os.getenv("DASHBOARD_API_TOKEN", "")
    if len(expected) < 32 or credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not hmac.compare_digest(credentials.credentials, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema upgrades are an explicit Alembic deployment step; never mutate
    # production schemas implicitly during ASGI startup.
    ping()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Telegram Bot Dashboard API",
        version="2.0.0",
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
            "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
        )
        return response

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard() -> str:
        return _DASHBOARD_HTML

    @app.get("/health")
    def health() -> dict[str, str]:
        try:
            ping()
            return {"status": "ok"}
        except SQLAlchemyError as exc:
            raise HTTPException(status_code=503, detail="Database unavailable") from exc

    @app.get("/api/summary", dependencies=[Depends(_require_token)])
    def summary() -> dict:
        cached = _summary_cache.get("dashboard:summary:v1")
        if cached:
            return json.loads(cached)
        try:
            with engine.connect() as connection:
                metrics = {}
                for key, query in {
                    "configured_groups": "SELECT COUNT(*) FROM group_settings",
                    "members_with_xp": "SELECT COUNT(*) FROM user_xp",
                    "wallets": "SELECT COUNT(*) FROM wallets",
                    "audit_events": "SELECT COUNT(*) FROM audit_events",
                }.items():
                    metrics[key] = int(connection.execute(text(query)).scalar_one_or_none() or 0)
                recent = connection.execute(text(
                    """SELECT chat_id, actor_id, action, outcome, created_at
                       FROM audit_events ORDER BY id DESC LIMIT 20"""
                )).mappings().all()
            payload = {"metrics": metrics, "recent_audit": [dict(row) for row in recent]}
            _summary_cache.set("dashboard:summary:v1", json.dumps(payload, default=str), ttl=15)
            return payload
        except SQLAlchemyError as exc:
            raise HTTPException(status_code=503, detail="Dashboard data unavailable") from exc

    return app


app = create_app()
