
import asyncio
import html
import io
import json
import os
import random
import re
import time
from urllib.parse import quote

from aiogram import BaseMiddleware, Bot, Dispatcher, F, Router
from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BufferedInputFile, CallbackQuery, Message, MessageEntity
from aiogram.utils.keyboard import InlineKeyboardBuilder
from telethon import TelegramClient, events
from telethon.errors import (
    FloodWaitError,
    PhoneCodeExpiredError,
    PhoneCodeInvalidError,
    SessionPasswordNeededError,
    SlowModeWaitError,
)
from telethon.sessions import StringSession
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import (
    MessageEntityBold,
    MessageEntityCode,
    MessageEntityCustomEmoji,
    MessageEntityItalic,
    MessageEntityPre,
    MessageEntitySpoiler,
    MessageEntityStrike,
    MessageEntityTextUrl,
    MessageEntityUnderline,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "9102462108:AAHaJc3D7GZLPLmUeLqXIsn_JziYDBFEUMU")
API_ID = int(os.getenv("API_ID", "16136179"))
API_HASH = os.getenv("API_HASH", "034829a2c70c64e1f5c442274c77e479")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8601101339"))

FREE_LIMIT, PREMIUM_LIMIT = 1, 20
MIN_INTERVAL_S = 60  # never allow a round interval below 1 minute
FREE_MIN_INTERVAL_S = 300  # intervals below 5 minutes (1 min / 3 min) are premium-only
DB_FILE = "db.json"
CFG_FILE = "config.json"

router = Router()
db: dict = json.load(open(DB_FILE)) if os.path.exists(DB_FILE) else {}
cfg: dict = (json.load(open(CFG_FILE)) if os.path.exists(CFG_FILE)
             else {"channels": [], "admins": [], "plans": []})
cfg.setdefault("channels", [])
cfg.setdefault("admins", [])
cfg.setdefault("plans", [])
cfg.setdefault("upi", {})
cfg.setdefault("payments", {})
cfg.setdefault("pay_seq", 0)
cfg.setdefault("redeem_codes", {})
# Requested merchant UPI; owner can still change it from /admin.
if not cfg.get("upi"):
    cfg["upi"] = {"id": "devendra3289@fam", "name": "Devendra"}

clients: dict[str, TelegramClient] = {}
pending: dict[int, dict] = {}
tasks: dict[int, asyncio.Task] = {}
BOT_INSTANCE: Bot | None = None  # set in main(), used to send round logs
BOT_USERNAME: str = ""           # set in main(), used for the watermark text


# ---------- style: a sharp mixed small-caps look ----------
_SMALLCAPS = str.maketrans(
    "abcdefghijklmnopqrstuvwxyz",
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ",
)


def sc(text: str) -> str:
    """First letter normal, rest small-caps — the signature header style."""
    if not text:
        return text
    return text[0] + text[1:].lower().translate(_SMALLCAPS)


# ---------- global mixed font:  Aditya -> Aᴅɪᴛʏᴀ ----------
# Every word the bot sends (messages, captions, alerts, button labels) is
# converted automatically: first letter normal capital, rest small-caps.
# Left untouched: <code>/<pre> blocks, tags, entities, @usernames, links,
# /commands and any word containing a digit or "_".
FANCY_FONT = True
_FANCY_WORD = re.compile(r"[A-Za-z][A-Za-z'’]*")
_FANCY_HTML_SKIP = re.compile(
    r"(<tg-emoji[^>]*>.*?</tg-emoji>|<(?:code|pre)\b[^>]*>.*?</(?:code|pre)>|<[^>]+>|&#?\w+;)",
    re.S)
_FANCY_BAD = re.compile(r"[@/_\\<>=0-9{}]")


def _fancy_word(m) -> str:
    w = m.group()
    return w[0].upper() + w[1:].lower().translate(_SMALLCAPS)


def fancy_plain(text: str) -> str:
    out = []
    for chunk in re.split(r"(\s+)", text):
        if not chunk or chunk.isspace() or _FANCY_BAD.search(chunk):
            out.append(chunk)
        else:
            out.append(_FANCY_WORD.sub(_fancy_word, chunk))
    return "".join(out)


def fancy_html(text: str) -> str:
    parts = _FANCY_HTML_SKIP.split(text)
    for i in range(0, len(parts), 2):
        parts[i] = fancy_plain(parts[i])
    return "".join(parts)


_FANCY_METHODS = {
    "SendMessage", "EditMessageText", "SendPhoto", "SendDocument", "SendVideo",
    "EditMessageCaption", "AnswerCallbackQuery",
}


def fancy_method(method) -> None:
    """Apply the font to the visible text + inline-button labels of an outgoing call."""
    if type(method).__name__ not in _FANCY_METHODS:
        return
    pm = getattr(method, "parse_mode", None)
    pm = getattr(pm, "value", pm)
    if not isinstance(pm, str):
        pm = None
    for f, ent in (("text", "entities"), ("caption", "caption_entities")):
        v = getattr(method, f, None)
        if not isinstance(v, str) or not v or getattr(method, ent, None):
            continue
        if pm == "HTML":
            setattr(method, f, fancy_html(v))
        elif pm is None:
            setattr(method, f, fancy_plain(v))
    mk = getattr(method, "reply_markup", None)
    if mk is not None and hasattr(mk, "inline_keyboard"):
        d = mk.model_dump(exclude_none=True)
        for row in d.get("inline_keyboard", []):
            for btn in row:
                if btn.get("text"):
                    btn["text"] = fancy_plain(btn["text"])
        method.reply_markup = type(mk).model_validate(d)


# ---------- premium emoji ids (from a Get-Emoji-ID bot export) ----------
PE = {
    "fire": "5424972470023104089",      # 🔥
    "diamond": "5427168083074628963",   # 💎
    "crown": "5217822164362739968",     # 👑
    "rocket": "5780773956030043338",    # 🚀
    "bolt": "5456140674028019486",      # ⚡️
    "check": "5805523262691611326",     # ✅
    "cross": "5210952531676504517",     # ❌
    "mega": "5424818078833715060",      # 📣
    "broadcast": "5780405967527089720", # 📢
    "warn": "5447644880824181073",      # ⚠️
    "gear": "5341715473882955310",      # ⚙️
    "eyes": "5210956306952758910",      # 👀
    "star": "5438496463044752972",      # ⭐️
    "top": "5415655814079723871",       # 🔝
    "new": "5382357040008021292",       # 🆕
    "lock": "5296369303661067030",      # 🔒
    "shield": "5251203410396458957",    # 🛡
    "bulb": "5422439311196834318",      # 💡
    "person": "5832699530818098596",    # 👤
}


# Telegram requires the text inside <tg-emoji> to be exactly ONE real emoji,
# otherwise the whole message fails with ENTITY_TEXT_INVALID. Plain symbols
# such as "•" are not valid, so they are swapped for the key's own emoji.
PE_EMOJI = {
    "fire": "🔥", "diamond": "💎", "crown": "👑", "rocket": "🚀", "bolt": "⚡",
    "check": "✅", "cross": "❌", "mega": "📣", "broadcast": "📢", "warn": "⚠",
    "gear": "⚙", "eyes": "👀", "star": "⭐", "top": "🔝", "new": "🆕",
    "lock": "🔒", "shield": "🛡", "bulb": "💡", "person": "👤",
}


# Custom (premium) emoji in bot messages are only accepted by Telegram in some
# cases (valid ids, and the bot must be allowed to use them). If Telegram ever
# rejects one, we automatically switch to plain emoji so the bot never breaks.
USE_CUSTOM_EMOJI = True
_TG_EMOJI_RE = re.compile(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", re.S)


def strip_custom_emoji(text: str) -> str:
    return _TG_EMOJI_RE.sub(r"\1", text or "")


def _is_emoji(ch: str) -> bool:
    """True only for a real emoji (symbols like '•' or letters are not)."""
    if not ch or len(ch) > 4:
        return False
    o = ord(ch[0])
    return (o >= 0x1F000 or 0x2190 <= o <= 0x21FF or 0x2300 <= o <= 0x23FF
            or 0x2460 <= o <= 0x24FF or 0x25A0 <= o <= 0x27BF
            or 0x2900 <= o <= 0x297F or 0x2B00 <= o <= 0x2BFF)


def ce(key: str, fallback: str) -> str:
    """HTML tg-emoji tag (or just a plain emoji when custom emoji are off)."""
    eid = PE.get(key)
    if not _is_emoji(fallback):
        fallback = PE_EMOJI.get(key, "⭐")
    if not eid or not USE_CUSTOM_EMOJI:
        return fallback
    return f'<tg-emoji emoji-id="{eid}">{fallback}</tg-emoji>'


# ---------- turn every normal emoji in bot messages into your custom emoji ----------
# normal emoji -> key of PE (custom emoji id). Emoji not listed here are removed.
EMOJI_KEY = {
    "🔥": "fire", "💎": "diamond", "👑": "crown", "🚀": "rocket", "⚡": "bolt",
    "✅": "check", "❌": "cross", "📣": "mega", "📢": "broadcast", "⚠": "warn",
    "⚙": "gear", "👀": "eyes", "⭐": "star", "🔝": "top", "🆕": "new",
    "🔒": "lock", "🛡": "shield", "💡": "bulb", "👤": "person",
    # nearest match for emoji you have no id for
    "✨": "star", "🎁": "diamond", "🚫": "cross", "🛠": "shield", "📊": "fire",
    "⏳": "bolt", "⏱": "bolt", "🎉": "check", "🟢": "check", "🔴": "cross",
    "🟡": "warn", "🛑": "cross", "🔁": "top", "💳": "bulb", "🔐": "lock",
}
_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B05-\u2B07\u2B1B\u2B1C\u2B50\u2B55"
    "\u23E9-\u23FF\u25B6\u25C0]\ufe0f?|[0-9#*]\ufe0f?\u20e3")
_TAG_SPLIT_RE = re.compile(r"(<tg-emoji[^>]*>.*?</tg-emoji>)", re.S)


def emojify(text: str) -> str:
    """Replace plain emoji (outside existing <tg-emoji> tags) with custom emoji."""
    def one(m):
        raw = m.group()
        if raw.endswith("\u20e3"):                 # keycap 1️⃣ -> "1."
            return raw[0] + "."
        base = raw.replace("\ufe0f", "")
        key = EMOJI_KEY.get(base)
        eid = PE.get(key) if key else None
        if not eid:
            return ""
        return f'<tg-emoji emoji-id="{eid}">{base}</tg-emoji>'
    parts = _TAG_SPLIT_RE.split(text)
    for i in range(0, len(parts), 2):
        parts[i] = _EMOJI_RE.sub(one, parts[i])
    return "".join(parts)


def _rich_method(method) -> None:
    for f, ent in (("text", "entities"), ("caption", "caption_entities")):
        v = getattr(method, f, None)
        if not isinstance(v, str) or not v or getattr(method, ent, None):
            continue
        outside = _TAG_SPLIT_RE.sub("", v)
        if not _EMOJI_RE.search(outside):
            continue
        pm = getattr(method, "parse_mode", None)
        pm = getattr(pm, "value", pm)
        if not isinstance(pm, str):
            pm = None  # not set (or aiogram's Default sentinel) -> plain text
        if pm == "HTML":
            new = emojify(v)
        elif pm is None:
            new = emojify(html.escape(v, quote=False))
            method.parse_mode = "HTML"
        else:
            continue
        setattr(method, f, new)


class SafeEmojiMiddleware(BaseRequestMiddleware):
    """Telegram can refuse custom emoji in text (ENTITY_TEXT_INVALID) or the new
    button style / icon fields. If that happens we strip only what is needed,
    switch that feature off globally and retry, so the bot never crashes."""

    _KEYWORDS = re.compile(r"ENTITY|emoji|BUTTON|icon|style|DOCUMENT_INVALID|reply markup", re.I)

    @staticmethod
    def _markup_flags(mk):
        has_icon = has_style = False
        if mk is not None and hasattr(mk, "inline_keyboard"):
            for row in mk.model_dump(exclude_none=True).get("inline_keyboard", []):
                for btn in row:
                    has_icon |= "icon_custom_emoji_id" in btn
                    has_style |= "style" in btn
        return has_icon, has_style

    @staticmethod
    def _strip_markup(mk, icon: bool, style: bool):
        d = mk.model_dump(exclude_none=True)
        for row in d.get("inline_keyboard", []):
            for btn in row:
                if icon:
                    btn.pop("icon_custom_emoji_id", None)
                if style:
                    btn.pop("style", None)
        return type(mk).model_validate(d)

    async def __call__(self, make_request, bot, method):
        global USE_CUSTOM_EMOJI, USE_BUTTON_ICONS, USE_BUTTON_STYLE
        if FANCY_FONT:
            try:
                fancy_method(method)
            except Exception as ex:
                print("font error:", ex)
        if USE_CUSTOM_EMOJI:
            try:
                _rich_method(method)
            except Exception as ex:
                print("emojify error:", ex)
        try:
            return await make_request(bot, method)
        except TelegramBadRequest as e:
            msg = str(e)
            if not self._KEYWORDS.search(msg):
                raise
            mk = getattr(method, "reply_markup", None)
            has_tag = any("<tg-emoji" in (getattr(method, f, None) or "")
                          for f in ("text", "caption"))
            has_icon, has_style = self._markup_flags(mk)
            stages = []
            if has_tag:
                stages.append("emoji")
            if has_icon:
                stages.append("icon")
            if has_style:
                stages.append("style")
            if not stages:
                raise
            if "ENTITY" not in msg and "emoji" in stages:
                stages.remove("emoji")
                stages.append("emoji")
            last, done = e, []
            for st in stages:
                if st == "emoji":
                    for f in ("text", "caption"):
                        v = getattr(method, f, None)
                        if v:
                            setattr(method, f, strip_custom_emoji(v))
                else:
                    method.reply_markup = self._strip_markup(
                        method.reply_markup, icon=(st == "icon"), style=(st == "style"))
                done.append(st)
                try:
                    res = await make_request(bot, method)
                except TelegramBadRequest as e2:
                    last = e2
                    continue
                if "emoji" in done:
                    USE_CUSTOM_EMOJI = False
                if "icon" in done:
                    USE_BUTTON_ICONS = False
                if "style" in done:
                    USE_BUTTON_STYLE = False
                print("Telegram rejected", done, "-> switched off:", msg)
                return res
            raise last


# ---------- coloured buttons + custom-emoji icons ----------
USE_BUTTON_STYLE = True
USE_BUTTON_ICONS = True

I_PROFILE = "5316571734604790521"   # from your API example ("Profile")
I_REFER = "6222247670086371092"     # from your API example ("Refer")

# callback_data (text before ':')  ->  (style, icon custom-emoji id)
# style: "primary" (blue) | "success" (green) | "danger" (red)
BTN_LOOK = {
    "add": ("primary", I_PROFILE),
    "myacc": ("primary", PE["person"]),
    "setad": ("success", PE["mega"]),
    "interval": ("primary", PE["bolt"]),
    "ar": ("primary", PE["gear"]),
    "premium": ("success", PE["diamond"]),
    "iv_60": ("danger", PE["top"]),
    "iv_180": ("danger", PE["top"]),
    "logs_toggle": ("primary", PE["bulb"]),
    "blk": ("danger", PE["cross"]),
    "blk_clear": ("success", PE["check"]),
    "iv_1200": ("success", PE["top"]),
    "iv_300": ("primary", PE["top"]),
    "iv_600": ("success", PE["top"]),
    "check_join": ("success", PE["check"]),
    "adm_ch": ("primary", PE["lock"]),
    "adm_ad": ("primary", PE["crown"]),
    "adm_bc": ("success", I_REFER),
    "adm_plans": ("success", PE["diamond"]),
    "adm_upi": ("success", PE["bulb"]),
    "adm_upi_set": ("success", PE["check"]),
    "adm_upi_del": ("danger", PE["cross"]),
    "adm_grant": ("success", PE["star"]),
    "adm_remove": ("danger", PE["cross"]),
    "adm_user": ("primary", I_PROFILE),
    "ch_add": ("success", PE["new"]),
    "pl_add": ("success", PE["new"]),
    "ad_add": ("success", PE["new"]),
    "chdel": ("danger", PE["cross"]),
    "pldel": ("danger", PE["cross"]),
    "addel": ("danger", PE["cross"]),
    "bc_acc": ("primary", PE["mega"]),
    "bc_bot": ("success", PE["broadcast"]),
    "buy": ("success", PE["diamond"]),
    "paid": ("success", PE["check"]),
    "payok": ("success", PE["check"]),
    "payno": ("danger", PE["cross"]),
}


