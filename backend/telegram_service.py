"""Telethon-based service: authentication, chat listing and member transfer."""
from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from telethon import TelegramClient, functions
from telethon.errors import (
    ChatAdminRequiredError,
    FloodWaitError,
    PeerFloodError,
    SessionPasswordNeededError,
    UserAlreadyParticipantError,
    UserChannelsTooMuchError,
    UserNotMutualContactError,
    UserPrivacyRestrictedError,
)
from telethon.sessions import StringSession
from telethon.tl.types import (
    Channel,
    Chat,
    User,
)

from config import settings

# Title used for the private channel where the login session is backed up.
SESSION_CHANNEL_TITLE = "TGazo • Session 🔐"


def _sanitize(phone: str) -> str:
    """Turn a phone number into a safe key for the pending-login map."""
    return re.sub(r"[^0-9]", "", phone)


# ---------------------------------------------------------------------------
# Client registry
# ---------------------------------------------------------------------------
# Clients mid-login keyed by sanitized phone, and authorised clients keyed by
# their StringSession value. Sessions are NOT stored on disk: the session
# string is returned to the client and also backed up in a private channel,
# so the backend stays stateless and survives restarts / ephemeral hosting.
_pending: dict[str, TelegramClient] = {}
_clients: dict[str, TelegramClient] = {}


async def _new_client(session_str: str = "") -> TelegramClient:
    settings.validate()
    client = TelegramClient(
        StringSession(session_str),
        settings.API_ID,
        settings.API_HASH,
    )
    await client.connect()
    return client


def get_client(session_id: str) -> Optional[TelegramClient]:
    return _clients.get(session_id)


async def ensure_client(session_id: str) -> Optional[TelegramClient]:
    """Return a connected, authorised client for the given session string.

    Rebuilds the client from the StringSession on demand, so a logged-in user
    is never dropped after a server restart (no disk state required).
    """
    if not session_id:
        return None

    client = _clients.get(session_id)
    if client is not None:
        if not client.is_connected():
            await client.connect()
        return client

    try:
        client = await _new_client(session_id)
    except ValueError:
        # Malformed session string.
        return None

    if await client.is_user_authorized():
        _clients[session_id] = client
        return client

    await client.disconnect()
    return None


async def _save_session_to_channel(client: TelegramClient, session_str: str) -> dict[str, Any]:
    """Create (or reuse) a private channel and store the session string in it."""
    target = None
    async for dialog in client.iter_dialogs():
        if dialog.is_channel and dialog.name == SESSION_CHANNEL_TITLE:
            target = dialog.entity
            break

    if target is None:
        result = await client(
            functions.channels.CreateChannelRequest(
                title=SESSION_CHANNEL_TITLE,
                about="TGazo ilovasi sessiyasi shu yerda saqlanadi. "
                "Bu kanalni o'chirmang va sessiyani hech kimga bermang.",
                megagroup=False,
            )
        )
        target = result.chats[0]

    await client.send_message(
        target,
        "🔐 <b>TGazo session string</b>\n\n"
        "Bu maxfiy ma'lumot — hech kimga bermang.\n\n"
        f"<code>{session_str}</code>",
        parse_mode="html",
    )
    return {"title": SESSION_CHANNEL_TITLE}


async def _finish_login(name: str, client: TelegramClient) -> dict[str, Any]:
    """Persist a freshly authorised client and back up its session."""
    session_str = client.session.save()
    _clients[session_str] = client
    _pending.pop(name, None)

    channel = None
    try:
        channel = await _save_session_to_channel(client, session_str)
    except Exception:  # noqa: BLE001 - backup is best-effort, never block login
        channel = None

    return {
        "success": True,
        "needs_2fa": False,
        "session_id": session_str,
        "channel": channel,
    }


# ---------------------------------------------------------------------------
# Authentication flow
# ---------------------------------------------------------------------------
async def send_code(phone: str) -> dict[str, Any]:
    name = _sanitize(phone)
    client = await _new_client("")
    sent = await client.send_code_request(phone)
    _pending[name] = client
    return {
        "already_authorized": False,
        "phone_code_hash": sent.phone_code_hash,
    }


