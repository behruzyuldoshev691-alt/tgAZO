"""FastAPI server exposing auth, chats and transfer endpoints."""
from __future__ import annotations

import asyncio

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import telegram_service as tg
from config import settings

app = FastAPI(title="Telegram A'zo Ko'chirish API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------
class SendCodeReq(BaseModel):
    phone: str


class VerifyCodeReq(BaseModel):
    phone: str
    code: str
    phone_code_hash: str


class Verify2FAReq(BaseModel):
    phone: str
    password: str


class LogoutReq(BaseModel):
    session_id: str


class StartTransferReq(BaseModel):
    session_id: str
    source_id: int
    target_id: int
    delay: int = settings.DEFAULT_DELAY
    limit: int = settings.DEFAULT_LIMIT
    skip_bots: bool = True
    skip_deleted: bool = True
    source_type: str = "chat"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _guard(coro_result_error: Exception) -> HTTPException:
    return HTTPException(status_code=400, detail=str(coro_result_error))


# ---------------------------------------------------------------------------
# Auth endpoints
# ---------------------------------------------------------------------------
@app.post("/api/auth/send-code")
async def send_code(req: SendCodeReq):
    try:
        return await tg.send_code(req.phone)
    except Exception as e:  # noqa: BLE001
        raise _guard(e)


@app.post("/api/auth/verify-code")
async def verify_code(req: VerifyCodeReq):
    try:
        return await tg.verify_code(req.phone, req.code, req.phone_code_hash)
    except Exception as e:  # noqa: BLE001
        raise _guard(e)


@app.post("/api/auth/verify-2fa")
async def verify_2fa(req: Verify2FAReq):
    try:
        return await tg.verify_2fa(req.phone, req.password)
    except Exception as e:  # noqa: BLE001
        raise _guard(e)


@app.post("/api/auth/logout")
async def logout(req: LogoutReq):
    try:
        return await tg.logout(req.session_id)
    except Exception as e:  # noqa: BLE001
        raise _guard(e)


# ---------------------------------------------------------------------------
# Chats endpoint
# ---------------------------------------------------------------------------
@app.get("/api/chats")
async def chats(session_id: str):
    try:
        return {"chats": await tg.list_chats(session_id)}
    except Exception as e:  # noqa: BLE001
        raise _guard(e)


@app.get("/api/contacts/count")
async def contacts_count(session_id: str):
    try:
        return {"count": await tg.contacts_count(session_id)}
    except Exception as e:  # noqa: BLE001
        raise _guard(e)


# ---------------------------------------------------------------------------
# Transfer endpoints
# ---------------------------------------------------------------------------
@app.post("/api/transfer/start")
async def transfer_start(req: StartTransferReq):
    if req.source_type != "contacts" and req.source_id == req.target_id:
        raise HTTPException(status_code=400, detail="Manba va maqsad bir xil bo'lishi mumkin emas.")
    try:
        await tg.manager.start(
            session_id=req.session_id,
            source_id=req.source_id,
            target_id=req.target_id,
            delay=req.delay,
            limit=req.limit,
            skip_bots=req.skip_bots,
            skip_deleted=req.skip_deleted,
            source_type=req.source_type,
        )
        return {"success": True}
    except Exception as e:  # noqa: BLE001
        raise _guard(e)


@app.get("/api/transfer/status")
async def transfer_status():
    return tg.manager.state.snapshot()


@app.post("/api/transfer/stop")
async def transfer_stop():
    tg.manager.stop()
    return {"success": True}


@app.post("/api/transfer/resume")
async def transfer_resume():
    try:
        await tg.manager.resume()
        return {"success": True}
    except Exception as e:  # noqa: BLE001
        raise _guard(e)


@app.websocket("/ws/transfer")
async def ws_transfer(ws: WebSocket):
    await ws.accept()
    queue = tg.manager.subscribe()
    try:
        # Send the current snapshot immediately on connect.
        await ws.send_json(tg.manager.state.snapshot())
        while True:
            try:
                snap = await asyncio.wait_for(queue.get(), timeout=15)
                await ws.send_json(snap)
            except asyncio.TimeoutError:
                # Keep-alive ping so proxies don't drop the connection.
                await ws.send_json({"keepalive": True})
    except WebSocketDisconnect:
        pass
    finally:
        tg.manager.unsubscribe(queue)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