def _btn_look(text: str, cb: str):
    t = (text or "").strip()
    key = (cb or "").split(":")[0]
    if t.startswith(("⬅", "Back")):
        return "danger", None
    if key == "toggle":
        return ("danger" if "Stop" in t else "success"), PE["bolt"]
    if key == "ar_toggle":
        return ("danger" if re.search(r"off|stop|disable", t, re.I) else "success"), PE["gear"]
    if key in BTN_LOOK:
        return BTN_LOOK[key]
    if not cb and t.startswith("Join"):
        return "primary", PE["broadcast"]
    if "❌" in t:
        return "danger", PE["cross"]
    return "primary", None


_EMOJI_JOINERS = "\ufe0f\u200d\u20e3 "


def _strip_edge_emoji(text: str) -> str:
    """Remove normal emoji at the start/end of a button label (keeps ₹, digits, letters)."""
    t = text
    while t and (_is_emoji(t[0]) or t[0] in _EMOJI_JOINERS):
        t = t[1:]
    while t and (_is_emoji(t[-1]) or t[-1] in _EMOJI_JOINERS):
        t = t[:-1]
    t = t.strip()
    return t or text


class KB(InlineKeyboardBuilder):
    """InlineKeyboardBuilder that auto-adds colour style + custom emoji icon."""

    def button(self, **kwargs):
        style, icon = _btn_look(kwargs.get("text", ""), kwargs.get("callback_data") or "")
        if USE_BUTTON_STYLE and style and "style" not in kwargs:
            kwargs["style"] = style
        if USE_BUTTON_ICONS and icon and "icon_custom_emoji_id" not in kwargs:
            kwargs["icon_custom_emoji_id"] = icon
        if USE_BUTTON_ICONS:
            # custom icons replace normal emoji, so drop them from the label
            kwargs["text"] = _strip_edge_emoji(kwargs.get("text", ""))
        return super().button(**kwargs)


# ---------- storage ----------
def save():
    with open(DB_FILE, "w") as f:
        json.dump(db, f)


def save_cfg():
    with open(CFG_FILE, "w") as f:
        json.dump(cfg, f)


def user(uid: int) -> dict:
    return db.setdefault(str(uid), {
        "accounts": [], "ad": None, "interval_s": 300, "delay": 3, "logs": True, "blocked": {},
        "running": False, "premium": False,
        "autoreply": {"on": False, "text": None},
    })


def is_owner(uid: int) -> bool:
    return uid == ADMIN_ID


def acc_limit(u: dict) -> int:
    if not u["premium"]:
        return FREE_LIMIT
    return int(u.get("acc_limit") or PREMIUM_LIMIT)


def is_admin(uid: int) -> bool:
    return uid == ADMIN_ID or uid in cfg["admins"]


# ---------- message entities (premium-emoji aware sending) ----------
def msg_entities(m: Message) -> list[dict]:
    ents = m.entities or m.caption_entities or []
    out = []
    for e in ents:
        d = {"type": e.type, "offset": e.offset, "length": e.length}
        if e.type == "text_link":
            d["url"] = e.url
        elif e.type == "custom_emoji":
            d["custom_emoji_id"] = e.custom_emoji_id
        elif e.type == "pre":
            d["language"] = e.language
        out.append(d)
    return out


_TL_ENTITY = {
    "bold": lambda d: MessageEntityBold(d["offset"], d["length"]),
    "italic": lambda d: MessageEntityItalic(d["offset"], d["length"]),
    "underline": lambda d: MessageEntityUnderline(d["offset"], d["length"]),
    "strikethrough": lambda d: MessageEntityStrike(d["offset"], d["length"]),
    "code": lambda d: MessageEntityCode(d["offset"], d["length"]),
    "pre": lambda d: MessageEntityPre(d["offset"], d["length"], d.get("language") or ""),
    "text_link": lambda d: MessageEntityTextUrl(d["offset"], d["length"], d.get("url") or ""),
    "spoiler": lambda d: MessageEntitySpoiler(d["offset"], d["length"]),
    "custom_emoji": lambda d: MessageEntityCustomEmoji(
        d["offset"], d["length"], int(d["custom_emoji_id"])),
}


def to_tl_entities(ents: list[dict] | None, premium: bool) -> list:
    """Bot-API entity dicts -> Telethon entities.
    On a non-premium account, custom_emoji entities are dropped so the
    plain emoji character already present in the text is sent instead."""
    out = []
    for d in ents or []:
        if d["type"] == "custom_emoji" and not premium:
            continue
        fn = _TL_ENTITY.get(d["type"])
        if not fn:
            continue
        try:
            out.append(fn(d))
        except Exception:
            pass
    return out


_premium_cache: dict[str, bool] = {}


async def account_is_premium(tc: TelegramClient, key: str) -> bool:
    if key not in _premium_cache:
        try:
            me = await tc.get_me()
            _premium_cache[key] = bool(getattr(me, "premium", False))
        except Exception:
            _premium_cache[key] = False
    return _premium_cache[key]


# ---------- watermark (free accounts: forced name/bio) ----------
async def apply_watermark(tc: TelegramClient, acc: dict):
    """Free/non-premium hosted account: stamp 'via @bot' on its name + bio."""
    if not BOT_USERNAME:
        return
    ln = f"• via @{BOT_USERNAME}"
    about = f"Ads by @{BOT_USERNAME}"
    try:
        await tc(UpdateProfileRequest(last_name=ln, about=about))
        acc["watermarked"] = True
        acc["wm_last_name"] = ln
        acc["wm_about"] = about
    except Exception as e:
        print("watermark apply error:", e)


async def remove_watermark(tc: TelegramClient, acc: dict):
    """Restore the name/bio the account had before the watermark was applied."""
    try:
        await tc(UpdateProfileRequest(
            last_name=acc.get("orig_last_name", "") or "",
            about=acc.get("orig_about", "") or "",
        ))
    except Exception as e:
        print("watermark remove error:", e)
    acc["watermarked"] = False


async def set_premium(uid: int, value: bool, until=None):
    """Called by the admin panel's Grant/Remove Premium buttons and /grant."""
    u = user(uid)
    was = u["premium"]
    u["premium"] = value
    if value and until:
        u["premium_until"] = until
    else:
        u.pop("premium_until", None)
    if not value:
        u.pop("acc_limit", None)
        if u.get("interval_s", 300) < FREE_MIN_INTERVAL_S:
            u["interval_s"] = FREE_MIN_INTERVAL_S
    if value and not was:
        for acc in u["accounts"]:
            if acc.get("watermarked"):
                try:
                    tc = await get_client(uid, acc)
                    await remove_watermark(tc, acc)
                except Exception as e:
                    print("premium upgrade cleanup error:", e)
    elif not value and was:
        for acc in u["accounts"]:
            try:
                tc = await get_client(uid, acc)
                await apply_watermark(tc, acc)
            except Exception as e:
                print("premium downgrade watermark error:", e)
    save()


async def watermark_watch():
    """Every ~3 minutes, check free accounts' name/bio and re-stamp the
    watermark if the user changed it back."""
    while True:
        await asyncio.sleep(180)
        try:
            for uid, u in list(db.items()):
                if u["premium"]:
                    continue
                for acc in u["accounts"]:
                    if not acc.get("watermarked"):
                        continue
                    key = f"{uid}:{acc['phone']}"
                    try:
                        tc = await get_client(int(uid), acc)
                        me = await tc.get_me()
                        full = await tc(GetFullUserRequest("me"))
                        cur_ln = me.last_name or ""
                        cur_about = full.full_user.about or ""
                        if cur_ln != acc.get("wm_last_name") or cur_about != acc.get("wm_about"):
                            await apply_watermark(tc, acc)
                    except Exception as e:
                        print(f"watermark watch error ({key}):", e)
            save()
        except Exception as e:
            print("watermark_watch loop error:", e)


def _resolve_uid(m: Message) -> int | None:
    sender = getattr(m.forward_origin, "sender_user", None)
    if sender:
        return sender.id
    t = (m.text or "").strip()
    return int(t) if t.isdigit() else None


# ---------- telethon helpers ----------
def attach_autoreply(client: TelegramClient, uid: int):
    """Tag-reply (once per sender) with the user's configured auto-reply text."""
    replied: set[int] = set()

    @client.on(events.NewMessage(incoming=True))
    async def _(ev):
        ar = user(uid)["autoreply"]
        if not ev.is_private or not ar["on"] or not ar["text"]:
            return
        if ev.sender_id == 777000 or ev.sender_id in replied:
            return
        sender = await ev.get_sender()
        if getattr(sender, "bot", False):
            return
        replied.add(ev.sender_id)
        await ev.reply(ar["text"])  # Telethon's .reply() tags the incoming message


async def get_client(uid: int, acc: dict) -> TelegramClient:
    key = f"{uid}:{acc['phone']}"
    if key not in clients:
        c = TelegramClient(StringSession(acc["session"]), API_ID, API_HASH)
        await c.connect()
        attach_autoreply(c, uid)
        attach_group_watch(c, uid, acc["phone"])
        clients[key] = c
    return clients[key]


# ---------- ad engine: fast rounds, auto-skip of muted/banned groups, round logs ----------
MIN_DELAY_S = 1          # smallest allowed pause between two groups of one account
DEFAULT_DELAY_S = 3
LOG_LINES_IN_MESSAGE = 25

# Telethon error class names that mean "this account can no longer post in this group"
_BLOCK_REASONS = {
    "ChatWriteForbiddenError": "no permission to write (muted / restricted)",
    "UserBannedInChannelError": "banned or muted in this group",
    "ChatAdminRequiredError": "only admins can post",
    "ChannelPrivateError": "group is private / account was removed",
    "ChatRestrictedError": "chat is restricted",
    "UserNotParticipantError": "account is no longer a member",
    "ChannelBannedError": "group is banned",
    "ChatGuestSendForbiddenError": "must join the group to write",
    "TopicClosedError": "topic is closed",
    "ChatSendPlainForbiddenError": "text messages are not allowed",
    "ChatSendMediaForbiddenError": "media/messages are not allowed",
}
_DEAD_ACCOUNT = {"AuthKeyUnregisteredError", "UserDeactivatedError",
                 "UserDeactivatedBanError", "SessionRevokedError", "SessionExpiredError"}

# Replies from group admins/bots to our message that mean "stop posting here"
WARN_RE = re.compile(
    r"\b(warn(?:ed|ing|s)?|muted?|banned?|kick(?:ed)?|restrict(?:ed)?|spam(?:ming)?|"
    r"no ads?|no promo\w*|not allowed|violat\w*|rules?)\b", re.I)


def classify_error(e: Exception):
    """-> (kind, value). kinds: blocked | flood | slow | limited | dead | failed"""
    name = type(e).__name__
    if isinstance(e, FloodWaitError):
        return "flood", int(e.seconds)
    if isinstance(e, SlowModeWaitError):
        return "slow", int(e.seconds)
    if name == "PeerFloodError":
        return "limited", "account is spam-limited by Telegram (PeerFlood)"
    if name in _DEAD_ACCOUNT:
        return "dead", "session is dead / account was logged out"
    if name in _BLOCK_REASONS:
        return "blocked", _BLOCK_REASONS[name]
    msg = str(e).upper()
    for code, why in (("CHAT_WRITE_FORBIDDEN", "no permission to write (muted / restricted)"),
                      ("USER_BANNED_IN_CHANNEL", "banned or muted in this group"),
                      ("CHAT_RESTRICTED", "chat is restricted"),
                      ("CHANNEL_PRIVATE", "group is private / account was removed")):
        if code in msg:
            return "blocked", why
    return "failed", name


def cannot_write_reason(ent):
    """Cheap pre-check from the dialog entity (no extra API call)."""
    if getattr(ent, "deactivated", False):
        return "group was upgraded / deactivated"
    if getattr(ent, "creator", False) or getattr(ent, "admin_rights", None):
        return None
    br = getattr(ent, "banned_rights", None)
    if br and getattr(br, "send_messages", False):
        return "muted / restricted in this group"
    dbr = getattr(ent, "default_banned_rights", None)
    if dbr and getattr(dbr, "send_messages", False):
        return "group is read-only for members"
    return None


def _hms(t: float) -> str:
    return time.strftime("%H:%M:%S", time.localtime(t))


async def _notify(uid: int, text: str):
    if BOT_INSTANCE:
        try:
            await BOT_INSTANCE.send_message(uid, text, parse_mode="HTML")
        except Exception:
            pass


def attach_group_watch(client: TelegramClient, uid: int, phone: str):
    """If an admin/bot replies to our ad with a warn/mute/ban style message,
    stop posting to that group with this account."""

    @client.on(events.NewMessage(incoming=True))
    async def _(ev):
        if not ev.is_group or not ev.is_reply:
            return
        txt = ev.raw_text or ""
        if not WARN_RE.search(txt):
            return
        try:
            rep = await ev.get_reply_message()
        except Exception:
            return
        if not rep or not rep.out:
            return
        u = user(uid)
        bkey = f"{phone}|{ev.chat_id}"
        blocked = u.setdefault("blocked", {})
        if bkey in blocked:
            return
        try:
            chat = await ev.get_chat()
            title = getattr(chat, "title", None) or str(ev.chat_id)
        except Exception:
            title = str(ev.chat_id)
        reason = "warning/mute reply: " + txt[:60].replace("\n", " ")
        blocked[bkey] = {"title": title, "reason": reason, "ts": time.time()}
        save()
        await _notify(uid, f"{ce('warn', '⚠️')} <b>{sc('GROUP BLOCKED')}</b>\n"
                           f"Group: <code>{html.escape(title)}</code>\n"
                           f"Account: <code>{html.escape(phone)}</code>\n"
                           f"Reason: <code>{html.escape(reason)}</code>\n"
                           "Ads will no longer be sent there.")


async def send_account_round(uid: int, u: dict, acc: dict, text: str, ents, results: list, stats: dict):
    phone = acc["phone"]
    key = f"{uid}:{phone}"
    blocked = u.setdefault("blocked", {})

    def rec(title, gid, status, info):
        results.append({"acc": phone, "title": title, "id": gid, "status": status,
                        "info": info, "t": time.time()})

    try:
        c = await get_client(uid, acc)
        prem = await account_is_premium(c, key)
        tl_ents = to_tl_entities(ents, prem)
        if prem and tl_ents:
            stats["premium"] += 1
        dialogs = [d async for d in c.iter_dialogs() if d.is_group]
    except Exception as e:
        kind, val = classify_error(e)
        rec("—", 0, "failed", f"account error: {val if kind == 'dead' else type(e).__name__}")
        return

    for d in dialogs:
        if not u["running"]:
            break
        title = d.name or str(d.id)
        bkey = f"{phone}|{d.id}"
        if bkey in blocked:
            rec(title, d.id, "skipped", "blocked earlier: " + blocked[bkey]["reason"])
            continue
        why = cannot_write_reason(d.entity)
        if why:
            blocked[bkey] = {"title": title, "reason": why, "ts": time.time()}
            rec(title, d.id, "blocked", why)
            continue
        stop_account = False
        try:
            msg = await c.send_message(d.entity, text, formatting_entities=tl_ents or None)
            rec(title, d.id, "sent", f"message #{msg.id}")
        except Exception as e:
            kind, val = classify_error(e)
            if kind == "blocked":
                blocked[bkey] = {"title": title, "reason": val, "ts": time.time()}
                rec(title, d.id, "blocked", val)
            elif kind == "slow":
                rec(title, d.id, "failed", f"slow mode {val}s - skipped this round")
            elif kind == "flood":
                rec(title, d.id, "failed", f"flood wait {val}s")
                if val > 120:
                    stop_account = True
                else:
                    await asyncio.sleep(val + 1)
            elif kind in ("limited", "dead"):
                rec(title, d.id, "failed", val)
                stop_account = True
            else:
                rec(title, d.id, "failed", val)
        if stop_account:
            rec("—", 0, "failed", "account stopped for this round")
            break
        await asyncio.sleep(max(MIN_DELAY_S, u.get("delay", DEFAULT_DELAY_S)) + random.uniform(0, 1))