async def verify_code(phone: str, code: str, phone_code_hash: str) -> dict[str, Any]:
    name = _sanitize(phone)
    client = _pending.get(name)
    if client is None:
        raise RuntimeError("No pending login for this phone. Request a code first.")

    try:
        await client.sign_in(phone=phone, code=code, phone_code_hash=phone_code_hash)
    except SessionPasswordNeededError:
        return {"success": False, "needs_2fa": True}

    return await _finish_login(name, client)


async def verify_2fa(phone: str, password: str) -> dict[str, Any]:
    name = _sanitize(phone)
    client = _pending.get(name)
    if client is None:
        raise RuntimeError("No pending login for this phone. Request a code first.")

    await client.sign_in(password=password)
    return await _finish_login(name, client)


async def logout(session_id: str) -> dict[str, Any]:
    client = _clients.pop(session_id, None)
    if client is None:
        client = await ensure_client(session_id)
    if client is not None:
        try:
            await client.log_out()
        except Exception:  # noqa: BLE001
            pass
    return {"success": True}


# ---------------------------------------------------------------------------
# Chat listing
# ---------------------------------------------------------------------------
def _chat_type(entity: Any) -> str:
    if isinstance(entity, Chat):
        return "group"
    if isinstance(entity, Channel):
        if entity.broadcast:
            return "channel"
        return "supergroup"
    return "unknown"


async def list_chats(session_id: str) -> list[dict[str, Any]]:
    client = await ensure_client(session_id)
    if client is None:
        raise RuntimeError("Not authenticated.")

    chats: list[dict[str, Any]] = []
    async for dialog in client.iter_dialogs():
        if not (dialog.is_group or dialog.is_channel):
            continue
        entity = dialog.entity
        members = getattr(entity, "participants_count", None)
        chats.append(
            {
                "id": dialog.id,
                "title": dialog.name or "(no title)",
                "type": _chat_type(entity),
                "members": members,
                "is_admin": bool(getattr(getattr(entity, "admin_rights", None), "add_admins", None) is not None
                                  or getattr(entity, "creator", False)),
                "username": getattr(entity, "username", None),
            }
        )
    return chats


async def get_contacts(client: TelegramClient) -> list[User]:
    """Return the account's saved contacts as User objects."""
    result = await client(functions.contacts.GetContactsRequest(hash=0))
    users = getattr(result, "users", [])
    return [u for u in users if isinstance(u, User)]


async def contacts_count(session_id: str) -> int:
    client = await ensure_client(session_id)
    if client is None:
        raise RuntimeError("Not authenticated.")
    return len(await get_contacts(client))


# ---------------------------------------------------------------------------
# Transfer engine
# ---------------------------------------------------------------------------
@dataclass
class TransferState:
    running: bool = False
    finished: bool = False
    stopped: bool = False
    can_resume: bool = False
    total: int = 0
    added: int = 0
    failed: int = 0
    skipped: int = 0
    processed: int = 0
    logs: list[dict[str, Any]] = field(default_factory=list)
    error: Optional[str] = None

    def snapshot(self) -> dict[str, Any]:
        remaining = max(self.total - self.processed, 0)
        percent = round(self.processed / self.total * 100, 1) if self.total else 0
        return {
            "running": self.running,
            "finished": self.finished,
            "stopped": self.stopped,
            "can_resume": self.can_resume,
            "total": self.total,
            "added": self.added,
            "failed": self.failed,
            "skipped": self.skipped,
            "processed": self.processed,
            "remaining": remaining,
            "percent": percent,
            "error": self.error,
            "logs": self.logs[-100:],
        }