ICON = {"sent": "✅", "failed": "❌", "blocked": "🚫", "skipped": "⏭"}


async def send_round_log(uid: int, round_no: int, started: float, finished: float,
                         interval: int, next_at: float, results: list, stats: dict, multi: bool):
    c = {k: sum(1 for r in results if r["status"] == k) for k in ICON}
    head = (
        f"{ce('top', '🔁')} <b>{sc('AD LOG')}</b> — round #{round_no}\n"
        f"Started: <code>{_hms(started)}</code> | Took: <code>{int(finished - started)}s</code>\n"
        f"{ce('check', '✅')} Sent: <b>{c['sent']}</b> | {ce('cross', '❌')} Failed: <b>{c['failed']}</b> | "
        f"🚫 Newly blocked: <b>{c['blocked']}</b> | ⏭ Skipped: <b>{c['skipped']}</b>\n"
        f"Next round: <code>{_hms(next_at)}</code> (every {fmt_interval(interval)})"
        + (f"\n{ce('star', '✨')} Premium emoji style active on {stats['premium']} account(s)"
           if stats.get("premium") else "")
    )
    shown = [r for r in results if r["status"] != "skipped"]
    lines = []
    for r in shown[:LOG_LINES_IN_MESSAGE]:
        acc = f" (…{r['acc'][-4:]})" if multi else ""
        lines.append(f"{ICON[r['status']]} <code>{html.escape(r['title'][:35])}</code>{acc} — "
                     f"{html.escape(r['info'])} · {_hms(r['t'])}")
    body = ("\n\n" + "\n".join(lines)) if lines else "\n\nNo groups found for the hosted accounts."
    more = len(shown) - LOG_LINES_IN_MESSAGE
    if more > 0:
        body += f"\n… and {more} more (full log attached)"
    if BOT_INSTANCE:
        try:
            await BOT_INSTANCE.send_message(uid, head + body, parse_mode="HTML")
        except Exception as e:
            print("log send error:", e)
        if more > 0 or c["skipped"]:
            full = "\n".join(
                f"[{_hms(r['t'])}] {r['status'].upper():8} {r['title']} (id {r['id']}, "
                f"acc {r['acc']}) - {r['info']}" for r in results)
            try:
                await BOT_INSTANCE.send_document(
                    uid, BufferedInputFile(full.encode(), f"ad_log_round_{round_no}.txt"),
                    caption=f"Full log - round #{round_no}")
            except Exception as e:
                print("log file error:", e)


async def ad_loop(uid: int):
    u = user(uid)
    round_no = 0
    while u["running"]:
        round_no += 1
        started = time.time()
        ad = u["ad"] or {}
        text, ents = ad.get("text", ""), ad.get("entities")
        results: list = []
        stats = {"premium": 0}
        accounts = list(u["accounts"])
        # all hosted accounts post at the same time (fast), groups of one account in order
        await asyncio.gather(
            *[send_account_round(uid, u, acc, text, ents, results, stats) for acc in accounts],
            return_exceptions=True)
        save()
        finished = time.time()
        interval = max(MIN_INTERVAL_S if u["premium"] else FREE_MIN_INTERVAL_S, int(u["interval_s"]))
        # interval counts from the START of a round; if a round overran, wait 5s at least
        next_at = max(started + interval, finished + 5)
        if u.get("logs", True) and u["running"]:
            await send_round_log(uid, round_no, started, finished, interval, next_at,
                                 results, stats, multi=len(accounts) > 1)
        while u["running"] and time.time() < next_at:
            await asyncio.sleep(1)


# ---------- dashboard ----------
def fmt_interval(sec: int) -> str:
    return f"{sec // 60} minutes" if sec % 60 == 0 else f"{sec} seconds"


def plan_label(u: dict) -> str:
    if not u["premium"]:
        return "free"
    until = u.get("premium_until")
    return "premium" + (f" (till {time.strftime('%d %b %Y', time.localtime(until))})" if until else "")


def dash_text(uid: int) -> str:
    u = user(uid)
    limit = acc_limit(u)
    status = "running ✅" if u["running"] else "stopped 🛑"
    ad_emoji = any(e["type"] == "custom_emoji" for e in (u["ad"] or {}).get("entities", []) or [])
    return (
        f"{ce('fire', '📊')} <b>{sc('DASHBOARD')}</b>\n\n"
        f"{ce('eyes', '•')} Hosted Accounts: <i>{len(u['accounts'])}/{limit}</i>\n"
        f"{ce('gear', '•')} Service: <i>{'Set ' + ('💎' if ad_emoji else '🟢') if u['ad'] else 'Not set 🔴'}</i>\n"
        f"{ce('bolt', '•')} Advertisement status: <i>{status}</i>\n"
        f"{ce('top', '•')} Interval: <i>{fmt_interval(u['interval_s'])}</i>\n"
        f"{ce('diamond', '•')} Current plan: <i>{plan_label(u)}</i>"
    )


def dash_kb(uid: int):
    u = user(uid)
    b = KB()
    b.button(text="Add account", callback_data="add")
    b.button(text="My Accounts", callback_data="myacc")
    b.button(text="Set Advertisement", callback_data="setad")
    b.button(text="Interval & delay", callback_data="interval")
    b.button(text="Stop Ads ⏹" if u["running"] else "Run Ads ▶️", callback_data="toggle")
    b.button(text="Auto reply", callback_data="ar")
    b.button(text="Go Premium", callback_data="premium")
    b.adjust(2, 2, 1, 1, 1)
    return b.as_markup()


async def show(c: CallbackQuery, text: str, kb):
    """Edit the current screen; if it is a photo (e.g. the QR) delete + resend."""
    m = c.message
    if m.photo:
        try:
            await m.delete()
        except Exception:
            pass
        await m.answer(text, reply_markup=kb, parse_mode="HTML")
    else:
        try:
            await m.edit_text(text, reply_markup=kb, parse_mode="HTML")
        except Exception:
            pass
    await c.answer()


async def show_dash(target, uid: int):
    text, kb = dash_text(uid), dash_kb(uid)
    if isinstance(target, CallbackQuery):
        await show(target, text, kb)
    else:
        await target.answer(text, reply_markup=kb, parse_mode="HTML")


def back_kb():
    b = KB()
    b.button(text="⬅️ Back", callback_data="home")
    return b.as_markup()


# ---------- states ----------
class AddAcc(StatesGroup):
    phone = State()
    code = State()
    password = State()


class SetAd(StatesGroup):
    text = State()


class Interval(StatesGroup):
    value = State()


class AR(StatesGroup):
    text = State()


class AdminSt(StatesGroup):
    channel = State()
    code = State()
    admin = State()
    grant = State()
    remove = State()
    lookup = State()
    upi = State()


class PlanSt(StatesGroup):
    add = State()


class RedeemSt(StatesGroup):
    code = State()


class PaySt(StatesGroup):
    amount = State()
    utr = State()
    shot = State()


# ---------- basic ----------
# ---------- user storefront ----------
WELCOME_EMOJI = {
    "welcome": "5348343042212381365", "id": "5346024704765347251",
    "wallet": "5348418461838098123", "stock": "5350618807943576963",
    "secure": "5350491749926058609", "otp": "5445059250382469069",
}
MENU_EMOJI = {
    "buy": "5447319442562251569", "orders": "5350659885010797372",
    "profile": "5348136664738839786", "recharge": "5348418461838098123",
    "code": "5262589050870571505", "support": "5445174334031166029",
    "home": "5257963315258204021",
}
SUPPORT_USERNAME = "okdruv"


def custom_emoji(eid: str, fallback: str) -> str:
    return f'<tg-emoji emoji-id="{eid}">{fallback}</tg-emoji>'


def storefront_text(uid: int) -> str:
    u = user(uid)
    bal = float(u.get("wallet", 0) or 0)
    return (
        f"{custom_emoji(WELCOME_EMOJI['welcome'], '✨')} <b>Welcome, DEVESH PRIME !!!</b>\n"
        f"{custom_emoji(WELCOME_EMOJI['id'], '🪪')} <b>ID:</b> <code>{uid}</code>\n"
        f"{custom_emoji(WELCOME_EMOJI['wallet'], '💰')} <b>Wallet:</b> ₹{bal:.2f}\n"
        f"{custom_emoji(WELCOME_EMOJI['stock'], '⚡')} <b>Live stock:</b> 415,958\n"
        f"{custom_emoji(WELCOME_EMOJI['secure'], '🔒')} <b>Secure:</b> · "
        f"{custom_emoji(WELCOME_EMOJI['otp'], '🔐')} <b>Instant OTP</b>"
    )


def storefront_kb():
    b = KB()
    b.button(text="Buy Account", callback_data="store_buy", icon_custom_emoji_id=MENU_EMOJI['buy'])
    b.button(text="My Orders", callback_data="store_orders", icon_custom_emoji_id=MENU_EMOJI['orders'])
    b.button(text="Profile", callback_data="store_profile", icon_custom_emoji_id=MENU_EMOJI['profile'])
    b.button(text="Recharge", callback_data="store_recharge", icon_custom_emoji_id=MENU_EMOJI['recharge'])
    b.button(text="Redeem Code", callback_data="store_code", icon_custom_emoji_id=MENU_EMOJI['code'])
    b.button(text="Support", url=f"https://t.me/{SUPPORT_USERNAME}", icon_custom_emoji_id=MENU_EMOJI['support'])
    b.adjust(1, 2, 2, 1)
    return b.as_markup()


async def show_store(target, uid: int):
    text = storefront_text(uid)
    if isinstance(target, CallbackQuery):
        try:
            await target.message.edit_text(text, reply_markup=storefront_kb(), parse_mode="HTML")
        except Exception:
            await target.message.answer(text, reply_markup=storefront_kb(), parse_mode="HTML")
        await target.answer()
    else:
        await target.answer(text, reply_markup=storefront_kb(), parse_mode="HTML")


@router.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    await show_store(m, m.from_user.id)