class TransferManager:
    """Holds a single active transfer and streams progress to listeners."""

    def __init__(self) -> None:
        self.state = TransferState()
        self._task: Optional[asyncio.Task] = None
        self._listeners: set[asyncio.Queue] = set()
        # Resume bookkeeping
        self._client: Optional[TelegramClient] = None
        self._target_entity: Any = None
        self._candidates: list[User] = []
        self._cursor: int = 0
        self._config: dict[str, Any] = {}

    # -- listener plumbing for WebSocket --------------------------------
    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._listeners.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._listeners.discard(q)

    def _emit(self) -> None:
        snap = self.state.snapshot()
        for q in list(self._listeners):
            q.put_nowait(snap)

    def _log(self, status: str, message: str) -> None:
        self.state.logs.append(
            {"status": status, "message": message, "ts": time.time()}
        )
        self._emit()

    # -- control --------------------------------------------------------
    async def start(
        self,
        session_id: str,
        source_id: int,
        target_id: int,
        delay: int,
        limit: int,
        skip_bots: bool = True,
        skip_deleted: bool = True,
        source_type: str = "chat",
    ) -> None:
        if self.state.running:
            raise RuntimeError("A transfer is already running.")
        client = await ensure_client(session_id)
        if client is None:
            raise RuntimeError("Not authenticated.")

        self._client = client
        self._config = {
            "source_id": source_id,
            "target_id": target_id,
            "delay": delay,
            "limit": limit,
            "skip_bots": skip_bots,
            "skip_deleted": skip_deleted,
            "source_type": source_type,
        }
        self._candidates = []
        self._cursor = 0
        self._target_entity = None
        self.state = TransferState(running=True)
        self._emit()
        self._task = asyncio.create_task(self._run_fresh())

    async def resume(self) -> None:
        if self.state.running:
            raise RuntimeError("A transfer is already running.")
        if not self.state.can_resume or self._client is None:
            raise RuntimeError("Davom ettirish uchun to'xtatilgan jarayon yo'q.")

        self.state.running = True
        self.state.stopped = False
        self.state.finished = False
        self.state.can_resume = False
        self.state.error = None
        self._log("info", "Jarayon davom ettirilmoqda...")
        self._task = asyncio.create_task(self._process_loop())

    def stop(self) -> None:
        if not self.state.running:
            return
        self.state.stopped = True
        self._log("info", "To'xtatish so'raldi...")

    # -- workers --------------------------------------------------------
    async def _run_fresh(self) -> None:
        """Read members from the source, then start processing from the top."""
        cfg = self._config
        try:
            self._target_entity = await self._resolve_entity(cfg["target_id"])

            if cfg.get("source_type") == "contacts":
                self._log("info", "Kontaktlar o'qilmoqda...")
                participants = await get_contacts(self._client)
            else:
                source = await self._resolve_entity(cfg["source_id"])
                self._log("info", "A'zolar manbadan o'qilmoqda...")
                try:
                    participants = await self._client.get_participants(source)
                except ChatAdminRequiredError:
                    self.state.error = "Manba a'zolarini o'qish uchun admin huquqi kerak."
                    self._log("error", self.state.error)
                    self._finalize()
                    return

            candidates: list[User] = []
            for user in participants:
                if not isinstance(user, User):
                    continue
                if cfg["skip_bots"] and user.bot:
                    continue
                if cfg["skip_deleted"] and user.deleted:
                    continue
                if user.is_self:
                    continue
                candidates.append(user)

            if cfg["limit"] and cfg["limit"] > 0:
                candidates = candidates[: cfg["limit"]]

            self._candidates = candidates
            self._cursor = 0
            self.state.total = len(candidates)
            self._log("info", f"{self.state.total} ta a'zo ko'chiriladi.")
        except Exception as e:  # noqa: BLE001
            self.state.error = f"{type(e).__name__}: {e}"
            self._log("error", f"Kutilmagan xatolik: {self.state.error}")
            self._finalize()
            return

        await self._process_loop()

    async def _resolve_entity(self, peer_id: int) -> Any:
        """Resolve a chat/channel entity, falling back to the dialog list.

        After a session is restored from disk the in-memory access-hash cache
        is empty, so ``get_entity`` by numeric id can fail. Iterating dialogs
        re-populates the cache and reliably finds any chat the user belongs to.
        """
        try:
            return await self._client.get_entity(peer_id)
        except Exception:  # noqa: BLE001
            async for dialog in self._client.iter_dialogs():
                if dialog.id == peer_id:
                    return dialog.entity
            raise RuntimeError(
                f"Chat topilmadi (id={peer_id}). Iltimos, ro'yxatni yangilang."
            )

    async def _process_loop(self) -> None:
        """Process candidates starting from the current cursor position."""
        client = self._client
        target = self._target_entity
        delay = self._config["delay"]
        try:
            while self._cursor < len(self._candidates):
                if self.state.stopped:
                    self._log("info", "Jarayon foydalanuvchi tomonidan to'xtatildi.")
                    break

                user = self._candidates[self._cursor]
                name = self._display_name(user)
                fatal = False
                advance = True

                try:
                    await self._add_user(client, target, user)
                    self.state.added += 1
                    self._log("success", f"✅ {name} qo'shildi")
                except UserPrivacyRestrictedError:
                    self.state.skipped += 1
                    self._log("warn", f"⚠️ {name}: privacy sozlamalari ruxsat bermadi")
                except UserAlreadyParticipantError:
                    self.state.skipped += 1
                    self._log("warn", f"⚠️ {name}: allaqachon a'zo")
                except UserNotMutualContactError:
                    self.state.skipped += 1
                    self._log("warn", f"⚠️ {name}: o'zaro kontakt emas")
                except UserChannelsTooMuchError:
                    self.state.skipped += 1
                    self._log("warn", f"⚠️ {name}: juda ko'p kanalda")
                except PeerFloodError:
                    self.state.error = (
                        "Telegram spam himoyasi ishga tushdi (PeerFlood). "
                        "Akkaunt xavfsizligi uchun jarayon to'xtatildi."
                    )
                    self._log("error", self.state.error)
                    fatal = True
                except FloodWaitError as e:
                    self._log("warn", f"⏳ FloodWait: {e.seconds}s kutilmoqda...")
                    await self._interruptible_sleep(e.seconds)
                    if self.state.stopped:
                        # Don't advance: retry this same user on resume.
                        advance = False
                    else:
                        try:
                            await self._add_user(client, target, user)
                            self.state.added += 1
                            self._log("success", f"✅ {name} qo'shildi (qayta urinish)")
                        except Exception as e2:  # noqa: BLE001
                            self.state.failed += 1
                            self._log("error", f"❌ {name}: {e2}")
                except Exception as e:  # noqa: BLE001
                    self.state.failed += 1
                    self._log("error", f"❌ {name}: {e}")

                if not advance:
                    # Stopped during a FloodWait wait; leave cursor in place.
                    break

                self._cursor += 1
                self.state.processed += 1
                self._emit()

                if fatal:
                    break

                if not self.state.stopped and self._cursor < len(self._candidates):
                    await self._interruptible_sleep(delay)
        except Exception as e:  # noqa: BLE001
            self.state.error = str(e)
            self._log("error", f"Kutilmagan xatolik: {e}")
        finally:
            self._finalize()

    def _finalize(self) -> None:
        self.state.running = False
        more_left = self._cursor < len(self._candidates)
        if self.state.stopped and more_left and not self.state.error:
            self.state.can_resume = True
            self.state.finished = False
            remaining = len(self._candidates) - self._cursor
            self._log("info", f"To'xtatildi. {remaining} ta a'zo qoldi — davom ettirish mumkin.")
        else:
            self.state.can_resume = False
            self.state.finished = True
            self._log("info", "Jarayon yakunlandi.")
        self._emit()

    async def _interruptible_sleep(self, seconds: float) -> None:
        """Sleep that wakes early if a stop is requested."""
        step = 0.5
        elapsed = 0.0
        while elapsed < seconds:
            if self.state.stopped:
                return
            await asyncio.sleep(step)
            elapsed += step

    @staticmethod
    async def _add_user(client: TelegramClient, target: Any, user: User) -> None:
        if isinstance(target, Channel):
            await client(
                functions.channels.InviteToChannelRequest(channel=target, users=[user])
            )
        elif isinstance(target, Chat):
            await client(
                functions.messages.AddChatUserRequest(
                    chat_id=target.id, user_id=user, fwd_limit=10
                )
            )
        else:
            raise RuntimeError("Maqsad chat turi qo'llab-quvvatlanmaydi.")

    @staticmethod
    def _display_name(user: User) -> str:
        parts = [user.first_name or "", user.last_name or ""]
        name = " ".join(p for p in parts if p).strip()
        if not name and user.username:
            name = f"@{user.username}"
        return name or str(user.id)


manager = TransferManager()