@router.callback_query(F.data == "home")
async def home(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await show_store(c, c.from_user.id)


@router.callback_query(F.data == "store_buy")
async def store_buy(c: CallbackQuery, state: FSMContext):
    await state.clear()
    text, kb = await premium_screen(c.from_user.id)
    await show(c, text, kb)


@router.callback_query(F.data == "store_profile")
async def store_profile(c: CallbackQuery):
    u = user(c.from_user.id)
    approved = [x for x in cfg.get("payments", {}).values() if x.get("uid") == c.from_user.id and x.get("status") == "approved" and x.get("title") != "Wallet Recharge"]
    spent = sum(float(x.get("amount", 0) or 0) for x in approved)
    body = (
        f"{custom_emoji(MENU_EMOJI['profile'], '👤')} <b>PROFILE</b>\n\n"
        f"ID  <code>{c.from_user.id}</code>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"Wallet Balance  ›  ₹{float(u.get('wallet', 0) or 0):.2f}\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"Total Orders  ›  {len(approved)}\nTotal Spent  ›  ₹{spent:.2f}\n\n"
        "━━━━━━━━━━━━━━━━━━"
    )
    b = KB()
    b.button(text="Recharge", callback_data="store_recharge", icon_custom_emoji_id=MENU_EMOJI['recharge'])
    b.button(text="My Orders", callback_data="store_orders", icon_custom_emoji_id=MENU_EMOJI['orders'])
    b.button(text="Home", callback_data="home", icon_custom_emoji_id=MENU_EMOJI['home'])
    b.adjust(2, 1)
    await show(c, body, b.as_markup())


@router.callback_query(F.data == "store_orders")
async def store_orders(c: CallbackQuery):
    rows = [(pid, x) for pid, x in cfg.get("payments", {}).items() if x.get("uid") == c.from_user.id]
    rows.sort(key=lambda z: z[1].get("ts", 0), reverse=True)
    lines = [f"#{pid} · {html.escape(x.get('title', 'Wallet recharge'))} · ₹{float(x.get('amount', 0) or 0):g} · <b>{html.escape(x.get('status', 'created').upper())}</b>" for pid, x in rows[:20]]
    b = KB(); b.button(text="Home", callback_data="home", icon_custom_emoji_id=MENU_EMOJI['home'])
    await show(c, "<b>MY ORDERS</b>\n\n" + ("\n".join(lines) if lines else "No orders yet."), b.as_markup())


@router.callback_query(F.data == "store_recharge")
async def store_recharge(c: CallbackQuery, state: FSMContext):
    await state.set_state(PaySt.amount)
    b = KB(); b.button(text="Cancel", callback_data="home")
    await show(c, "<b>WALLET RECHARGE</b>\n\nSend the amount to add in ₹ (example: <code>100</code>).", b.as_markup())


@router.message(PaySt.amount)
async def recharge_amount(m: Message, state: FSMContext):
    raw = (m.text or "").strip()
    try:
        amount = round(float(raw), 2)
        if not (1 <= amount <= 100000): raise ValueError
    except ValueError:
        return await m.answer("Send a valid amount between ₹1 and ₹100000.")
    upi = cfg.get("upi") or {}
    if not upi.get("id"):
        await state.clear(); return await m.answer("UPI payments are not configured. Contact support.")
    cfg["pay_seq"] = cfg.get("pay_seq", 0) + 1
    pid = str(cfg["pay_seq"])
    cfg["payments"][pid] = {"uid": m.from_user.id, "name": m.from_user.full_name,
        "title": "Wallet Recharge", "amount": amount, "days": None, "accounts": "",
        "kind": "wallet", "status": "created", "ts": time.time()}
    save_cfg()
    link = upi_link(upi, amount, f"Wallet-{pid}")
    png = make_qr_png(link)
    photo = BufferedInputFile(png, filename="wallet_qr.png") if png else qr_url(link)
    kb = KB(); kb.button(text="I've Paid", callback_data=f"paid:{pid}"); kb.button(text="Cancel", callback_data="home"); kb.adjust(1)
    caption = (f"<b>WALLET RECHARGE</b>\n\nAmount: <b>₹{amount:.2f}</b>\n"
               f"UPI ID: <code>{html.escape(upi['id'])}</code>\nOrder: <code>#{pid}</code>\n\n"
               "Pay the exact amount, then tap <b>I've Paid</b>. You will be asked for your UTR and payment screenshot. "
               "Wallet balance is added only after admin verification.")
    await m.answer_photo(photo, caption=caption, reply_markup=kb.as_markup(), parse_mode="HTML")
    await state.clear()


@router.callback_query(F.data == "store_code")
async def store_code(c: CallbackQuery, state: FSMContext):
    await state.set_state(RedeemSt.code)
    b = KB(); b.button(text="Cancel", callback_data="home")
    await show(c, "<b>REDEEM CODE</b>\n\nSend your redeem code to add balance to your wallet.", b.as_markup())


@router.message(RedeemSt.code)
async def redeem_code(m: Message, state: FSMContext):
    code = (m.text or "").strip().upper()
    rec = cfg.get("redeem_codes", {}).get(code)
    if not rec or rec.get("used"):
        return await m.answer("Invalid or already used code. Please check and try again.")
    rec["used"] = True; rec["used_by"] = m.from_user.id; rec["used_at"] = time.time()
    u = user(m.from_user.id); u["wallet"] = round(float(u.get("wallet", 0) or 0) + float(rec["amount"]), 2)
    save(); save_cfg(); await state.clear()
    await m.answer(f"Code redeemed successfully. ₹{float(rec['amount']):.2f} added to your wallet.")
    await show_store(m, m.from_user.id)


@router.message(Command("grant"))
async def grant(m: Message):
    if not is_admin(m.from_user.id):
        return
    parts = m.text.split()
    if len(parts) == 2 and parts[1].isdigit():
        await set_premium(int(parts[1]), True)
        await m.answer(f"{ce('check', '✅')} Premium granted (watermark removed).",
                       parse_mode="HTML")


@router.message(Command("unpremium"))
async def unpremium(m: Message):
    if not is_admin(m.from_user.id):
        return
    parts = m.text.split()
    if len(parts) == 2 and parts[1].isdigit():
        await set_premium(int(parts[1]), False)
        await m.answer(f"{ce('cross', '✅')} Premium removed (watermark re-applied).",
                       parse_mode="HTML")


# ---------- add account ----------
@router.callback_query(F.data == "add")
async def add(c: CallbackQuery, state: FSMContext):
    u = user(c.from_user.id)
    limit = acc_limit(u)
    if len(u["accounts"]) >= limit:
        return await c.answer("Account limit reached. Get Premium for more.", show_alert=True)
    await state.set_state(AddAcc.phone)
    await c.message.edit_text(
        "📱 Send your phone number with the country code.\nExample: <code>+919876543210</code>",
        reply_markup=back_kb(), parse_mode="HTML")
    await c.answer()


@router.message(AddAcc.phone)
async def got_phone(m: Message, state: FSMContext):
    phone = m.text.strip().replace(" ", "")
    client = TelegramClient(StringSession(), API_ID, API_HASH)
    await client.connect()
    try:
        sent = await client.send_code_request(phone)
    except Exception as e:
        await client.disconnect()
        return await m.answer(f"❌ Error: {e}", reply_markup=back_kb())
    pending[m.from_user.id] = {"client": client, "phone": phone, "hash": sent.phone_code_hash}
    await state.set_state(AddAcc.code)
    await m.answer(
        "📩 Telegram sent you a login code.\nSend it back <b>with spaces between the digits</b> "
        "(example: <code>1 2 3 4 5</code>) — otherwise Telegram blocks it as insecure.",
        parse_mode="HTML")


async def finish_login(m: Message, state: FSMContext):
    uid = m.from_user.id
    p = pending.pop(uid)
    session = p["client"].session.save()
    try:
        me = await p["client"].get_me()
        full = await p["client"](GetFullUserRequest("me"))
        orig_last_name, orig_about = me.last_name or "", full.full_user.about or ""
    except Exception:
        orig_last_name, orig_about = "", ""
    acc = {
        "phone": p["phone"], "session": session,
        "orig_last_name": orig_last_name, "orig_about": orig_about,
        "watermarked": False, "wm_last_name": "", "wm_about": "",
    }
    user(uid)["accounts"].append(acc)
    save()
    attach_autoreply(p["client"], uid)
    attach_group_watch(p["client"], uid, p["phone"])
    clients[f"{uid}:{p['phone']}"] = p["client"]
    note = ""
    if not user(uid)["premium"]:
        await apply_watermark(p["client"], acc)
        save()
        note = (f"\n{ce('lock', '🔒')} Free account: a "
                f"\"via @{BOT_USERNAME}\" watermark was added to its name/bio — "
                "if you edit it back, the bot will re-apply it. Upgrading to "
                "Premium removes this.")
    await state.clear()
    await m.answer(f"{ce('check', '✅')} Account added.{note}", parse_mode="HTML")
    await show_dash(m, uid)


@router.message(AddAcc.code)
async def got_code(m: Message, state: FSMContext):
    uid = m.from_user.id
    p = pending.get(uid)
    code = "".join(ch for ch in m.text if ch.isdigit())
    try:
        await p["client"].sign_in(p["phone"], code, phone_code_hash=p["hash"])
    except SessionPasswordNeededError:
        await state.set_state(AddAcc.password)
        return await m.answer("🔐 This account has 2-step verification. Send the password.")
    except (PhoneCodeInvalidError, PhoneCodeExpiredError):
        return await m.answer("❌ Wrong or expired code. Try again.", reply_markup=back_kb())
    await finish_login(m, state)


@router.message(AddAcc.password)
async def got_password(m: Message, state: FSMContext):
    p = pending.get(m.from_user.id)
    try:
        await p["client"].sign_in(password=m.text)
    except Exception as e:
        return await m.answer(f"❌ {e}", reply_markup=back_kb())
    try:
        await m.delete()  # wipe the password out of the chat
    except Exception:
        pass
    await finish_login(m, state)


# ---------- set advertisement ----------
@router.callback_query(F.data == "setad")
async def setad(c: CallbackQuery, state: FSMContext):
    await state.set_state(SetAd.text)
    u = user(c.from_user.id)
    await c.message.edit_text(
        f"{ce('mega', '📢')} <b>{sc('AD MESSAGE')}</b>\n\n"
        f"Ad message: <i>{'set 🟢' if u['ad'] else 'not set 🔴'}</i>\n\n"
        "<blockquote>Tips for effective ads:\n"
        "• Keep it concise and engaging\n"
        "• Don't spam links in every message\n"
        "• Groups with slow mode / rules may delete repeated ads\n"
        "• If your account has Telegram Premium you can use premium/custom "
        "emoji too — they'll send in premium style, otherwise a plain emoji "
        "is used instead</blockquote>\n\n"
        "Send your new message to set it as your advertisement:",
        reply_markup=back_kb(), parse_mode="HTML")
    await c.answer()


@router.message(SetAd.text)
async def got_ad(m: Message, state: FSMContext):
    ents = msg_entities(m)
    user(m.from_user.id)["ad"] = {"text": m.text or m.caption or "", "entities": ents}
    save()
    await state.clear()
    has_prem_emoji = any(e["type"] == "custom_emoji" for e in ents)
    note = (f"\n{ce('diamond', '💎')} Premium emoji detected — only hosted accounts "
            "that themselves have Telegram Premium will send them in premium "
            "style; other accounts will send a plain emoji instead."
           ) if has_prem_emoji else ""
    await m.answer(f"{ce('check', '✅')} Advertisement set.{note}", parse_mode="HTML")
    await show_dash(m, m.from_user.id)


# ---------- interval ----------
def interval_text(uid: int) -> str:
    u = user(uid)
    custom_min = MIN_INTERVAL_S if u["premium"] else FREE_MIN_INTERVAL_S
    return (
        "⏱ <b>SET BROADCAST CYCLE INTERVAL</b>\n\n"
        f"Current interval: <b>{u['interval_s']} seconds</b>\n"
        f"Delay between groups: <b>{u['delay']} seconds</b>\n"
        f"Round logs: <b>{'ON' if u.get('logs', True) else 'OFF'}</b>\n\n"
        "Recommended intervals:\n"
        "• 60s - Turbo (1 min) 🔴 💎 Premium only\n"
        "• 180s - Fast (3 min) 🔴 💎 Premium only\n"
        "• 300s - Balanced (5 min) 🟡\n"
        "• 600s - Safe (10 min) 🟢\n"
        "• 1200s - Conservative (20 min) 🟢\n\n"
        f"To set a custom interval, send a number (in seconds, minimum {custom_min}):\n"
        "<blockquote>Note: short intervals post more often, so groups may warn/mute you "
        "and Telegram may limit the account. Groups that mute, ban or restrict you are "
        "skipped automatically.</blockquote>"
    )


def interval_kb(uid: int):
    u = user(uid)
    b = KB()
    b.button(text="1min 🔴" if u["premium"] else "1min 🔒", callback_data="iv_60")
    b.button(text="3min 🔴" if u["premium"] else "3min 🔒", callback_data="iv_180")
    b.button(text="5min 🟡", callback_data="iv_300")
    b.button(text="10min 🟢", callback_data="iv_600")
    b.button(text="20min 🟢", callback_data="iv_1200")
    for s in (1, 2, 5, 10):
        b.button(text=f"Delay {s}s", callback_data=f"dl_{s}")
    b.button(text="Logs: ON ✅" if u.get("logs", True) else "Logs: OFF ❌", callback_data="logs_toggle")
    b.button(text="Back 🔙", callback_data="home")
    b.adjust(3, 2, 4, 1, 1)
    return b.as_markup()


async def _refresh_interval(c: CallbackQuery):
    try:
        await c.message.edit_text(interval_text(c.from_user.id),
                                  reply_markup=interval_kb(c.from_user.id), parse_mode="HTML")
    except Exception:
        pass


@router.callback_query(F.data == "interval")
async def interval(c: CallbackQuery, state: FSMContext):
    await state.set_state(Interval.value)
    await c.message.edit_text(interval_text(c.from_user.id),
                              reply_markup=interval_kb(c.from_user.id), parse_mode="HTML")
    await c.answer()


@router.callback_query(F.data.startswith("dl_"))
async def delay_preset(c: CallbackQuery):
    n = max(MIN_DELAY_S, int(c.data.split("_")[1]))
    user(c.from_user.id)["delay"] = n
    save()
    await c.answer(f"Delay set to {n}s ✅")
    await _refresh_interval(c)


@router.callback_query(F.data == "logs_toggle")
async def logs_toggle(c: CallbackQuery):
    u = user(c.from_user.id)
    u["logs"] = not u.get("logs", True)
    save()
    await c.answer("Round logs ON ✅" if u["logs"] else "Round logs OFF")
    await _refresh_interval(c)


@router.callback_query(F.data.startswith("iv_"))
async def interval_preset(c: CallbackQuery, state: FSMContext):
    secs = int(c.data.split("_")[1])
    u = user(c.from_user.id)
    if secs < FREE_MIN_INTERVAL_S and not u["premium"]:
        return await c.answer("🔒 The 1 min and 3 min intervals are only for Premium users. "
                              "Tap Go Premium to upgrade.", show_alert=True)
    u["interval_s"] = secs
    save()
    await state.clear()
    await c.answer("Interval updated ✅")
    await show_dash(c, c.from_user.id)


@router.message(Interval.value)
async def got_interval(m: Message, state: FSMContext):
    if not (m.text or "").strip().isdigit():
        return await m.answer("❌ Send a number only (in seconds). Example: 600")
    u = user(m.from_user.id)
    secs = max(MIN_INTERVAL_S, int(m.text.strip()))
    if secs < FREE_MIN_INTERVAL_S and not u["premium"]:
        return await m.answer("🔒 Intervals below 5 minutes (300 seconds) are only for Premium "
                              "users. Send 300 or more, or tap Go Premium to upgrade.")
    u["interval_s"] = secs
    save()
    await state.clear()
    await m.answer("✅ Interval updated.")
    await show_dash(m, m.from_user.id)


# ---------- run / stop ----------
@router.callback_query(F.data == "toggle")
async def toggle(c: CallbackQuery):
    uid = c.from_user.id
    u = user(uid)
    if u["running"]:
        u["running"] = False
    else:
        if not u["accounts"]:
            return await c.answer("Add an account first.", show_alert=True)
        if not u["ad"]:
            return await c.answer("Set an advertisement first.", show_alert=True)
        u["running"] = True
        tasks[uid] = asyncio.create_task(ad_loop(uid))
    save()
    await show_dash(c, uid)


# ---------- auto reply ----------
def ar_screen(uid: int, updated: bool = False) -> str:
    ar = user(uid)["autoreply"]
    msg = "updated ✅" if updated else ("set 🟢" if ar["text"] else "not set 🔴")
    return (
        "🤖 <b>Auto reply</b>\n\n"
        f"• Auto reply message: <i>{msg}</i>\n"
        f"• Auto reply status: <i>{'Active 🟢' if ar['on'] else 'inactive 🔴'}</i>\n\n"
        "<blockquote>Note: once Active, every hosted account will tag-reply with "
        "this text to each new person who messages them privately — once per "
        "sender, automatically.</blockquote>\n\n"
        "Send your new message to set as your Auto reply:"
    )


def ar_kb(uid: int):
    on = user(uid)["autoreply"]["on"]
    b = KB()
    b.button(text="Deactivate Auto reply ⏹" if on else "Activate Auto reply ▶️",
             callback_data="ar_toggle")
    b.button(text="Back 🔙", callback_data="home")
    b.adjust(1)
    return b.as_markup()


@router.callback_query(F.data == "ar")
async def ar_menu(c: CallbackQuery, state: FSMContext):
    await state.set_state(AR.text)
    await c.message.edit_text(ar_screen(c.from_user.id),
                              reply_markup=ar_kb(c.from_user.id), parse_mode="HTML")
    await c.answer()


@router.message(AR.text)
async def got_ar(m: Message):
    user(m.from_user.id)["autoreply"]["text"] = m.text
    save()
    await m.answer(ar_screen(m.from_user.id, updated=True),
                   reply_markup=ar_kb(m.from_user.id), parse_mode="HTML")


@router.callback_query(F.data == "ar_toggle")
async def ar_toggle(c: CallbackQuery):
    ar = user(c.from_user.id)["autoreply"]
    if not ar["text"]:
        return await c.answer("Set the auto reply message first.", show_alert=True)
    ar["on"] = not ar["on"]
    save()
    await c.answer("Auto reply activated successfully! ✅" if ar["on"]
                   else "Auto reply deactivated successfully!", show_alert=True)
    try:
        await c.message.edit_text(ar_screen(c.from_user.id),
                                  reply_markup=ar_kb(c.from_user.id), parse_mode="HTML")
    except Exception:
        pass


# ---------- premium ----------
# ---------- INR payments (UPI QR) ----------
def plan_amount(p: dict):
    """Plan price in INR as a number, or None if it isn't a valid INR price."""
    s = str(p.get("price", "")).replace(",", "")
    if "$" in s:
        return None
    m = re.search(r"\d+(?:\.\d+)?", s)
    return float(m.group()) if m else None


def plan_price_txt(p: dict) -> str:
    a = plan_amount(p)
    return f"₹{a:g}" if a else html.escape(str(p.get("price", "?")))


def plan_days(p: dict):
    s = str(p.get("duration", "")).lower()
    m = re.search(r"\d+", s)
    if not m:
        return None
    n = int(m.group())
    if "year" in s:
        return n * 365
    if "month" in s:
        return n * 30
    if "week" in s:
        return n * 7
    return n


def upi_link(upi: dict, amount: float, note: str) -> str:
    return (f"upi://pay?pa={quote(upi['id'], safe='@.-_')}"
            f"&pn={quote(upi.get('name') or 'Ads Manager')}"
            f"&am={amount:.2f}&cu=INR&tn={quote(note)}")


def make_qr_png(data: str):
    """PNG bytes if the `qrcode` package is installed, else None."""
    try:
        import qrcode
        img = qrcode.make(data, box_size=10, border=2)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        pass
    try:
        import segno
        buf = io.BytesIO()
        segno.make(data, error="m").save(buf, kind="png", scale=10, border=2)
        return buf.getvalue()
    except Exception:
        return None


def qr_url(data: str) -> str:
    return ("https://api.qrserver.com/v1/create-qr-code/?size=500x500&margin=10&data="
            + quote(data, safe=""))


def admin_ids() -> list[int]:
    return list({ADMIN_ID, *cfg["admins"]})


def user_link(uid: int, name: str) -> str:
    return f'<a href="tg://user?id={uid}">{html.escape(name or str(uid))}</a>'


async def premium_screen(uid: int):
    u = user(uid)
    if cfg["plans"]:
        lines = "\n".join(
            f"{ce('star', '⭐')} <b>{html.escape(p['title'])}</b> — {plan_price_txt(p)} / "
            f"{html.escape(str(p['duration']))} ({html.escape(str(p['accounts']))} accounts)"
            for p in cfg["plans"]
        )
    else:
        lines = (f"{ce('eyes', '👀')} Free: {FREE_LIMIT} account\n"
                 f"{ce('diamond', '💎')} Premium: {PREMIUM_LIMIT} accounts")
    status = ""
    if u["premium"]:
        until = u.get("premium_until")
        status = ("\n\n✅ You are premium" +
                  (f" till <b>{time.strftime('%d %b %Y', time.localtime(until))}</b>" if until else "")
                  + ".")
    text = (
        f"{ce('diamond', '💎')} <b>{sc('PREMIUM')}</b>\n\n{lines}\n\n"
        f"{ce('star', '✨')} <b>{sc('PREMIUM FEATURES')}</b>\n"
        f"{ce('check', '✅')} No watermark on name/bio\n"
        f"{ce('check', '✅')} No forced bio change\n"
        f"{ce('check', '✅')} No forced name change{status}\n\n"
        + ("👇 Choose a plan to pay via UPI (₹ INR)." if cfg["plans"]
           else "Contact the admin to buy.")
        + f"\nYour ID: <code>{uid}</code>"
    )
    b = KB()
    for i, p in enumerate(cfg["plans"]):
        if plan_amount(p):
            b.button(text=f"{p['title']} — ₹{plan_amount(p):g}", callback_data=f"buy:{i}")
    b.button(text="⬅️ Back", callback_data="home")
    b.adjust(1)
    return text, b.as_markup()


@router.callback_query(F.data == "premium")
async def premium(c: CallbackQuery, state: FSMContext):
    await state.clear()
    text, kb = await premium_screen(c.from_user.id)
    await show(c, text, kb)


@router.callback_query(F.data.startswith("buy:"))
async def buy(c: CallbackQuery, state: FSMContext):
    await state.clear()
    idx = int(c.data.split(":")[1])
    if not (0 <= idx < len(cfg["plans"])):
        return await c.answer("Plan not found.", show_alert=True)
    p = cfg["plans"][idx]
    amt = plan_amount(p)
    upi = cfg.get("upi") or {}
    if not amt:
        return await c.answer("This plan has no valid ₹ price. Contact the admin.", show_alert=True)
    u = user(c.from_user.id)
    balance = float(u.get("wallet", 0) or 0)
    if balance >= amt:
        u["wallet"] = round(balance - amt, 2)
        days = plan_days(p)
        current_until = u.get("premium_until")
        if days:
            base = max(time.time(), current_until) if (u.get("premium") and current_until) else time.time()
            until = base + days * 86400
        else:
            until = None
        if str(p.get("accounts", "")).isdigit():
            u["acc_limit"] = max(int(p["accounts"]), int(u.get("acc_limit") or 0))
        await set_premium(c.from_user.id, True, until=until)
        cfg["pay_seq"] = cfg.get("pay_seq", 0) + 1
        cfg["payments"][str(cfg["pay_seq"])] = {
            "uid": c.from_user.id, "name": c.from_user.full_name,
            "title": p["title"], "amount": amt, "days": days,
            "accounts": str(p.get("accounts", "")), "kind": "wallet_purchase",
            "status": "approved", "ts": time.time(), "wallet_paid": True,
        }
        save(); save_cfg()
        when = f" until {time.strftime('%d %b %Y', time.localtime(until))}" if until else ""
        return await show(c, f"Purchase successful! {html.escape(p['title'])} is now active{when}.\nWallet balance: ₹{u['wallet']:.2f}.", storefront_kb())
    return await c.answer(
        "Insufficient wallet balance. Tap Recharge, add funds, then buy this plan.",
        show_alert=True,
    )

@router.callback_query(F.data.startswith("paid:"))
async def paid(c: CallbackQuery, state: FSMContext):
    pid = c.data.split(":")[1]
    rec = cfg["payments"].get(pid)
    if not rec or rec["uid"] != c.from_user.id:
        return await c.answer("Order not found.", show_alert=True)
    if rec["status"] == "approved":
        return await c.answer("This order is already approved ✅", show_alert=True)
    await state.set_state(PaySt.utr)
    await state.update_data(pid=pid)
    b = KB(); b.button(text="Cancel", callback_data="home")
    await c.message.answer("Send the UTR / transaction reference for this payment.",
                           reply_markup=b.as_markup())
    await c.answer()


@router.message(PaySt.utr)
async def got_utr(m: Message, state: FSMContext):
    utr = (m.text or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9-]{6,40}", utr):
        return await m.answer("Please send a valid UTR / transaction reference (6–40 letters or digits).")
    data = await state.get_data(); pid = str(data.get("pid", ""))
    rec = cfg.get("payments", {}).get(pid)
    if not rec or rec.get("uid") != m.from_user.id:
        await state.clear(); return await m.answer("Order not found. Please start again.")
    rec["utr"] = utr; save_cfg()
    await state.set_state(PaySt.shot)
    await m.answer("Now send the payment screenshot as a photo. The UTR and screenshot will be sent to the admin for verification.")


@router.message(PaySt.shot, F.photo)
async def got_shot(m: Message, state: FSMContext):
    pid = (await state.get_data()).get("pid")
    rec = cfg["payments"].get(pid or "")
    if not rec or rec["uid"] != m.from_user.id:
        await state.clear()
        return await m.answer("Order not found. Please start again from Go Premium.")
    rec["status"] = "pending"
    rec["ts"] = time.time()
    save_cfg()
    await state.clear()
    caption = (
        f"{ce('diamond', '💎')} <b>{sc('NEW PAYMENT')}</b>\n\n"
        f"User: {user_link(m.from_user.id, m.from_user.full_name)} (<code>{m.from_user.id}</code>)\n"
        f"Plan: <b>{html.escape(rec['title'])}</b>\n"
        f"Amount: <b>₹{rec['amount']:g}</b>\n"
        f"Order: <code>#{pid}</code>\nUTR: <code>{html.escape(str(rec.get('utr', 'not supplied')))}</code>"
    )
    kb = KB()
    kb.button(text="✅ Approve", callback_data=f"payok:{pid}")
    kb.button(text="❌ Reject", callback_data=f"payno:{pid}")
    kb.adjust(2)
    for aid in admin_ids():
        try:
            await m.bot.send_photo(aid, m.photo[-1].file_id, caption=caption,
                                   reply_markup=kb.as_markup(), parse_mode="HTML")
        except Exception as e:
            print("notify admin error:", aid, e)
    await m.answer("✅ Screenshot sent! The admin will verify your payment shortly.",
                   reply_markup=back_kb())


@router.message(PaySt.shot)
async def got_shot_bad(m: Message):
    await m.answer("❌ Please send the payment <b>screenshot as a photo</b>.", parse_mode="HTML")


async def _finish_admin_msg(c: CallbackQuery, extra: str):
    try:
        await c.message.edit_caption(caption=(c.message.html_text or "") + extra,
                                     reply_markup=None, parse_mode="HTML")
    except Exception:
        pass


@router.callback_query(F.data.startswith("payok:"))
async def pay_ok(c: CallbackQuery):
    if not is_admin(c.from_user.id):
        return await c.answer()
    rec = cfg["payments"].get(c.data.split(":")[1])
    if not rec:
        return await c.answer("Order not found.", show_alert=True)
    if rec["status"] in ("approved", "rejected"):
        return await c.answer(f"Already {rec['status']}.", show_alert=True)
    rec["status"] = "approved"
    rec["by"] = c.from_user.id
    uid = rec["uid"]
    u = user(uid)
    if rec.get("kind") == "wallet":
        u["wallet"] = round(float(u.get("wallet", 0) or 0) + float(rec.get("amount", 0) or 0), 2)
        save(); save_cfg()
        try:
            await c.bot.send_message(uid, f"Wallet recharge approved. ₹{float(rec['amount']):.2f} has been added. New balance: ₹{u['wallet']:.2f}.")
        except Exception as e:
            print("wallet notification error:", e)
        await _finish_admin_msg(c, f"\n\nApproved by {html.escape(c.from_user.full_name)}")
        return await c.answer("Wallet credited after manual verification.")
    now = time.time()
    until = None
    if rec.get("days"):
        cur = u.get("premium_until")
        if u["premium"] and not cur:
            until = None  # already lifetime premium, keep it
        else:
            base = max(now, cur) if (u["premium"] and cur) else now
            until = base + rec["days"] * 86400
    if str(rec.get("accounts", "")).isdigit():
        u["acc_limit"] = max(int(rec["accounts"]), int(u.get("acc_limit") or 0))
    await set_premium(uid, True, until=until)
    save_cfg()
    when = (f" till <b>{time.strftime('%d %b %Y', time.localtime(until))}</b>" if until else "")
    try:
        await c.bot.send_message(
            uid, f"{ce('check', '🎉')} <b>Payment approved!</b>\nPremium <b>{html.escape(rec['title'])}</b> "
                 f"is now active{when}. Thank you 💎", parse_mode="HTML")
    except Exception as e:
        print("notify user error:", e)
    await _finish_admin_msg(c, f"\n\n✅ Approved by {html.escape(c.from_user.full_name)}")
    await c.answer("Approved ✅")


@router.callback_query(F.data.startswith("payno:"))
async def pay_no(c: CallbackQuery):
    if not is_admin(c.from_user.id):
        return await c.answer()
    rec = cfg["payments"].get(c.data.split(":")[1])
    if not rec:
        return await c.answer("Order not found.", show_alert=True)
    if rec["status"] in ("approved", "rejected"):
        return await c.answer(f"Already {rec['status']}.", show_alert=True)
    rec["status"] = "rejected"
    rec["by"] = c.from_user.id
    save_cfg()
    try:
        await c.bot.send_message(
            rec["uid"], f"{ce('cross', '❌')} Your payment for <b>{html.escape(rec['title'])}</b> "
                        "could not be verified. Please contact the admin.", parse_mode="HTML")
    except Exception as e:
        print("notify user error:", e)
    await _finish_admin_msg(c, f"\n\n❌ Rejected by {html.escape(c.from_user.full_name)}")
    await c.answer("Rejected")


async def premium_expiry_watch():
    while True:
        await asyncio.sleep(600)
        now = time.time()
        for uid, u in list(db.items()):
            until = u.get("premium_until")
            if u.get("premium") and until and now > until:
                try:
                    await set_premium(int(uid), False)
                except Exception as e:
                    print("expiry error:", e)
                if BOT_INSTANCE:
                    try:
                        await BOT_INSTANCE.send_message(
                            int(uid), "⏰ Your premium plan has expired. Tap Go Premium to renew.")
                    except Exception:
                        pass


# ----- admin: UPI settings -----
def upi_screen():
    upi = cfg.get("upi") or {}
    if upi.get("id"):
        body = (f"UPI ID: <code>{html.escape(upi['id'])}</code>\n"
                f"Name: <b>{html.escape(upi.get('name') or '-')}</b>")
    else:
        body = "<i>No UPI set yet — users can't pay until you add one.</i>"
    b = KB()
    b.button(text="✏️ Set UPI", callback_data="adm_upi_set")
    if upi.get("id"):
        b.button(text="🗑 Remove UPI", callback_data="adm_upi_del")
    b.button(text="⬅️ Back", callback_data="adm_home")
    b.adjust(1)
    return f"{ce('bulb', '💳')} <b>{sc('UPI PAYMENTS')}</b> (₹ INR)\n\n{body}", b.as_markup()


@router.callback_query(F.data == "adm_upi")
async def adm_upi(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.clear()
    await edit(c, *upi_screen())


@router.callback_query(F.data == "adm_upi_set")
async def adm_upi_set(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.set_state(AdminSt.upi)
    await edit(c, "💳 <b>Set UPI</b>\n\nSend: <code>upi_id | Payee Name</code>\n"
                  "Example: <code>yourname@okhdfcbank | Ads Manager</code>",
               adm_back("adm_upi"))


@router.message(AdminSt.upi)
async def got_upi(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    parts = [x.strip() for x in (m.text or "").split("|")]
    upi_id = parts[0] if parts else ""
    if not re.fullmatch(r"[A-Za-z0-9.\-_]{2,}@[A-Za-z0-9]{2,}", upi_id):
        return await m.answer("❌ Invalid UPI ID. Example: yourname@okhdfcbank | Ads Manager",
                              reply_markup=adm_back("adm_upi"))
    cfg["upi"] = {"id": upi_id, "name": (parts[1] if len(parts) > 1 and parts[1] else "Ads Manager")}
    save_cfg()
    await state.clear()
    await m.answer(f"{ce('check', '✅')} UPI saved.", parse_mode="HTML")
    text, kb = upi_screen()
    await m.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data == "adm_upi_del")
async def adm_upi_del(c: CallbackQuery):
    if not is_admin(c.from_user.id):
        return await c.answer()
    cfg["upi"] = {}
    save_cfg()
    await c.answer("UPI removed ✅")
    await edit(c, *upi_screen())


# ---------- force-join middleware ----------
class ForceJoin(BaseMiddleware):
    """Everyone except admins must join the configured force channels."""

    async def __call__(self, handler, event, data):
        u = data.get("event_from_user")
        if not u or is_admin(u.id) or not cfg["channels"]:
            return await handler(event, data)
        if isinstance(event, CallbackQuery) and event.data == "check_join":
            return await handler(event, data)
        missing = await missing_channels(data["bot"], u.id)
        if not missing:
            return await handler(event, data)
        text, kb = join_prompt(missing)
        if isinstance(event, CallbackQuery):
            await event.answer("Please join the channels first.", show_alert=True)
            await event.message.answer(text, reply_markup=kb)
        else:
            await event.answer(text, reply_markup=kb)


class BanTrack(BaseMiddleware):
    """Remembers each user's name/username and blocks banned users."""

    async def __call__(self, handler, event, data):
        fu = data.get("event_from_user")
        if fu and not fu.is_bot:
            rec = db.get(str(fu.id))
            if rec is None and isinstance(event, (Message, CallbackQuery)):
                rec = user(fu.id)
            if rec is not None:
                nm, un = fu.full_name, fu.username or ""
                if rec.get("name") != nm or rec.get("username") != un:
                    rec["name"], rec["username"] = nm, un
                    save()
            if rec and rec.get("banned") and not is_admin(fu.id):
                if isinstance(event, CallbackQuery):
                    await event.answer("🚫 You are banned.", show_alert=True)
                else:
                    await event.answer("🚫 You are banned from this bot.")
                return
        return await handler(event, data)


router.message.middleware(BanTrack())
router.callback_query.middleware(BanTrack())
router.message.middleware(ForceJoin())
router.callback_query.middleware(ForceJoin())


async def missing_channels(bot: Bot, uid: int) -> list[dict]:
    out = []
    for ch in cfg["channels"]:
        try:
            mem = await bot.get_chat_member(ch["id"], uid)
            if mem.status in ("left", "kicked"):
                out.append(ch)
        except Exception:
            pass  # don't block the user if the bot lost access to the channel
    return out


def join_prompt(missing: list[dict]):
    b = KB()
    for ch in missing:
        b.button(text=f"Join {ch['title']}", url=ch["link"])
    b.button(text="✅ Joined", callback_data="check_join")
    b.adjust(1)
    return "🔒 Please join these channels to use the bot:", b.as_markup()


@router.callback_query(F.data == "check_join")
async def check_join(c: CallbackQuery, bot: Bot):
    if await missing_channels(bot, c.from_user.id):
        return await c.answer("❌ You still haven't joined all the channels.", show_alert=True)
    await c.answer("✅ Verified")
    await show_dash(c, c.from_user.id)


# ---------- admin panel ----------
def adm_back(to="adm_home"):
    b = KB()
    b.button(text="⬅️ Back", callback_data=to)
    return b.as_markup()


def admin_text() -> str:
    premium = sum(1 for u in db.values() if u["premium"])
    running = sum(1 for u in db.values() if u["running"])
    return (
        f"{ce('shield', '🛠')} <b>{sc('ADMIN PANEL')}</b>\n\n"
        f"{ce('eyes', '•')} Total users: <i>{len(db)}</i>\n"
        f"{ce('diamond', '•')} Premium users: <i>{premium}</i>\n"
        f"{ce('bolt', '•')} Ads running: <i>{running}</i>\n"
        f"{ce('lock', '•')} Force channels: <i>{len(cfg['channels'])}</i>\n"
        f"{ce('crown', '•')} Admins: <i>{len(cfg['admins']) + 1}</i>"
    )


def admin_kb(uid: int):
    b = KB()
    b.button(text="📢 Channels", callback_data="adm_ch")
    if is_owner(uid):
        b.button(text="👮 Admins", callback_data="adm_ad")
    b.button(text="📣 Broadcast", callback_data="adm_bc")
    b.button(text="💎 Plans", callback_data="adm_plans")
    b.button(text="💳 UPI", callback_data="adm_upi")
    b.button(text="🎟 Create Redeem Code", callback_data="adm_code")
    b.button(text="🎁 Grant Premium", callback_data="adm_grant")
    b.button(text="🚫 Remove Premium", callback_data="adm_remove")
    b.button(text="👤 User Details", callback_data="adm_user")
    b.button(text="👥 All Users", callback_data="adm_users")
    b.button(text="⬅️ Dashboard", callback_data="home")
    if is_owner(uid):
        b.adjust(2, 2, 2, 2, 2, 1)
    else:
        b.adjust(1, 2, 2, 2, 2, 1)
    return b.as_markup()


async def edit(c: CallbackQuery, text: str, kb):
    try:
        await c.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    except Exception:
        pass
    await c.answer()


@router.message(Command("admin"))
async def admin_cmd(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    await state.clear()
    await m.answer(admin_text(), reply_markup=admin_kb(m.from_user.id), parse_mode="HTML")


@router.callback_query(F.data == "adm_home")
async def adm_home(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.clear()
    await edit(c, admin_text(), admin_kb(c.from_user.id))


# ----- admin: wallet redeem codes -----
@router.callback_query(F.data == "adm_code")
async def adm_code(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id): return await c.answer()
    await state.set_state(AdminSt.code)
    await edit(c, "<b>CREATE REDEEM CODE</b>\n\nSend: <code>CODE | AMOUNT</code>\nExample: <code>WELCOME50 | 50</code>", adm_back("adm_home"))


@router.message(AdminSt.code)
async def got_redeem_code(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id): return
    parts = [x.strip() for x in (m.text or "").split("|")]
    if len(parts) != 2 or not re.fullmatch(r"[A-Za-z0-9_-]{4,32}", parts[0]):
        return await m.answer("Format: CODE | AMOUNT (code 4–32 letters/numbers).")
    try:
        amount = round(float(parts[1]), 2)
        if not 1 <= amount <= 100000: raise ValueError
    except ValueError:
        return await m.answer("Enter a valid amount between ₹1 and ₹100000.")
    code = parts[0].upper(); cfg.setdefault("redeem_codes", {})
    if code in cfg["redeem_codes"]:
        return await m.answer("That code already exists. Send a different code.")
    cfg["redeem_codes"][code] = {"amount": amount, "used": False, "created_by": m.from_user.id, "ts": time.time()}
    save_cfg(); await state.clear()
    await m.answer(f"Redeem code <code>{html.escape(code)}</code> created for ₹{amount:.2f}.", parse_mode="HTML")
    await m.answer(admin_text(), reply_markup=admin_kb(m.from_user.id), parse_mode="HTML")


# ----- channels (multiple force-join channels) -----
def ch_screen():
    if cfg["channels"]:
        lines = "\n".join(f"{i}. {ch['title']}  <code>{ch['id']}</code>"
                          for i, ch in enumerate(cfg["channels"], 1))
    else:
        lines = "<i>No force channels configured yet.</i>"
    text = f"📢 <b>Force Channels</b>\n\n{lines}"
    b = KB()
    b.button(text="➕ Add channel", callback_data="ch_add")
    for ch in cfg["channels"]:
        b.button(text=f"❌ {ch['title']}", callback_data=f"chdel:{ch['id']}")
    b.button(text="⬅️ Back", callback_data="adm_home")
    b.adjust(1)
    return text, b.as_markup()


@router.callback_query(F.data == "adm_ch")
async def adm_ch(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.clear()
    await edit(c, *ch_screen())


@router.callback_query(F.data == "ch_add")
async def ch_add(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.set_state(AdminSt.channel)
    await edit(c,
        "➕ <b>Add channel</b>\n\n"
        "1. Make the bot an <b>admin</b> in that channel.\n"
        "2. Send the channel's <code>@username</code> / numeric ID, "
        "or forward any message from it here.",
        adm_back("adm_ch"))


@router.message(AdminSt.channel)
async def got_channel(m: Message, state: FSMContext, bot: Bot):
    if not is_admin(m.from_user.id):
        return
    origin_chat = getattr(m.forward_origin, "chat", None)
    if origin_chat:
        ref = origin_chat.id
    else:
        t = (m.text or "").strip()
        if t.lstrip("-").isdigit():
            ref = int(t)
        else:
            ref = "@" + t.split("t.me/")[-1].lstrip("@")
    try:
        chat = await bot.get_chat(ref)
        me = await bot.get_me()
        mem = await bot.get_chat_member(chat.id, me.id)
        if mem.status not in ("administrator", "creator"):
            raise ValueError("Make the bot an admin in that channel first.")
        link = (f"https://t.me/{chat.username}" if chat.username
                else await bot.export_chat_invite_link(chat.id))
    except Exception as e:
        return await m.answer(f"❌ {e}", reply_markup=adm_back("adm_ch"))
    if any(ch["id"] == chat.id for ch in cfg["channels"]):
        return await m.answer("This channel is already added.", reply_markup=adm_back("adm_ch"))
    cfg["channels"].append({"id": chat.id, "title": chat.title or str(chat.id), "link": link})
    save_cfg()
    await state.clear()
    await m.answer("✅ Channel added.")
    text, kb = ch_screen()
    await m.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data.startswith("chdel:"))
async def ch_del(c: CallbackQuery):
    if not is_admin(c.from_user.id):
        return await c.answer()
    cid = int(c.data.split(":")[1])
    cfg["channels"] = [ch for ch in cfg["channels"] if ch["id"] != cid]
    save_cfg()
    await c.answer("Channel removed ✅")
    await edit(c, *ch_screen())


# ----- broadcast -----
class BC(StatesGroup):
    accounts = State()
    bot_users = State()


def bc_menu_kb():
    b = KB()
    b.button(text="📤 Broadcast to all accounts", callback_data="bc_acc")
    b.button(text="📨 Broadcast to bot users", callback_data="bc_bot")
    b.button(text="⬅️ Back", callback_data="adm_home")
    b.adjust(1)
    return b.as_markup()


@router.callback_query(F.data == "adm_bc")
async def adm_bc(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.clear()
    await edit(c,
        f"{ce('mega', '📣')} <b>{sc('BROADCAST')}</b>\n\n"
        "• <b>All accounts</b>: sends through every hosted account to all of "
        "its chats, joined groups, and channels.\n"
        "• <b>Bot users</b>: sends to every user of this bot.\n\n"
        f"{ce('diamond', '💎')} Premium/custom emoji in your message will only "
        "render in premium style on hosted accounts that themselves have "
        "Telegram Premium; other accounts send a plain emoji instead.",
        bc_menu_kb())


@router.callback_query(F.data == "bc_acc")
async def bc_acc(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.set_state(BC.accounts)
    await edit(c, "📤 Send the message to broadcast through the hosted accounts "
                   "(text/photo/video with caption — premium emoji supported).",
               adm_back("adm_bc"))


@router.message(BC.accounts)
async def do_bc_accounts(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    await state.clear()
    ents = msg_entities(m)
    text = m.text or m.caption or ""
    status = await m.answer(
        f"{ce('bolt', '⏳')} {sc('BROADCAST STARTED')}...", parse_mode="HTML")
    sent = failed = 0
    premium_hits = 0
    seen_clients = set()
    for uid, u in db.items():
        for acc in u["accounts"]:
            key = f"{uid}:{acc['phone']}"
            if key in seen_clients:
                continue
            seen_clients.add(key)
            try:
                tc = await get_client(int(uid), acc)
                prem = await account_is_premium(tc, key)
                tl_ents = to_tl_entities(ents, prem)
                if prem and tl_ents:
                    premium_hits += 1
                dialogs = [d async for d in tc.iter_dialogs()
                          if d.is_group or d.is_channel or d.is_user]
            except Exception as e:
                print("broadcast client error:", e)
                continue
            for d in dialogs:
                try:
                    if m.photo:
                        await tc.send_file(d.entity, m.photo[-1].file_id, caption=text,
                                          caption_formatting_entities=tl_ents or None)
                    elif m.video:
                        await tc.send_file(d.entity, m.video.file_id, caption=text,
                                          caption_formatting_entities=tl_ents or None)
                    else:
                        await tc.send_message(d.entity, text, formatting_entities=tl_ents or None)
                    sent += 1
                except FloodWaitError as e:
                    await asyncio.sleep(min(e.seconds, 60) + 2)
                    failed += 1
                except Exception:
                    failed += 1
                await asyncio.sleep(random.uniform(1.5, 4))
    emoji_note = (f"\n{ce('star', '✨')} Premium emoji style active on "
                  f"{premium_hits} account(s)") if premium_hits else ""
    await status.edit_text(
        f"{ce('check', '✅')} <b>{sc('ACCOUNTS BROADCAST DONE')}</b>\n"
        f"Sent: {sent} | Failed: {failed}{emoji_note}", parse_mode="HTML")
    await m.answer(admin_text(), reply_markup=admin_kb(m.from_user.id), parse_mode="HTML")


@router.callback_query(F.data == "bc_bot")
async def bc_bot(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.set_state(BC.bot_users)
    await edit(c, "📨 Send the message to broadcast to every bot user.",
               adm_back("adm_bc"))


@router.message(BC.bot_users)
async def do_bc_users(m: Message, state: FSMContext, bot: Bot):
    if not is_admin(m.from_user.id):
        return
    await state.clear()
    status = await m.answer("⏳ Broadcast starting...")
    sent = failed = 0
    for uid in list(db.keys()):
        try:
            await bot.copy_message(int(uid), m.chat.id, m.message_id)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    await status.edit_text(f"✅ Bot-users broadcast done.\nSent: {sent} | Failed: {failed}")
    await m.answer(admin_text(), reply_markup=admin_kb(m.from_user.id), parse_mode="HTML")


# ----- premium plans -----
def plans_screen():
    if cfg["plans"]:
        lines = "\n".join(
            f"{i}. <b>{html.escape(p['title'])}</b> — {plan_price_txt(p)} / "
            f"{html.escape(str(p['duration']))} ({html.escape(str(p['accounts']))} accounts)"
            for i, p in enumerate(cfg["plans"], 1)
        )
    else:
        lines = "<i>No plans configured yet.</i>"
    text = f"{ce('diamond', '💎')} <b>{sc('PREMIUM PLANS')}</b>\n\n{lines}"
    b = KB()
    b.button(text="➕ Add plan", callback_data="pl_add")
    for i, p in enumerate(cfg["plans"]):
        b.button(text=f"❌ {p['title']}", callback_data=f"pldel:{i}")
    b.button(text="⬅️ Back", callback_data="adm_home")
    b.adjust(1)
    return text, b.as_markup()


@router.callback_query(F.data == "adm_plans")
async def adm_plans(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.clear()
    await edit(c, *plans_screen())


@router.callback_query(F.data == "pl_add")
async def pl_add(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.set_state(PlanSt.add)
    await edit(c,
        "➕ <b>Add plan</b> (price in ₹ INR)\n\nFormat: <code>Title | Price | Duration | Accounts</code>\n"
        "Example: <code>1 Month | 99 | 30 days | 5</code>",
        adm_back("adm_plans"))


@router.message(PlanSt.add)
async def got_plan(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    parts = [x.strip() for x in (m.text or "").split("|")]
    if len(parts) != 4:
        return await m.answer("❌ Bad format. Example: 1 Month | 99 | 30 days | 5",
                              reply_markup=adm_back("adm_plans"))
    title, price, duration, accounts = parts
    try:
        price_val = float(price.replace("₹", "").replace(",", "").strip())
        assert price_val > 0 and accounts.isdigit()
    except Exception:
        return await m.answer("❌ Price must be a number in ₹ (e.g. 99) and Accounts a whole number.",
                              reply_markup=adm_back("adm_plans"))
    cfg["plans"].append({"title": title, "price": f"{price_val:g}", "duration": duration,
                         "accounts": accounts})
    save_cfg()
    await state.clear()
    await m.answer(f"{ce('check', '✅')} Plan added.", parse_mode="HTML")
    text, kb = plans_screen()
    await m.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data.startswith("pldel:"))
async def pl_del(c: CallbackQuery):
    if not is_admin(c.from_user.id):
        return await c.answer()
    idx = int(c.data.split(":")[1])
    if 0 <= idx < len(cfg["plans"]):
        cfg["plans"].pop(idx)
        save_cfg()
    await c.answer("Plan removed ✅")
    await edit(c, *plans_screen())


# ----- grant / remove premium -----
@router.callback_query(F.data == "adm_grant")
async def adm_grant(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.set_state(AdminSt.grant)
    await edit(c,
        f"{ce('diamond', '🎁')} <b>{sc('GRANT PREMIUM')}</b>\n\n"
        "Send the user's numeric ID, or forward any message from them.",
        adm_back("adm_home"))


@router.message(AdminSt.grant)
async def got_grant(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    uid = _resolve_uid(m)
    if uid is None:
        return await m.answer("❌ Send a numeric ID or forward a message.",
                              reply_markup=adm_back("adm_home"))
    await set_premium(uid, True)
    await state.clear()
    await m.answer(f"{ce('check', '✅')} User <code>{uid}</code> granted premium "
                   "(watermark removed).", parse_mode="HTML")
    await m.answer(admin_text(), reply_markup=admin_kb(m.from_user.id), parse_mode="HTML")


@router.callback_query(F.data == "adm_remove")
async def adm_remove(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.set_state(AdminSt.remove)
    await edit(c,
        f"{ce('cross', '🚫')} <b>{sc('REMOVE PREMIUM')}</b>\n\n"
        "Send the user's numeric ID, or forward any message from them.",
        adm_back("adm_home"))


@router.message(AdminSt.remove)
async def got_remove(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    uid = _resolve_uid(m)
    if uid is None:
        return await m.answer("❌ Send a numeric ID or forward a message.",
                              reply_markup=adm_back("adm_home"))
    await set_premium(uid, False)
    await state.clear()
    await m.answer(f"{ce('check', '✅')} User <code>{uid}</code>'s premium removed "
                   "(watermark re-applied).", parse_mode="HTML")
    await m.answer(admin_text(), reply_markup=admin_kb(m.from_user.id), parse_mode="HTML")


# ----- user details lookup -----
@router.callback_query(F.data == "adm_user")
async def adm_user(c: CallbackQuery, state: FSMContext):
    if not is_admin(c.from_user.id):
        return await c.answer()
    await state.set_state(AdminSt.lookup)
    await edit(c,
        f"{ce('person', '👤')} <b>{sc('USER DETAILS')}</b>\n\n"
        "Send the user's numeric Telegram ID to look up.",
        adm_back("adm_home"))


@router.message(AdminSt.lookup)
async def got_lookup(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    uid = _resolve_uid(m)
    if uid is None or str(uid) not in db:
        await state.clear()
        return await m.answer("❌ No data for that ID (user hasn't used the bot, "
                              "or the ID is invalid).", reply_markup=adm_back("adm_home"))
    await state.clear()
    await m.answer(user_panel_text(uid), reply_markup=user_panel_kb(uid, -1), parse_mode="HTML")


# ----- admins (owner only) -----
def ad_screen():
    lines = [f"👑 <code>{ADMIN_ID}</code> (owner)"]
    lines += [f"• <code>{a}</code>" for a in cfg["admins"]]
    text = "👮 <b>Admins</b>\n\n" + "\n".join(lines)
    b = KB()
    b.button(text="➕ Add admin", callback_data="ad_add")
    for a in cfg["admins"]:
        b.button(text=f"❌ {a}", callback_data=f"addel:{a}")
    b.button(text="⬅️ Back", callback_data="adm_home")
    b.adjust(1)
    return text, b.as_markup()


@router.callback_query(F.data == "adm_ad")
async def adm_ad(c: CallbackQuery, state: FSMContext):
    if not is_owner(c.from_user.id):
        return await c.answer("Only the owner can manage admins.", show_alert=True)
    await state.clear()
    await edit(c, *ad_screen())


@router.callback_query(F.data == "ad_add")
async def ad_add(c: CallbackQuery, state: FSMContext):
    if not is_owner(c.from_user.id):
        return await c.answer()
    await state.set_state(AdminSt.admin)
    await edit(c,
        "➕ <b>Add admin</b>\n\nSend the user's numeric ID, or forward a message from them.",
        adm_back("adm_ad"))


@router.message(AdminSt.admin)
async def got_admin(m: Message, state: FSMContext):
    if not is_owner(m.from_user.id):
        return
    new = _resolve_uid(m)
    if new is None:
        return await m.answer("❌ Send a numeric ID or forward a message.",
                              reply_markup=adm_back("adm_ad"))
    if new == ADMIN_ID or new in cfg["admins"]:
        return await m.answer("This user is already an admin.", reply_markup=adm_back("adm_ad"))
    cfg["admins"].append(new)
    save_cfg()
    await state.clear()
    await m.answer("✅ Admin added.")
    text, kb = ad_screen()
    await m.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data.startswith("addel:"))
async def ad_del(c: CallbackQuery):
    if not is_owner(c.from_user.id):
        return await c.answer()
    aid = int(c.data.split(":")[1])
    cfg["admins"] = [a for a in cfg["admins"] if a != aid]
    save_cfg()
    await c.answer("Admin removed ✅")
    await edit(c, *ad_screen())


# ====================================================================
#  USER: MY ACCOUNTS  (users manage their own hosted accounts here)
# ====================================================================
class MyAcc(StatesGroup):
    rename = State()
    bio = State()


def myacc_screen(uid: int):
    u = user(uid)
    text = (
        f"{ce('person', '📱')} <b>{sc('MY ACCOUNTS')}</b>\n\n"
        f"Hosted accounts: <i>{len(u['accounts'])}/{acc_limit(u)}</i>\n"
        f"Plan: <i>{plan_label(u)}</i>\n\n"
        + ("Select an account:" if u["accounts"] else "No accounts added yet.")
    )
    b = KB()
    for i, acc in enumerate(u["accounts"]):
        b.button(text=f"{i + 1}. {acc['phone']}", callback_data=f"ma:{i}")
    if len(u["accounts"]) < acc_limit(u):
        b.button(text="➕ Add account", callback_data="add")
    b.button(text=f"🚫 Blocked groups ({len(u.get('blocked') or {})})", callback_data="blk")
    b.button(text="⬅️ Back", callback_data="home")
    b.adjust(1)
    return text, b.as_markup()


@router.callback_query(F.data == "myacc")
async def my_accounts(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await show(c, *myacc_screen(c.from_user.id))


async def my_account_view(uid: int, i: int):
    acc = user(uid)["accounts"][i]
    try:
        tc = await get_client(uid, acc)
        me = await tc.get_me()
        full = await tc(GetFullUserRequest("me"))
        info = (
            f"Name: <b>{html.escape(((me.first_name or '') + ' ' + (me.last_name or '')).strip())}</b>\n"
            f"Username: {('@' + me.username) if me.username else '—'}\n"
            f"Telegram Premium: {'💎 yes' if getattr(me, 'premium', False) else 'no'}\n"
            f"Bio: <i>{html.escape((full.full_user.about or '—')[:100])}</i>\n"
        )
    except Exception as e:
        info = f"⚠️ Could not load live info (session expired?): <code>{html.escape(str(e)[:80])}</code>\n"
    text = (
        f"{ce('person', '📱')} <b>{sc('ACCOUNT')}</b> #{i + 1}\n\n"
        f"Phone: <code>{html.escape(acc['phone'])}</code>\n{info}"
        + (f"{ce('lock', '🔒')} Free plan watermark: on" if acc.get("watermarked")
           else f"{ce('check', '✅')} No watermark")
    )
    b = KB()
    b.button(text="✏️ Change name", callback_data=f"man:{i}")
    b.button(text="📝 Change bio", callback_data=f"mab:{i}")
    b.button(text="💾 Session backup", callback_data=f"mas:{i}")
    b.button(text="🗑 Remove account", callback_data=f"mad:{i}")
    b.button(text="⬅️ Back", callback_data="myacc")
    b.adjust(2, 2, 1)
    return text, b.as_markup()


def _my_acc_ok(uid: int, i: int) -> bool:
    return 0 <= i < len(user(uid)["accounts"])


def my_back(i: int):
    b = KB()
    b.button(text="⬅️ Back", callback_data=f"ma:{i}")
    return b.as_markup()


@router.callback_query(F.data.startswith("ma:"))
async def my_account(c: CallbackQuery, state: FSMContext):
    await state.clear()
    i = int(c.data.split(":")[1])
    if not _my_acc_ok(c.from_user.id, i):
        return await c.answer("Account not found.", show_alert=True)
    await c.answer("Loading…")
    text, kb = await my_account_view(c.from_user.id, i)
    await show(c, text, kb)


@router.callback_query(F.data.startswith("man:"))
async def my_rename(c: CallbackQuery, state: FSMContext):
    i = int(c.data.split(":")[1])
    if not _my_acc_ok(c.from_user.id, i):
        return await c.answer("Account not found.", show_alert=True)
    await state.set_state(MyAcc.rename)
    await state.update_data(i=i)
    note = ("\n<i>On the free plan your last name keeps the watermark — it will be applied "
            "once you get premium.</i>"
            if user(c.from_user.id)["accounts"][i].get("watermarked") else "")
    await show(c, "✏️ <b>Change name</b>\n\nFormat: <code>First | Last</code>\n"
                  f"First name only: <code>First</code>{note}", my_back(i))


@router.message(MyAcc.rename)
async def my_rename_do(m: Message, state: FSMContext):
    uid = m.from_user.id
    i = (await state.get_data()).get("i", 0)
    if not _my_acc_ok(uid, i) or not (m.text or "").strip():
        await state.clear()
        return await m.answer("❌ Something went wrong, please try again.", reply_markup=back_kb())
    parts = [p.strip() for p in m.text.split("|")]
    first, last = parts[0], (parts[1] if len(parts) > 1 else None)
    if not first:
        return await m.answer("❌ First name cannot be empty.")
    acc = user(uid)["accounts"][i]
    try:
        tc = await get_client(uid, acc)
        kw = {"first_name": first}
        if last is not None:
            acc["orig_last_name"] = last
            if not acc.get("watermarked"):
                kw["last_name"] = last
        await tc(UpdateProfileRequest(**kw))
        save()
        res = "✅ Name updated."
    except Exception as e:
        res = f"❌ Failed: {e}"
    await state.clear()
    await m.answer(res)
    text, kb = await my_account_view(uid, i)
    await m.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data.startswith("mab:"))
async def my_bio(c: CallbackQuery, state: FSMContext):
    i = int(c.data.split(":")[1])
    if not _my_acc_ok(c.from_user.id, i):
        return await c.answer("Account not found.", show_alert=True)
    await state.set_state(MyAcc.bio)
    await state.update_data(i=i)
    note = ("\n<i>On the free plan your bio keeps the watermark — it will be applied once you get premium.</i>"
            if user(c.from_user.id)["accounts"][i].get("watermarked") else "")
    await show(c, "📝 <b>Change bio</b>\n\nSend the new bio (max 70 chars). "
                  f"Send <code>-</code> to clear it.{note}", my_back(i))


@router.message(MyAcc.bio)
async def my_bio_do(m: Message, state: FSMContext):
    uid = m.from_user.id
    i = (await state.get_data()).get("i", 0)
    if not _my_acc_ok(uid, i) or not (m.text or "").strip():
        await state.clear()
        return await m.answer("❌ Something went wrong, please try again.", reply_markup=back_kb())
    about = "" if m.text.strip() == "-" else m.text.strip()[:70]
    acc = user(uid)["accounts"][i]
    try:
        acc["orig_about"] = about
        if not acc.get("watermarked"):
            tc = await get_client(uid, acc)
            await tc(UpdateProfileRequest(about=about))
        save()
        res = "✅ Bio updated."
    except Exception as e:
        res = f"❌ Failed: {e}"
    await state.clear()
    await m.answer(res)
    text, kb = await my_account_view(uid, i)
    await m.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data.startswith("mas:"))
async def my_session(c: CallbackQuery):
    i = int(c.data.split(":")[1])
    uid = c.from_user.id
    if not _my_acc_ok(uid, i):
        return await c.answer("Account not found.", show_alert=True)
    acc = user(uid)["accounts"][i]
    data = f"phone: {acc['phone']}\nsession:\n{acc['session']}\n".encode()
    await c.message.answer_document(
        BufferedInputFile(data, f"session_{acc['phone']}.txt"),
        caption="💾 Your session backup.\n⚠️ Do not share it with anyone — "
                "it gives full access to the account.")
    await c.answer("Sent ✅")


@router.callback_query(F.data.startswith("mad:"))
async def my_acc_del(c: CallbackQuery):
    i = int(c.data.split(":")[1])
    if not _my_acc_ok(c.from_user.id, i):
        return await c.answer("Account not found.", show_alert=True)
    b = KB()
    b.button(text="✅ Yes, remove it", callback_data=f"mady:{i}")
    b.button(text="⬅️ Cancel", callback_data=f"ma:{i}")
    b.adjust(1)
    await show(c, "🗑 <b>Remove this account?</b>\n\nThe account will be removed from the bot.", b.as_markup())


@router.callback_query(F.data.startswith("mady:"))
async def my_acc_del_yes(c: CallbackQuery):
    uid = c.from_user.id
    i = int(c.data.split(":")[1])
    if not _my_acc_ok(uid, i):
        return await c.answer("Account not found.", show_alert=True)
    u = user(uid)
    acc = u["accounts"].pop(i)
    key = f"{uid}:{acc['phone']}"
    tc = clients.pop(key, None)
    if tc:
        try:
            if acc.get("watermarked"):
                await remove_watermark(tc, acc)
            await tc.disconnect()
        except Exception as e:
            print("remove account error:", e)
    _premium_cache.pop(key, None)
    if not u["accounts"]:
        u["running"] = False
    save()
    await c.answer("Account removed ✅")
    await show(c, *myacc_screen(uid))


# ====================================================================

# ---------- blocked groups (auto-skipped because of mute / ban / warn) ----------
def blocked_screen(uid: int):
    blocked = user(uid).setdefault("blocked", {})
    items = sorted(blocked.items(), key=lambda kv: kv[1].get("ts", 0), reverse=True)
    lines = [f"• <code>{html.escape(v['title'][:35])}</code> (…{html.escape(k.split('|')[0][-4:])})"
             f"\n   <i>{html.escape(v['reason'][:70])}</i>" for k, v in items[:15]]
    text = (
        f"🚫 <b>{sc('BLOCKED GROUPS')}</b>\n\n"
        "Groups where an account was muted, banned, restricted or warned. "
        "Ads are not sent to these groups anymore.\n\n"
        + ("\n".join(lines) if lines else "<i>None - all groups are active.</i>")
        + (f"\n… and {len(items) - 15} more" if len(items) > 15 else "")
    )
    b = KB()
    if items:
        b.button(text="🧹 Clear list (retry all)", callback_data="blk_clear")
    b.button(text="⬅️ Back", callback_data="myacc")
    b.adjust(1)
    return text, b.as_markup()


@router.callback_query(F.data == "blk")
async def blocked_groups(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await show(c, *blocked_screen(c.from_user.id))


@router.callback_query(F.data == "blk_clear")
async def blocked_clear(c: CallbackQuery):
    user(c.from_user.id)["blocked"] = {}
    save()
    await c.answer("Blocked list cleared ✅")
    await show(c, *blocked_screen(c.from_user.id))


# ====================================================================
#  ADMIN: ALL USERS  (list + per-user management + session backup)
# ====================================================================
PAGE_SIZE = 10
SESSION_OWNER_ONLY = True   # set to False to let every admin take session backups


class UserSt(StatesGroup):
    dm = State()
    rename = State()
    bio = State()


def _adm(c) -> bool:
    return is_admin(c.from_user.id)


def _uname(uid: str, u: dict) -> str:
    return (u.get("name") or "").strip() or uid


def users_page_screen(page: int):
    ids = list(reversed(list(db.keys())))          # newest first
    total = len(ids)
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(page, pages - 1))
    chunk = ids[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]
    banned = sum(1 for u in db.values() if u.get("banned"))
    text = (
        f"{ce('eyes', '👥')} <b>{sc('ALL USERS')}</b>\n\n"
        f"Total: <i>{total}</i> | Banned: <i>{banned}</i>\n"
        f"Page <i>{page + 1}/{pages}</i> — select a user:"
    )
    b = KB()
    for uid in chunk:
        u = db[uid]
        flag = "🚫" if u.get("banned") else ("💎" if u.get("premium") else "👤")
        b.button(text=f"{flag} {_uname(uid, u)[:22]} · {uid}", callback_data=f"uv:{uid}:{page}")
    sizes = [1] * len(chunk)
    nav = 0
    if page > 0:
        b.button(text="⬅️ Prev", callback_data=f"au:{page - 1}")
        nav += 1
    if page < pages - 1:
        b.button(text="Next ➡️", callback_data=f"au:{page + 1}")
        nav += 1
    if nav:
        sizes.append(nav)
    b.button(text="💾 Backup all sessions", callback_data="bk_all")
    b.button(text="⬅️ Back", callback_data="adm_home")
    sizes += [1, 1]
    b.adjust(*sizes)
    return text, b.as_markup()


def user_panel_text(uid: int) -> str:
    u = db[str(uid)]
    ar = u.get("autoreply") or {"on": False, "text": None}
    ad = u.get("ad") or {}
    until = u.get("premium_until")
    plan = "premium 💎" if u.get("premium") else "free"
    if u.get("premium") and until:
        plan += f" (till {time.strftime('%d %b %Y', time.localtime(until))})"
    uname = f"@{u['username']}" if u.get("username") else "—"
    ad_prev = (ad.get("text", "")[:80] + ("…" if len(ad.get("text", "")) > 80 else "")) if ad else ""
    acc_lines = []
    for i, acc in enumerate(u["accounts"], 1):
        wm = "🔒 wm" if acc.get("watermarked") else "clean"
        acc_lines.append(f"  {i}. <code>{html.escape(acc['phone'])}</code> — {wm}")
    accs = "\n".join(acc_lines) if acc_lines else "  <i>none</i>"
    return (
        f"{ce('person', '👤')} <b>{sc('USER DETAILS')}</b>\n\n"
        f"Name: <b>{html.escape(_uname(str(uid), u))}</b>\n"
        f"Username: {html.escape(uname)}\n"
        f"ID: <code>{uid}</code>\n"
        f"Status: <b>{'🚫 BANNED' if u.get('banned') else '✅ active'}</b>\n"
        f"Plan: <b>{plan}</b>\n"
        f"Accounts ({len(u['accounts'])}/{acc_limit(u)}):\n{accs}\n\n"
        f"Ad: <i>{'set 🟢' if u.get('ad') else 'not set 🔴'}</i>\n"
        + (f"Ad preview: <i>{html.escape(ad_prev)}</i>\n" if ad_prev else "")
        + f"Ads running: <i>{'yes ✅' if u.get('running') else 'no 🛑'}</i>\n"
        f"Interval: <i>{fmt_interval(u['interval_s'])}</i> | Delay: <i>{u['delay']}s</i>\n"
        f"Blocked groups: <i>{len(u.get('blocked') or {})}</i>\n"
        f"Auto reply: <i>{'on 🟢' if ar['on'] else 'off 🔴'}</i>"
        + (f" — \"{html.escape(ar['text'][:50])}\"" if ar.get("text") else "")
        + f"\nBot admin: <i>{'yes 👮' if is_admin(uid) else 'no'}</i>"
    )


def user_panel_kb(uid: int, page: int):
    u = db[str(uid)]
    b = KB()
    b.button(text="✅ Unban" if u.get("banned") else "🚫 Ban", callback_data=f"ub:{uid}:{page}")
    b.button(text="💬 Message", callback_data=f"um:{uid}:{page}")
    if u.get("premium"):
        b.button(text="🚫 Remove Premium", callback_data=f"up:{uid}:{page}")
    else:
        b.button(text="🎁 Grant Premium", callback_data=f"up:{uid}:{page}")
    b.button(text=f"📱 Accounts ({len(u['accounts'])})", callback_data=f"ua:{uid}:{page}")
    b.button(text="💾 Backup Sessions", callback_data=f"uxsa:{uid}:{page}")
    b.button(text="🔄 Refresh", callback_data=f"uv:{uid}:{page}")
    back = f"au:{page}" if page >= 0 else "adm_home"
    b.button(text="⬅️ Back", callback_data=back)
    b.adjust(2, 2, 1, 1, 1)
    return b.as_markup()


async def show_user_panel(c: CallbackQuery, uid: int, page: int):
    if str(uid) not in db:
        return await c.answer("User not found.", show_alert=True)
    await edit(c, user_panel_text(uid), user_panel_kb(uid, page))


# ----- list -----
@router.callback_query(F.data == "adm_users")
async def adm_users(c: CallbackQuery, state: FSMContext):
    if not _adm(c):
        return await c.answer()
    await state.clear()
    await edit(c, *users_page_screen(0))


@router.callback_query(F.data.startswith("au:"))
async def au_page(c: CallbackQuery, state: FSMContext):
    if not _adm(c):
        return await c.answer()
    await state.clear()
    await edit(c, *users_page_screen(int(c.data.split(":")[1])))


@router.callback_query(F.data.startswith("uv:"))
async def uv_open(c: CallbackQuery, state: FSMContext):
    if not _adm(c):
        return await c.answer()
    await state.clear()
    _, uid, page = c.data.split(":")
    await show_user_panel(c, int(uid), int(page))


# ----- ban / unban -----
@router.callback_query(F.data.startswith("ub:"))
async def u_ban(c: CallbackQuery, bot: Bot):
    if not _adm(c):
        return await c.answer()
    _, uid, page = c.data.split(":")
    uid, page = int(uid), int(page)
    if str(uid) not in db:
        return await c.answer("User not found.", show_alert=True)
    if is_admin(uid):
        return await c.answer("You cannot ban an admin.", show_alert=True)
    u = db[str(uid)]
    if u.get("banned"):
        u["banned"] = False
        note = "✅ You have been unbanned. Send /start to continue."
        toast = "Unbanned ✅"
    else:
        u["banned"] = True
        u["running"] = False          # stop ads immediately
        t = tasks.pop(uid, None)
        if t:
            t.cancel()
        note = "🚫 You have been banned from this bot."
        toast = "Banned 🚫"
    save()
    try:
        await bot.send_message(uid, note)
    except Exception:
        pass
    await c.answer(toast)
    await show_user_panel(c, uid, page)


# ----- premium -----
@router.callback_query(F.data.startswith("up:"))
async def u_premium(c: CallbackQuery, bot: Bot):
    if not _adm(c):
        return await c.answer()
    _, uid, page = c.data.split(":")
    uid, page = int(uid), int(page)
    if str(uid) not in db:
        return await c.answer("User not found.", show_alert=True)
    if db[str(uid)].get("premium"):
        await set_premium(uid, False)
        toast, note = "Premium removed ✅", "ℹ️ Your premium plan has been removed."
    else:
        await set_premium(uid, True)
        toast, note = "Premium granted ✅", "🎉 You have been granted Premium! 💎"
    try:
        await bot.send_message(uid, note)
    except Exception:
        pass
    await c.answer(toast)
    await show_user_panel(c, uid, page)


# ----- message to user -----
@router.callback_query(F.data.startswith("um:"))
async def u_msg(c: CallbackQuery, state: FSMContext):
    if not _adm(c):
        return await c.answer()
    _, uid, page = c.data.split(":")
    await state.set_state(UserSt.dm)
    await state.update_data(uid=int(uid), page=int(page))
    await edit(c, f"💬 <b>{sc('MESSAGE USER')}</b>\n\nSend the message to deliver to user <code>{uid}</code>:",
               adm_back(f"uv:{uid}:{page}"))


@router.message(UserSt.dm)
async def u_msg_send(m: Message, state: FSMContext, bot: Bot):
    if not is_admin(m.from_user.id):
        return
    d = await state.get_data()
    uid, page = d["uid"], d["page"]
    try:
        await bot.copy_message(uid, m.chat.id, m.message_id)   # text/photo/anything
        res = "✅ Message sent."
    except Exception as e:
        res = f"❌ Send failed: {e}"
    await state.clear()
    await m.answer(res)
    await m.answer(user_panel_text(uid), reply_markup=user_panel_kb(uid, page), parse_mode="HTML")


# ----- accounts list / manage -----
def accounts_screen(uid: int, page: int):
    u = db[str(uid)]
    text = f"📱 <b>{sc('ACCOUNTS')}</b> — <code>{uid}</code>\n\nSelect an account:"
    b = KB()
    for i, acc in enumerate(u["accounts"]):
        b.button(text=f"{i + 1}. {acc['phone']}", callback_data=f"ux:{uid}:{i}:{page}")
    b.button(text="⬅️ Back", callback_data=f"uv:{uid}:{page}")
    b.adjust(1)
    return text, b.as_markup()


@router.callback_query(F.data.startswith("ua:"))
async def u_accounts(c: CallbackQuery, state: FSMContext):
    if not _adm(c):
        return await c.answer()
    await state.clear()
    _, uid, page = c.data.split(":")
    if str(int(uid)) not in db:
        return await c.answer("User not found.", show_alert=True)
    await edit(c, *accounts_screen(int(uid), int(page)))


async def account_screen(uid: int, i: int, page: int):
    u = db[str(uid)]
    acc = u["accounts"][i]
    info = ""
    try:
        tc = await get_client(uid, acc)
        me = await tc.get_me()
        full = await tc(GetFullUserRequest("me"))
        info = (
            f"Name: <b>{html.escape((me.first_name or '') + ' ' + (me.last_name or ''))}</b>\n"
            f"Username: {('@' + me.username) if me.username else '—'}\n"
            f"TG ID: <code>{me.id}</code>\n"
            f"Telegram Premium: {'💎 yes' if getattr(me, 'premium', False) else 'no'}\n"
            f"Bio: <i>{html.escape((full.full_user.about or '—')[:100])}</i>\n"
        )
    except Exception as e:
        info = f"⚠️ Could not load live info (session dead?): <code>{html.escape(str(e)[:80])}</code>\n"
    text = (
        f"📱 <b>{sc('ACCOUNT')}</b> #{i + 1}\n\n"
        f"Phone: <code>{html.escape(acc['phone'])}</code>\n{info}"
        f"Watermark: {'🔒 on' if acc.get('watermarked') else 'off'}"
    )
    b = KB()
    b.button(text="✏️ Change name", callback_data=f"uxn:{uid}:{i}:{page}")
    b.button(text="📝 Change bio", callback_data=f"uxb:{uid}:{i}:{page}")
    b.button(text="💾 Session backup", callback_data=f"uxs:{uid}:{i}:{page}")
    b.button(text="🗑 Remove account", callback_data=f"uxd:{uid}:{i}:{page}")
    b.button(text="⬅️ Back", callback_data=f"ua:{uid}:{page}")
    b.adjust(2, 2, 1)
    return text, b.as_markup()


@router.callback_query(F.data.startswith("ux:"))
async def u_account(c: CallbackQuery, state: FSMContext):
    if not _adm(c):
        return await c.answer()
    await state.clear()
    _, uid, i, page = c.data.split(":")
    uid, i, page = int(uid), int(i), int(page)
    if str(uid) not in db or i >= len(db[str(uid)]["accounts"]):
        return await c.answer("Account not found.", show_alert=True)
    await c.answer("Loading…")
    await edit(c, *(await account_screen(uid, i, page)))


# ----- rename -----
@router.callback_query(F.data.startswith("uxn:"))
async def u_rename(c: CallbackQuery, state: FSMContext):
    if not _adm(c):
        return await c.answer()
    _, uid, i, page = c.data.split(":")
    await state.set_state(UserSt.rename)
    await state.update_data(uid=int(uid), i=int(i), page=int(page))
    await edit(c,
        "✏️ <b>Change name</b>\n\nFormat: <code>First | Last</code>\n"
        "First name only: <code>First</code>\n\n"
        "<i>On a watermarked account the last name is not changed live (the watermark stays); "
        "only the original last name is saved.</i>",
        adm_back(f"ux:{uid}:{i}:{page}"))


@router.message(UserSt.rename)
async def u_rename_do(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    d = await state.get_data()
    uid, i, page = d["uid"], d["i"], d["page"]
    parts = [p.strip() for p in (m.text or "").split("|")]
    first = parts[0]
    last = parts[1] if len(parts) > 1 else None
    if not first:
        return await m.answer("❌ First name cannot be empty.")
    acc = db[str(uid)]["accounts"][i]
    try:
        tc = await get_client(uid, acc)
        if acc.get("watermarked"):
            await tc(UpdateProfileRequest(first_name=first))
            if last is not None:
                acc["orig_last_name"] = last
        else:
            kw = {"first_name": first}
            if last is not None:
                kw["last_name"] = last
                acc["orig_last_name"] = last
            await tc(UpdateProfileRequest(**kw))
        save()
        res = "✅ Name updated."
    except Exception as e:
        res = f"❌ Failed: {e}"
    await state.clear()
    await m.answer(res)
    text, kb = await account_screen(uid, i, page)
    await m.answer(text, reply_markup=kb, parse_mode="HTML")


# ----- bio -----
@router.callback_query(F.data.startswith("uxb:"))
async def u_bio(c: CallbackQuery, state: FSMContext):
    if not _adm(c):
        return await c.answer()
    _, uid, i, page = c.data.split(":")
    await state.set_state(UserSt.bio)
    await state.update_data(uid=int(uid), i=int(i), page=int(page))
    await edit(c, "📝 <b>Change bio</b>\n\nSend the new bio (max 70 chars). Send <code>-</code> to clear it.\n"
                  "<i>On a watermarked account the bio is not changed live; only the original bio is saved.</i>",
               adm_back(f"ux:{uid}:{i}:{page}"))


@router.message(UserSt.bio)
async def u_bio_do(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        return
    d = await state.get_data()
    uid, i, page = d["uid"], d["i"], d["page"]
    about = "" if (m.text or "").strip() == "-" else (m.text or "").strip()[:70]
    acc = db[str(uid)]["accounts"][i]
    try:
        if acc.get("watermarked"):
            acc["orig_about"] = about
        else:
            tc = await get_client(uid, acc)
            await tc(UpdateProfileRequest(about=about))
            acc["orig_about"] = about
        save()
        res = "✅ Bio updated."
    except Exception as e:
        res = f"❌ Failed: {e}"
    await state.clear()
    await m.answer(res)
    text, kb = await account_screen(uid, i, page)
    await m.answer(text, reply_markup=kb, parse_mode="HTML")


# ----- remove account -----
@router.callback_query(F.data.startswith("uxd:"))
async def u_acc_del(c: CallbackQuery):
    if not _adm(c):
        return await c.answer()
    _, uid, i, page = c.data.split(":")
    b = KB()
    b.button(text="✅ Yes, remove it", callback_data=f"uxdy:{uid}:{i}:{page}")
    b.button(text="⬅️ Cancel", callback_data=f"ux:{uid}:{i}:{page}")
    b.adjust(1)
    await edit(c, "🗑 <b>Remove this account?</b>\n\nIt will be removed from the bot "
                  "(the watermark is restored if present).", b.as_markup())


@router.callback_query(F.data.startswith("uxdy:"))
async def u_acc_del_yes(c: CallbackQuery):
    if not _adm(c):
        return await c.answer()
    _, uid, i, page = c.data.split(":")
    uid, i, page = int(uid), int(i), int(page)
    u = db.get(str(uid))
    if not u or i >= len(u["accounts"]):
        return await c.answer("Account not found.", show_alert=True)
    acc = u["accounts"].pop(i)
    key = f"{uid}:{acc['phone']}"
    tc = clients.pop(key, None)
    if tc:
        try:
            if acc.get("watermarked"):
                await remove_watermark(tc, acc)
            await tc.disconnect()
        except Exception as e:
            print("remove account error:", e)
    _premium_cache.pop(key, None)
    if not u["accounts"]:
        u["running"] = False
    save()
    await c.answer("Account removed ✅")
    await edit(c, *accounts_screen(uid, page))


# ----- session backup -----
def _session_ok(c: CallbackQuery) -> bool:
    return is_owner(c.from_user.id) if SESSION_OWNER_ONLY else is_admin(c.from_user.id)


@router.callback_query(F.data.startswith("uxs:"))
async def u_sess_one(c: CallbackQuery):
    if not _adm(c):
        return await c.answer()
    if not _session_ok(c):
        return await c.answer("Only the owner can take session backups.", show_alert=True)
    _, uid, i, page = c.data.split(":")
    acc = db[uid]["accounts"][int(i)]
    data = f"phone: {acc['phone']}\nuser_id: {uid}\nsession:\n{acc['session']}\n".encode()
    await c.message.answer_document(BufferedInputFile(data, f"session_{uid}_{acc['phone']}.txt"),
                                    caption=f"💾 Session backup — {acc['phone']}")
    await c.answer("Sent ✅")


@router.callback_query(F.data.startswith("uxsa:"))
async def u_sess_user(c: CallbackQuery):
    if not _adm(c):
        return await c.answer()
    if not _session_ok(c):
        return await c.answer("Only the owner can take session backups.", show_alert=True)
    _, uid, page = c.data.split(":")
    accs = db[uid]["accounts"]
    if not accs:
        return await c.answer("This user has no accounts.", show_alert=True)
    data = json.dumps({"user_id": int(uid),
                       "accounts": [{"phone": a["phone"], "session": a["session"]} for a in accs]},
                      indent=2).encode()
    await c.message.answer_document(BufferedInputFile(data, f"sessions_{uid}.json"),
                                    caption=f"💾 {len(accs)} session(s) — user {uid}")
    await c.answer("Sent ✅")


@router.callback_query(F.data == "bk_all")
async def bk_all(c: CallbackQuery):
    if not _adm(c):
        return await c.answer()
    if not _session_ok(c):
        return await c.answer("Only the owner can take session backups.", show_alert=True)
    out, n = {}, 0
    for uid, u in db.items():
        if u["accounts"]:
            out[uid] = [{"phone": a["phone"], "session": a["session"]} for a in u["accounts"]]
            n += len(u["accounts"])
    if not n:
        return await c.answer("No sessions found.", show_alert=True)
    stamp = time.strftime("%Y%m%d_%H%M")
    await c.message.answer_document(
        BufferedInputFile(json.dumps(out, indent=2).encode(), f"all_sessions_{stamp}.json"),
        caption=f"💾 Full backup — {n} session(s), {len(out)} user(s)")
    await c.message.answer_document(
        BufferedInputFile(json.dumps(db, indent=2).encode(), f"db_backup_{stamp}.json"),
        caption="🗂 db.json backup")
    await c.answer("Backup sent ✅")


# ====================================================================

# ---------- main ----------
async def main():
    global BOT_INSTANCE, BOT_USERNAME
    bot = Bot(BOT_TOKEN)
    bot.session.middleware(SafeEmojiMiddleware())
    BOT_INSTANCE = bot
    me_bot = await bot.get_me()
    BOT_USERNAME = me_bot.username or ""
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    for uid, u in db.items():
        for acc in u["accounts"]:
            try:
                await get_client(int(uid), acc)
            except Exception as e:
                print("reconnect failed:", e)
        if u["running"] and u["ad"]:
            tasks[int(uid)] = asyncio.create_task(ad_loop(int(uid)))
    for u in db.values():                       # migrate old slow default (30s) to fast
        if u.get("delay", 30) >= 30:
            u["delay"] = DEFAULT_DELAY_S
        u.setdefault("logs", True)
        u.setdefault("blocked", {})
        if not u["premium"] and u["interval_s"] < FREE_MIN_INTERVAL_S:
            u["interval_s"] = FREE_MIN_INTERVAL_S      # 1/3 min are premium-only
    save()
    asyncio.create_task(watermark_watch())
    asyncio.create_task(premium_expiry_watch())
    print("Bot is running...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
