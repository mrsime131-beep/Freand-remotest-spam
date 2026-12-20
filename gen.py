import asyncio
import base64
import hashlib
import hmac
import json
import os
import random
import re
import socket
import ssl
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import aiohttp
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
ACCOUNTS_TXT_FILE = os.path.join(CURRENT_DIR, "accounts.txt")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
PROXIES_FILE = os.path.join(CURRENT_DIR, "proxy.txt")
PROXIES_ALT_FILE = os.path.join(CURRENT_DIR, "proxies.txt")

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

GEN_UVER = "2018.4.12f1"
GEN_UA_UNITY = f"UnityPlayer/{GEN_UVER} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
GEN_RELEASE_VER = "OB56"
GEN_APP_VER = "1.135.3"
GEN_APP_VER_CODE = "2019121489"
GEN_DIRECT_WORKERS = 8
GEN_PROXY_WORKERS = 20

DEFAULT_BIO = "[00FF00]Glory,Like,TCP Bоt [FFD700]TG @JіHаDx24"
FALLBACK_BIO = "[00FF00]Glory,Like,TCP [FFD700]@JіHаDx24"
DEFAULT_CHAR_ID = 102000037
DEFAULT_AVATAR_ID = 902034026
DEFAULT_BANNER_ID = 901032010

GEN_HKEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
GEN_AKEY = GEN_HKEY.encode("utf-8")

OB56_AES_KEY = base64.b64decode("ND4hP0RNRio0VSs6VCQuNA==")
OB56_AES_IV = base64.b64decode("dHJ1MSplTiF0SUMuYn1qfg==")
OB56_F102 = base64.b64decode("SlIXF1haXwhIUw4XDlgRDRc6XQUIVFxzCRQHahUHUltDa1oBYg==")
OB56_F108 = base64.b64decode(
    "R0dSRQEBAQB0AgAAocAy2pc5/KnUJnWzauLYux62I2Pbnpqs9eMbabukKfGWryqNB/xhMkFxj3thQQn6Otc3907QfYECcZYGq+Sgi5U1tO3ryCDzKnG17GwTaRuV/ybcP8BMe1aWF0O6OYWAzIL+ZTAF9BegWBT02ackpLDIiVTBQcdl3n7kgzz3LbVstlsEFED7yFy5AetqjDkZiWReGCM9QOtIhBHXHNqa8Ce5dG0FqNTq+nN9ud1Kh27ujMtafXaumsPHhqLmAbwOvVBpajSzsODmunS0YIzXOzpROs2p7dwF0j2tdLSEDZnhx6u32IDBUZgGEkumOu2kKlZY5FtzEdWn0OHR4XyVu4PJ8jxtX/oy7yqhMUCEcn//lXBPUZTi95zQLF3VQHox+t5l9TJG1/HyZy662Oy9XO8vVTWPIDB7gGQvK2lLs0u1Gj7r9hX54NyBV/Fa3qT7EYfa6vERQcX0KZvf6/XagC/8qi0sHc2g7Loq8vuVoDqTpgGJUI8dVaPodZ/BLxWJpAvndvlBJQEno6TFDPs8UnIgEYHGFaR5/3OyafTQrUJ+yVef7HFM5Ggh2xKF86psSsCMGNIJ3R22ZcSX8kkm+2P/wpkja8EriwqO7HsC+hvSoNFjtSUgcGqWrtpbcVFErW9DdgrBuOZNVRPE6wp7648fxFrMkqj3zud/7j40EalPuBkhqzR6YShNIDGJlneg7+EaT6QKRuU/89nh4zPeIV7qqxbY8WiFxF8aEc8o1P49CPWNNKCjJrubxDdPxevz+N94FjCwTRBnkTl8JqN/iRrrFyK3LDwheJ8HU9Y9UIsnBdYqS1Zxrvro6QLAQd6gS9v3FSOoW7uzeY4WITMBfUdRZlzR9vOVndXUjXhzVBuMCt5XMelLgXf2sIk="
)
OB56_GLD_F108 = base64.b64decode(
    "R0dSRQEBAQB0AgAACvxSrSjJYjIPwJpQPAIP9BlZKx/1fJSGGGpB9FDYIenNhi2evkYRUcPiM4EU+nE/SJwDPJEUy2c3V5oOOYTZ5T0y7nPaOdH1XVEAqeQMifIPnZ1A/1JL7u7RooGzsPPP/Bzf4t9CfBdLDGgZEEmkVohs3/zsV8DBefhyrKzZePUF2PzzHjnp+wWdcsbkH2efqHjr6avTWNpwDmqe/N6rgJj/aaF8f6679eY0ms+0n67Gm/jzWAimS6HU6071woh8HxKe+B0Au0nfx2QL+ekzx3AtpNzqKtYGmIGQjxjd6hqQqx5tERvXxs7WGR1DTuvj4I6s2tziJGboo8h2BS+jdp1LZvrol/ELusBfj75BGb04ooc5iN6qYbQeuXg/KtdJCICsm9J2+/eW/B8xy/7JyAf+BeG6ADw+8ANreTggYJbJXEdYweTofXHkZ8l8ecZ/PJWOO2e0DaxN7oOnBYprH4HvhR7e0g2RrvWVqYERgq+e0oVjXusL88mzDgsfEOV/9EtW124+VF4/zo95kQXosp8v8bE4I8fTInL6rydVFGZAc3R8KhwMQ7ct2aN8YQ6aPKssmuf3HGDnQU0VTG2k+aYrcVcxzyTH6fSargA+Au3shReleAK2O4vywfywVLD92u7wA7/ZsEJOeyUv34VfEE4960tg/FsTqa9os6Yjh6A4NlBqwUyUOmLhF/JWul5J2r9/EDyzuMJ5rzVdxHGjMMe8pgt8yL7+nHQ6vLYMAMZC9NUZnVLWBZvmIDxHSxkob+sDx/ddGDKUbTfiiTv2mHdN1xLepD6rtOcOx2+jM+lVz8wEvWzpAC0EMRZAKJdu784dlAV4em3gHwRAXbeaZp2u1Q14xLwrfayJ+sxNroYre2pLl5Y0k8sbnDU="
)
OB56_BAK_F102 = base64.b64decode("QlAWEgBdXgBKVw9EXgcWDkpuDwIPXQ99XA98C1NdbQ8CYg==")
OB56_BAK_F108 = base64.b64decode(
    "R0dSRQEBAQB6AgAAz/iDOlvuWQblSRxjjm+hFKdE4+XhMerIIxCnaIR/uDWKgXSJwZRWJaE0RWjHVOrTb4jyUxO1dJ7sqqo6gfkda/Lvq1euxh9FkmGTPUasCDXxVpBoRdK/Cja8Lcv67NUvOYRR8CepYBA8VpKSlsJ5u0KKL7h31RpFOFPaba4Ipc9xd/+ZC3itz44T5Ow3up1lc/P8uzPyTEVc3wYv7D/5wvkg2+xAvSfxcD2/JYxqM1z8xqHaDqbY8TmMPDDLcWZP2lFbgepXS9Xp0X4PSJOh/Lya0Dl0dq4pxhgda9qu9ROd2mEg8juhVlTtu/m2Vq2Ikt6+jiyhS+YMWe+OAq+FIcP8e2ynK+aaASSZKmFJzjcgMQU6DekR0Laf2rXrMRHnvKQhTscMdw3OAlSWcw3g4GdOOpV0hyWWGTs5mqSseKd7qRSZu57d1Q1bt2t07ZuzT/3frRRcqoxifgmxuYRccaOLxLhVHXBqi8t5BqHbRqjii5MRDmSq/hnGX8oihxs0ehuxJ07zSqPcpaE1OAOZaZcAI1ZZaEcPAhYn+EBi6NaoalJ/1h6L8OX+anaga/M49DaasOvh8ZaNgUztdQTMx/5q+Gux6zouJD7e3DjXK0G0FMOYUA0xMhR7mRxYnNEJax09d3ws+ugHbwROGBLN/GRa9O6sqlfryGNq5TkMUrcgZ1TtVnS5TN8SSHj1ZoLPwQtMnCaVp0r7Y6R7EGrXZojPk2VU2dyjvPINo8X1KELcdEnDLEMju3SHU+tYOTA8SC47JUcatPdcUHNUpHjx8MbKtgHU5jZTxbx1bdXNaH1HsIJb2gtyj67zap22DNLo4t/gAalPxfd3MRfBPKfZfqNXjvOTPObbj1OUZlrr69TqNLfgCXRFGSVdoY4OjBHNPlQ="
)

JWT_RE = re.compile(rb"eyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+")
XOR_KS = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30,
    0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31,
    0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

REGION_LANG: Dict[str, str] = {
    "BD": "bn", "IND": "hi", "ID": "id", "SG": "en", "VN": "vi",
    "TH": "th", "PK": "ur", "ME": "ar", "BR": "pt", "SAC": "es",
    "TW": "zh", "CIS": "ru",
}

REGION_ALIASES: Dict[str, str] = {
    "IN": "IND", "INDIA": "IND", "BANGLADESH": "BD", "INDONESIA": "ID",
    "SINGAPORE": "SG", "VIETNAM": "VN", "THAILAND": "TH", "PAKISTAN": "PK",
    "MENA": "ME", "MEA": "ME", "BRAZIL": "BR", "LATAM": "SAC", "RU": "CIS",
}

REGION_LABELS: List[Tuple[str, str]] = [
    ("BD", "Bangladesh"),
    ("IND", "India"),
    ("ID", "Indonesia"),
    ("SG", "Singapore"),
    ("PK", "Pakistan"),
    ("ME", "Middle East"),
    ("VN", "Vietnam"),
    ("TH", "Thailand"),
    ("BR", "Brazil"),
    ("SAC", "South America"),
]

CLIENTBP_SERVERS: Dict[str, List[str]] = {
    "DEFAULT": ["https://clientbp.ppmainecoonghj.com"],
    "IND": ["https://clientbp.freefireind.in", "https://clientbp.ppmainecoonghj.com"],
    "BR": ["https://client.us.freefiremobile.com", "https://clientbp.ppmainecoonghj.com"],
    "SAC": ["https://client.us.freefiremobile.com", "https://clientbp.ppmainecoonghj.com"],
}

DEVICE_SPECS = [
    ("samsung SM-A155F", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "390", 5600),
    ("samsung SM-A525F", "ARM64 FP ASIMD AES | 2300 | 8", "Adreno (TM) 618", 1610, 720, "405", 6144),
    ("Redmi Note 11", "ARM64 FP ASIMD AES | 2400 | 8", "Adreno (TM) 610", 1610, 720, "409", 6144),
    ("realme RMX3630", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "400", 6144),
    ("vivo V2149", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "400", 6144),
]

STYLISH_TAGS = [
    "NOVA", "APEX", "VEX", "KAI", "NEO", "ZEN", "REX", "LUX",
    "SKY", "VIP", "ACE", "FOX", "RAY", "ZED", "MAX", "PRO",
    "RYU", "KNG", "ZYN", "AXE", "ONYX", "FURY", "VOLT", "ECHO",
]

_USED_NAMES = set()
_SAVE_LOCK = threading.Lock()
_PROXIES: List[str] = []
_DIRECT_COOLDOWN_UNTIL = 0.0
_BAD_PROXIES: Dict[str, float] = {}
_WIN_VARIANT: Dict[str, str] = {}
_VERCFG_SIGN_CACHE: Dict[str, str] = {}
_PENDING_DEVICES: Dict[str, Dict[str, Any]] = {}


def canon_region(region: Optional[str], default: str = "BD") -> str:
    r = str(region or "").strip().upper()
    if not r:
        return default
    r = REGION_ALIASES.get(r, r)
    return r if r in REGION_LANG else default


def _vis_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


def _box_row(text: str, width: int = 46, bc: str = "\033[1;96m") -> str:
    vl = _vis_len(text)
    pad_n = max(0, width - 1 - vl)
    return f"{bc}┃\033[0m {text}{' ' * pad_n}{bc}┃\033[0m"


def _log(msg: str, color: str = "\033[93m") -> None:
    t_str = datetime.now().strftime("%H:%M:%S")
    print(f"\033[90m[{t_str}] {color}[ZX TURBO] {msg}\033[0m", flush=True)


def _rand_hex(length: int) -> str:
    return os.urandom((length + 1) // 2).hex()[:length]


def _rand_digits(length: int) -> str:
    return "".join(random.choice("0123456789") for _ in range(length))


def _deterministic_uuid(seed: str) -> str:
    h = hashlib.sha256(seed.encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}"


def _deterministic_ip(seed: str, region: str) -> str:
    h = hashlib.sha256(f"ip:{region}:{seed}".encode()).digest()
    if region.upper() in ("IND", "IN"):
        pairs = [(27, 56), (49, 36), (106, 200), (157, 48), (223, 178)]
    else:
        pairs = [(103, 108), (103, 230), (27, 147), (118, 179), (103, 145)]
    a, b = pairs[h[0] % len(pairs)]
    return f"{a}.{b}.{1 + (h[1] % 253)}.{2 + (h[2] % 251)}"


def _random_name(prefix: str = "ZX") -> str:
    clean = (prefix or "ZX").strip().upper()[:6] or "ZX"
    for _ in range(25):
        tag = random.choice(STYLISH_TAGS)
        num = f"{random.randint(10, 99)}"
        cand = f"{clean}_{tag}{num}"[:12]
        if cand not in _USED_NAMES:
            _USED_NAMES.add(cand)
            return cand
    return f"{clean}_{_rand_digits(5)}"[:12]


def _normalize_proxy(raw: str) -> Optional[str]:
    p = (raw or "").strip()
    if not p or p.startswith("#"):
        return None
    if p.startswith(("http://", "https://", "socks5://", "socks4://")):
        return p
    parts = p.split(":")
    if len(parts) == 4:
        return f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
    if len(parts) == 2 and parts[1].isdigit():
        return f"http://{p}"
    return None


def load_proxies() -> List[str]:
    out: List[str] = []
    for path in (PROXIES_FILE, PROXIES_ALT_FILE):
        if not os.path.exists(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    norm = _normalize_proxy(line)
                    if norm and norm not in out:
                        out.append(norm)
        except Exception:
            pass
    return out


def aes_encrypt_ob56(data: bytes) -> bytes:
    return AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).encrypt(pad(data, AES.block_size))


def encode_varint(n: int) -> bytes:
    n = int(n) & 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _create_proto_field(field_num: int, value: Any) -> bytes:
    if value is None:
        return b""
    if isinstance(value, bool):
        return encode_varint((field_num << 3) | 0) + encode_varint(1 if value else 0)
    if isinstance(value, int):
        return encode_varint((field_num << 3) | 0) + encode_varint(value)
    if isinstance(value, (str, bytes)):
        ev = value.encode("utf-8") if isinstance(value, str) else value
        return encode_varint((field_num << 3) | 2) + encode_varint(len(ev)) + ev
    if isinstance(value, dict):
        nested = build_proto(value)
        return encode_varint((field_num << 3) | 2) + encode_varint(len(nested)) + nested
    return b""


def build_proto(fields: Dict[int, Any]) -> bytes:
    return b"".join(_create_proto_field(k, fields[k]) for k in sorted(int(x) for x in fields))


def _encode_f14(s: str) -> bytes:
    raw = s.encode("latin1", errors="ignore")
    return bytes((raw[i] ^ XOR_KS[i % len(XOR_KS)]) & 0xFF for i in range(len(raw)))


def _read_varint(buf: bytes, pos: int) -> Tuple[Optional[int], int]:
    val = 0
    shift = 0
    n = len(buf)
    while pos < n:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7
        if shift > 63:
            return None, pos
    return None, pos


def _decode_proto_raw_bytes(buf: bytes) -> Tuple[Dict[int, bytes], int]:
    out: Dict[int, bytes] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        key, pos = _read_varint(buf, pos)
        if key is None or key == 0:
            break
        fn = key >> 3
        wt = key & 7
        if fn == 0:
            break
        if wt == 0:
            v, pos = _read_varint(buf, pos)
            if v is None:
                break
        elif wt == 1:
            if pos + 8 > n:
                break
            pos += 8
        elif wt == 2:
            ln, pos = _read_varint(buf, pos)
            if ln is None or ln < 0 or pos + ln > n:
                break
            out[fn] = buf[pos:pos + ln]
            pos += ln
        elif wt == 5:
            if pos + 4 > n:
                break
            pos += 4
        else:
            break
    return out, pos


def _parse_proto_raw_bytes(raw: bytes) -> Dict[int, bytes]:
    if not raw:
        return {}
    best: Dict[int, bytes] = {}
    max_off = min(128, len(raw))
    offsets = [0, 64, 32, 48, 80, 16, 8] + [o for o in range(1, max_off) if o not in (0, 64, 32, 48, 80, 16, 8)]
    for off in offsets:
        if off >= len(raw):
            continue
        m, _ = _decode_proto_raw_bytes(raw[off:])
        if m and (22 in m or 8 in m or len(m) > len(best)):
            best = m
            if 22 in m and 23 in m:
                return m
    return best


def _decode_proto_tree(buf: bytes, depth: int = 0) -> Tuple[Optional[Dict[int, Any]], int]:
    if not buf or depth > 14:
        return None, 0
    out: Dict[int, Any] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        key, pos = _read_varint(buf, pos)
        if key is None or key == 0:
            return None, 0
        fn = key >> 3
        wt = key & 7
        if fn == 0:
            return None, 0
        val: Any
        if wt == 0:
            v, pos = _read_varint(buf, pos)
            if v is None:
                return None, 0
            val = v
        elif wt == 1:
            if pos + 8 > n:
                return None, 0
            val = int.from_bytes(buf[pos:pos + 8], "little")
            pos += 8
        elif wt == 2:
            ln, pos = _read_varint(buf, pos)
            if ln is None or ln < 0 or pos + ln > n:
                return None, 0
            raw = buf[pos:pos + ln]
            pos += ln
            if not raw:
                val = ""
            else:
                nested, consumed = _decode_proto_tree(raw, depth + 1)
                if nested is not None and consumed == len(raw):
                    val = nested
                else:
                    try:
                        s = raw.decode("utf-8")
                        val = s if "\ufffd" not in s else raw.hex()
                    except UnicodeDecodeError:
                        val = raw.hex()
        elif wt == 5:
            if pos + 4 > n:
                return None, 0
            val = int.from_bytes(buf[pos:pos + 4], "little")
            pos += 4
        else:
            return None, 0
        out[fn] = val
    return (out, pos) if pos == n else (None, 0)


def _decode_proto_loose(buf: bytes) -> Dict[int, Any]:
    out: Dict[int, Any] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        key, pos = _read_varint(buf, pos)
        if key is None or key == 0:
            break
        fn = key >> 3
        wt = key & 7
        if fn == 0:
            break
        if wt == 0:
            v, pos = _read_varint(buf, pos)
            if v is None:
                break
            out[fn] = v
        elif wt == 2:
            ln, pos = _read_varint(buf, pos)
            if ln is None or ln < 0 or pos + ln > n:
                break
            raw = buf[pos:pos + ln]
            pos += ln
            try:
                s = raw.decode("utf-8")
                out[fn] = s if "\ufffd" not in s else raw.hex()
            except UnicodeDecodeError:
                out[fn] = raw.hex()
        elif wt == 5:
            pos += 4
        elif wt == 1:
            pos += 8
        else:
            break
    return out


def parse_proto_response(raw: bytes) -> Dict[int, Any]:
    if not raw:
        return {}
    candidates = [raw]
    if len(raw) % 16 == 0 and len(raw) >= 16:
        try:
            dec = unpad(AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).decrypt(raw), AES.block_size)
            if dec:
                candidates.insert(0, dec)
        except Exception:
            pass
    for buf in candidates:
        offs = [0, 64, 48, 32, 80, 16, 8] + [o for o in range(1, min(128, len(buf))) if o not in (0, 64, 48, 32, 80, 16, 8)]
        for off in offs:
            if off >= len(buf):
                continue
            tree, consumed = _decode_proto_tree(buf[off:])
            if tree is not None and consumed == len(buf) - off and tree:
                return tree
    for buf in candidates:
        for off in (0, 64, 48, 32, 80, 16, 8):
            if off >= len(buf):
                continue
            loose = _decode_proto_loose(buf[off:])
            if loose and (8 in loose or 1 in loose or len(loose) >= 3):
                return loose
    return {}


def scan_item_ids(raw: bytes) -> Dict[str, List[int]]:
    found: Dict[str, List[int]] = {"banners": [], "avatars": [], "characters": []}
    if not raw:
        return found

    def _walk(buf: bytes, depth: int = 0) -> None:
        if not buf or depth > 6:
            return
        pos = 0
        n = len(buf)
        while pos < n:
            tag, pos = _read_varint(buf, pos)
            if tag is None or tag == 0:
                break
            fn = tag >> 3
            wt = tag & 7
            if fn == 0 or fn > 1000:
                break
            if wt == 0:
                v, pos = _read_varint(buf, pos)
                if v is None:
                    break
                if 901000000 <= v < 902000000 and v not in found["banners"]:
                    found["banners"].append(v)
                elif 902000000 <= v < 903000000 and v not in found["avatars"]:
                    found["avatars"].append(v)
                elif 102000000 <= v < 103000000 and v not in found["characters"]:
                    found["characters"].append(v)
            elif wt == 1:
                if pos + 8 > n:
                    break
                pos += 8
            elif wt == 2:
                ln, pos = _read_varint(buf, pos)
                if ln is None or ln < 0 or pos + ln > n:
                    break
                sub = buf[pos:pos + ln]
                pos += ln
                if len(sub) >= 2:
                    _walk(sub, depth + 1)
            elif wt == 5:
                if pos + 4 > n:
                    break
                pos += 4
            else:
                break

    cands = [raw]
    if len(raw) >= 16 and len(raw) % 16 == 0:
        try:
            dec = unpad(AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).decrypt(raw), AES.block_size)
            if dec:
                cands.insert(0, dec)
        except Exception:
            pass
    for b in cands:
        _walk(b, 0)
    return found


def _extract_jwt_fallback(raw: bytes) -> str:
    if not raw:
        return ""
    m = JWT_RE.search(raw)
    if m:
        return m.group(0).decode("utf-8", errors="ignore")
    if len(raw) % 16 == 0 and len(raw) >= 16:
        try:
            dec = unpad(AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).decrypt(raw), AES.block_size)
            m2 = JWT_RE.search(dec)
            if m2:
                return m2.group(0).decode("utf-8", errors="ignore")
        except Exception:
            pass
    return ""


def _extract_aes_key_iv(raw_map: Dict[int, bytes]) -> Tuple[Optional[bytes], Optional[bytes]]:
    for kf, vf in ((22, 23), (24, 25), (6, 7)):
        k = raw_map.get(kf)
        v = raw_map.get(vf)
        if k and len(k) == 16 and v and len(v) == 16:
            return k, v
    return None, None


def _extract_account_id_from_jwt(jwt_token: str) -> str:
    try:
        part = jwt_token.split(".")[1]
        padded = part + "=" * (-len(part) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        aid = str(payload.get("account_id") or payload.get("AccountId") or "").strip()
        return aid if re.match(r"^\d{5,16}$", aid) else ""
    except Exception:
        return ""


def _valid_numeric_id(val: Any) -> str:
    s = str(val or "").strip()
    return s if re.match(r"^\d{5,16}$", s) and s != "0" else ""


def _is_ban_indicator(raw: Any) -> bool:
    s = raw.decode("latin1", errors="ignore") if isinstance(raw, (bytes, bytearray)) else str(raw or "")
    s = s.lower()
    return any(k in s for k in (
        "protection bypass", "account banned", "suspended",
        "frozen", "cheat", "permanently banned",
    ))


def _decode_err_body(raw: bytes) -> str:
    if not raw:
        return ""
    texts: List[str] = []
    if len(raw) % 16 == 0 and len(raw) >= 16:
        try:
            dec = unpad(AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).decrypt(raw), AES.block_size)
            if dec:
                s = re.sub(r"[^\x20-\x7E]+", " ", dec.decode("latin1", errors="ignore")).strip()
                if s:
                    texts.append(s)
        except Exception:
            pass
    s_raw = re.sub(r"[^\x20-\x7E]+", " ", raw[:120].decode("latin1", errors="ignore")).strip()
    if s_raw:
        texts.append(s_raw)
    for t in texts:
        if any(w in t for w in ("ERR", "Error", "Sign", "BAN", "VERSION", "NOT_FOUND", "DIRTY", "INVALID", "FAIL", "TOKEN", "EXPIRE", "INVENTORY")):
            return t[:48]
    return (texts[0] if texts else raw[:16].hex())[:48]


def build_ob56_login_fields(
    dev_uuid: str,
    stable_ip: str,
    reg_upper: str,
    sync_str: str,
    open_id: str,
    access_token: str,
    ver: str = GEN_APP_VER,
    ver_code: str = GEN_APP_VER_CODE,
    variant: str = "OB56_EXACT",
    vercfg_sign: str = "",
    for_get_login: bool = False,
    city: str = "",
    state: str = "",
    model: str = "samsung SM-S908E",
) -> Dict[int, Any]:
    is_ind = reg_upper in ("IND", "IN")
    if is_ind:
        lib_path = "/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/lib/arm64"
        apk_path = "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/base.apk"
        hotfix_106 = "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87"
    else:
        lib_path = "/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/lib/arm64"
        apk_path = "2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/base.apk"
        hotfix_106 = "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685"

    if variant.startswith("OB56_BAK"):
        sign107 = vercfg_sign if (vercfg_sign and variant.endswith("_LIVE")) else "1.108e74e66cea27d2"
        fields: Dict[int, Any] = {
            3: sync_str,
            4: "free fire",
            5: 1,
            7: ver or GEN_APP_VER,
            8: "Android OS 13 / API-33 (TP1A.220624.014)",
            9: "Handheld",
            10: "WIFI",
            11: "WIFI",
            12: 1610,
            13: 720,
            14: "272",
            15: "ARM64 FP ASIMD AES | 5606 | 8",
            16: 7659,
            17: "Adreno (TM) 610",
            18: "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
            19: f"Google|{dev_uuid}",
            20: stable_ip,
            21: "en",
            22: open_id,
            23: "4",
            24: "Handheld",
            25: model,
            26: "IND" if is_ind else reg_upper,
            29: access_token,
            30: 1,
            41: "WIFI",
            42: "WIFI",
            57: "7428b253defc164018c604a1ebbfebdf",
            60: 105308,
            61: 71075,
            62: 2425,
            64: 71203,
            65: 105308,
            66: 71203,
            67: 105308,
            73: 2,
            74: lib_path if is_ind else "/data/app/com.dts.freefireth-IvlePL3CBy1rVOMJGfd-wA==/lib/arm64",
            76: 1,
            77: apk_path if is_ind else "2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-IvlePL3CBy1rVOMJGfd-wA==/base.apk",
            78: 3,
            79: 2,
            81: "64",
            83: ver_code,
            85: 3,
            86: "OpenGLES2",
            87: 4095,
            88: 4,
            92: 10123,
            93: "android",
            94: "KqsHT60SZJ2vbUIUIKXlL1vAhOPCowY+c96F3FQ1xVV6FLAULrqvG8rcurMU2tygUYH9ae+rcUYyH9rNoJ/pdHo7KP0=",
            95: 21111207,
            96: '{"cur_rate":null,"support_etc2":false}',
            97: 1,
            99: "0" if for_get_login else "4",
            100: "4",
            102: OB56_BAK_F102,
            104: 49863,
            105: 1,
            106: hotfix_106 if is_ind else "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
            107: sign107,
            108: OB56_BAK_F108,
        }
        if for_get_login:
            fields[90] = city or "Dhaka"
            fields[91] = state or "C"
            fields[103] = 1
        return fields

    sign107 = vercfg_sign if (vercfg_sign and variant == "OB56_LIVE") else "1.d730388340c30660"
    fields = {
        3: sync_str,
        4: "free fire",
        5: 1,
        7: ver or GEN_APP_VER,
        8: "Android OS 9 / API-28 (TP1A.220624.014/S908EXXS2BWA2)",
        9: "Handheld",
        10: "AT&T",
        11: "WIFI",
        12: 1280,
        13: 720,
        14: "240",
        15: "ARMv7 VFPv3 NEON | 2000 | 2",
        16: 2998,
        17: "Adreno (TM) 540",
        18: "OpenGL ES 3.2 (4.5.0 NVIDIA 560.94)",
        19: f"Google|{dev_uuid}",
        20: stable_ip,
        21: "en",
        22: open_id,
        23: "4",
        24: "Handheld",
        25: "samsung SM-S908E",
        26: "IND" if is_ind else reg_upper,
        29: access_token,
        30: 1,
        41: "AT&T",
        42: "WIFI",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 128886,
        61: 113791,
        62: 7998,
        63: 5785,
        64: 120361,
        65: 128886,
        66: 120361,
        67: 128886,
        73: 1,
        74: lib_path,
        76: 1,
        77: apk_path,
        78: 3,
        79: 2,
        81: "64",
        83: ver_code,
        85: 3,
        86: "OpenGLES2",
        87: 4095,
        88: 4,
        92: 9622,
        93: "android",
        94: "KqsHT1hO1xhyQE4gOz5eq2jezkBXoumfV0v2eLvK19diMOQRnISUlcWJWKey66B09v/TlkvzDswFhx5cm+ApsbUHZxg=",
        95: 61111207,
        96: '{"cur_rate":null,"support_etc2":false}',
        97: 1,
        98: 1,
        99: "0" if for_get_login else "4",
        100: "4",
        102: OB56_F102,
        104: 66549,
        105: 1,
        106: hotfix_106,
        107: sign107,
        108: OB56_GLD_F108 if for_get_login else OB56_F108,
    }
    if for_get_login:
        fields[90] = city or "Ch\u0101ndpur"
        fields[91] = state or "E"
        fields[103] = 1
    return fields


async def _fetch_live_vercfg(session: aiohttp.ClientSession, region: str) -> Tuple[str, str, str]:
    reg = canon_region(region, default="BD")
    lang = REGION_LANG.get(reg, "en")
    url = (
        f"https://version.ggwhitehawk.com/live/ver.php?version={GEN_APP_VER}"
        f"&lang={lang}&device=android&channel=android&appstore=googleplay"
        f"&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
    )
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as r:
            if r.status == 200:
                d = await r.json(content_type=None)
                rel = str(d.get("latest_release_version") or GEN_RELEASE_VER)
                cv = str(d.get("remote_version") or GEN_APP_VER)
                su = str(d.get("server_url") or "").rstrip("/")
                if d.get("vercfg_sign"):
                    _VERCFG_SIGN_CACHE[reg] = str(d["vercfg_sign"])
                return rel, cv, su
    except Exception:
        pass
    default_su = "https://loginbp.freefireind.in" if reg == "IND" else "https://loginbp.ppmainecoonghj.com"
    return GEN_RELEASE_VER, GEN_APP_VER, default_su


def _client_headers(jwt_token: str, srv_url: str, act_ver: str) -> Dict[str, str]:
    host = re.sub(r"^https?://", "", srv_url).split("/")[0]
    return {
        "Authorization": f"Bearer {jwt_token}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "deflate, gzip",
        "ReleaseVersion": act_ver or GEN_RELEASE_VER,
        "User-Agent": GEN_UA_UNITY,
        "Accept": "*/*",
        "X-Unity-Version": GEN_UVER,
        "Host": host,
    }


async def _post_client_raw(
    session: aiohttp.ClientSession,
    base_url: str,
    path: str,
    hdrs: Dict[str, str],
    body: bytes,
    proxy: Optional[str] = None,
    timeout_sec: float = 8.0,
) -> Tuple[bool, int, bytes]:
    try:
        async with session.post(
            f"{base_url}{path}",
            headers=hdrs,
            data=body,
            proxy=proxy,
            timeout=aiohttp.ClientTimeout(total=timeout_sec, connect=3.5),
        ) as r:
            raw = await r.read()
            return (200 <= r.status < 300), r.status, raw
    except Exception:
        return False, 0, b""


async def _update_bio_color(
    session: aiohttp.ClientSession,
    base_url: str,
    hdrs: Dict[str, str],
    bio_val: str,
    proxy: Optional[str],
) -> Tuple[bool, str]:
    candidates = [bio_val]
    if FALLBACK_BIO != bio_val:
        candidates.append(FALLBACK_BIO)
    for text in candidates:
        ok, _, _ = await _post_client_raw(
            session, base_url, "/UpdateSocialBasicInfo", hdrs,
            aes_encrypt_ob56(build_proto({8: text})), proxy=proxy,
        )
        if ok:
            return True, text
    return False, bio_val


async def _equip_banner_smart(
    session: aiohttp.ClientSession,
    base_url: str,
    hdrs: Dict[str, str],
    preferred_banner_id: int,
    discovered_banners: List[int],
    proxy: Optional[str],
) -> Tuple[bool, int, str]:
    cands: List[int] = []
    if preferred_banner_id > 0:
        cands.append(int(preferred_banner_id))
    for bid in discovered_banners:
        if bid not in cands:
            cands.append(bid)

    last_err = ""
    for bid in cands:
        ok, st, raw = await _post_client_raw(
            session, base_url, "/ChooseBanner", hdrs,
            aes_encrypt_ob56(build_proto({1: int(bid)})), proxy=proxy,
        )
        if ok:
            return True, int(bid), "OK"
        last_err = _decode_err_body(raw) if raw else f"HTTP {st}"
    return False, int(preferred_banner_id), last_err or "NOT_OWNED"


async def _apply_newbie_onboarding(
    session: aiohttp.ClientSession,
    jwt_token: str,
    srv_url: str,
    act_ver: str,
    proxy: Optional[str],
    bio_text: str = DEFAULT_BIO,
    char_id: int = DEFAULT_CHAR_ID,
    avatar_id: int = DEFAULT_AVATAR_ID,
    banner_id: int = DEFAULT_BANNER_ID,
    extra_banners: Optional[List[int]] = None,
) -> Dict[str, Any]:
    base_url = srv_url.rstrip("/")
    hdrs = _client_headers(jwt_token, base_url, act_ver)
    bio_val = str(bio_text or DEFAULT_BIO).strip() or DEFAULT_BIO

    discovered_banners: List[int] = list(extra_banners or [])

    roles_ok, _, roles_raw = await _post_client_raw(
        session, base_url, "/GiveAccountNewbieRoles", hdrs,
        aes_encrypt_ob56(build_proto({1: 1})), proxy=proxy,
    )
    if roles_raw:
        for bid in scan_item_ids(roles_raw)["banners"]:
            if bid not in discovered_banners:
                discovered_banners.append(bid)

    award_ok, _, award_raw = await _post_client_raw(
        session, base_url, "/ClaimAvatarProficiencyAward", hdrs,
        aes_encrypt_ob56(build_proto({1: int(char_id), 2: 1})), proxy=proxy,
    )
    if award_raw:
        for bid in scan_item_ids(award_raw)["banners"]:
            if bid not in discovered_banners:
                discovered_banners.append(bid)

    await asyncio.sleep(0.2)

    av_task = _post_client_raw(
        session, base_url, "/ChooseHeadPic", hdrs,
        aes_encrypt_ob56(build_proto({1: int(avatar_id)})), proxy=proxy,
    )
    bn_task = _equip_banner_smart(
        session, base_url, hdrs, int(banner_id), discovered_banners, proxy
    )
    bio_task = _update_bio_color(session, base_url, hdrs, bio_val, proxy)
    av_res, bn_res, bio_res = await asyncio.gather(av_task, bn_task, bio_task)

    banner_ok, final_banner_id, banner_err = bn_res
    bio_ok, final_bio = bio_res

    return {
        "roles_ok": roles_ok,
        "award_ok": award_ok,
        "avatar_id": int(avatar_id),
        "avatar_ok": av_res[0],
        "banner_id": final_banner_id,
        "banner_ok": banner_ok,
        "banner_err": banner_err,
        "bio": final_bio,
        "bio_ok": bio_ok,
    }


async def _post_signed(
    session: aiohttp.ClientSession,
    url: str,
    payload_dict: Dict[str, Any],
    ua: str,
    proxy: Optional[str],
    timeout_sec: float = 6.0,
) -> Tuple[int, Dict[str, Any], str]:
    raw = json.dumps(payload_dict, separators=(",", ":"))
    sig = hmac.new(GEN_AKEY, raw.encode("utf-8"), hashlib.sha256).hexdigest()
    hdrs = {
        "User-Agent": ua,
        "Authorization": f"Signature {sig}",
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "Connection": "Keep-Alive",
        "Content-Type": "application/json; charset=utf-8",
        "Host": "100067.connect.garena.com",
    }
    try:
        async with session.post(
            url,
            data=raw.encode("utf-8"),
            headers=hdrs,
            proxy=proxy,
            timeout=aiohttp.ClientTimeout(total=timeout_sec, connect=2.5),
        ) as resp:
            buf = await resp.read()
            txt = buf.decode("utf-8", errors="ignore")
            try:
                data = json.loads(txt) if txt else {}
            except Exception:
                data = {}
            return resp.status, data, txt
    except Exception as e:
        return 0, {}, f"{type(e).__name__}: {str(e)[:40]}"


async def login_guest_jwt(
    session: aiohttp.ClientSession,
    uid: str,
    password: str,
    region: str = "BD",
) -> Optional[Dict[str, Any]]:
    reg = canon_region(region, default="BD")
    is_ind = reg == "IND"
    lang = REGION_LANG.get(reg, "en")
    model = random.choice(DEVICE_SPECS)[0]
    dev_uuid = _deterministic_uuid(f"dev:{uid}")
    stable_ip = _deterministic_ip(str(uid), reg)
    ua = f"GarenaMSDK/4.0.44({model};Android 13;{lang};{reg};app {GEN_APP_VER} {GEN_APP_VER_CODE};)"

    st_tok, res_tok, _ = await _post_signed(
        session,
        "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant",
        {
            "client_id": 100067,
            "client_secret": GEN_HKEY,
            "client_type": 2,
            "device_id": f"02-{dev_uuid}",
            "password": str(password),
            "response_type": "token",
            "uid": int(uid),
        },
        ua,
        None,
        timeout_sec=10.0,
    )
    tok_data = res_tok.get("data") if isinstance(res_tok.get("data"), dict) else res_tok
    open_id = tok_data.get("open_id") or ""
    access_token = tok_data.get("access_token") or ""
    if st_tok != 200 or not open_id or not access_token:
        return None

    live_rel, _, live_su = await _fetch_live_vercfg(session, reg)
    live_sign = _VERCFG_SIGN_CACHE.get(reg, "")
    sync_ts = int(datetime.now(timezone.utc).timestamp())
    sync_str = datetime.fromtimestamp(sync_ts + 21600, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    login_base = live_su if live_su.startswith("http") else ("https://loginbp.freefireind.in" if is_ind else "https://loginbp.ppmainecoonghj.com")
    login_host = re.sub(r"^https?://", "", login_base).split("/")[0]
    hdrs = {
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "Content-Type": "application/x-www-form-urlencoded",
        "Host": login_host,
        "ReleaseVersion": live_rel or GEN_RELEASE_VER,
        "User-Agent": GEN_UA_UNITY,
        "X-GA": "v1 1",
        "X-GA-SV": str(sync_ts),
        "X-Unity-Version": GEN_UVER,
    }
    ml_fields = build_ob56_login_fields(
        dev_uuid, stable_ip, reg, sync_str, open_id, access_token,
        ver=GEN_APP_VER, ver_code=GEN_APP_VER_CODE,
        variant="OB56_EXACT", vercfg_sign=live_sign, for_get_login=False, model=model,
    )
    try:
        async with session.post(
            f"{login_base}/MajorLogin",
            headers=hdrs,
            data=aes_encrypt_ob56(build_proto(ml_fields)),
            timeout=aiohttp.ClientTimeout(total=10),
        ) as r:
            buf = await r.read()
            if r.status != 200 or len(buf) < 40:
                return None
    except Exception:
        return None

    tree = parse_proto_response(buf)
    jwt = tree.get(8) if isinstance(tree.get(8), str) else _extract_jwt_fallback(buf)
    aid = _extract_account_id_from_jwt(jwt) or _valid_numeric_id(tree.get(1))
    if not (jwt and aid):
        return None

    raw_srv = tree.get(10) if isinstance(tree.get(10), str) else ""
    default_srv = CLIENTBP_SERVERS.get(reg, CLIENTBP_SERVERS["DEFAULT"])[0]
    srv_url = (raw_srv if raw_srv.startswith("http") else f"https://{raw_srv}").rstrip("/") if raw_srv else default_srv
    return {
        "account_id": aid,
        "jwt_token": jwt,
        "server_url": srv_url,
        "act_release_version": live_rel or GEN_RELEASE_VER,
        "region": reg,
    }


def flush_devices() -> None:
    with _SAVE_LOCK:
        if not _PENDING_DEVICES:
            return
        batch = dict(_PENDING_DEVICES)
        _PENDING_DEVICES.clear()
        data: Dict[str, Any] = {}
        if os.path.exists(DEVICES_FILE):
            try:
                with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        data = loaded
            except Exception:
                data = {}
        data.update(batch)
        tmp = DEVICES_FILE + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp, DEVICES_FILE)
        except Exception:
            pass


def save_account(acc: Dict[str, Any]) -> None:
    uid_s = str(acc["uid"]).strip()
    pwd_s = str(acc["password"]).strip()
    with _SAVE_LOCK:
        data: List[Dict[str, Any]] = []
        if os.path.exists(ACCOUNTS_FILE):
            try:
                with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, list):
                        data = loaded
            except Exception:
                data = []
        updated = False
        for i, x in enumerate(data):
            if str(x.get("uid")) == uid_s:
                data[i] = acc
                updated = True
                break
        if not updated:
            data.append(acc)
        tmp = ACCOUNTS_FILE + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp, ACCOUNTS_FILE)
        except Exception:
            pass

        existing_txt = set()
        if os.path.exists(ACCOUNTS_TXT_FILE):
            try:
                with open(ACCOUNTS_TXT_FILE, "r", encoding="utf-8") as f:
                    for line in f:
                        s = line.strip()
                        if s and not s.startswith("#"):
                            existing_txt.add(s.replace("|", ":").replace(",", ":").split(":")[0].strip())
            except Exception:
                pass
        if uid_s not in existing_txt:
            try:
                with open(ACCOUNTS_TXT_FILE, "a", encoding="utf-8") as f:
                    f.write(f"{uid_s}:{pwd_s}\n")
            except Exception:
                pass


def load_json_accounts() -> List[Dict[str, Any]]:
    if not os.path.exists(ACCOUNTS_FILE):
        return []
    try:
        with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            return loaded if isinstance(loaded, list) else []
    except Exception:
        return []


def _is_jwt_valid(jwt_token: str) -> bool:
    try:
        parts = str(jwt_token).split(".")
        if len(parts) < 2:
            return False
        p = parts[1] + "=" * (-len(parts[1]) % 4)
        claims = json.loads(base64.urlsafe_b64decode(p).decode("utf-8"))
        exp = int(claims.get("exp") or 0)
        return exp == 0 or (time.time() + 60 < exp)
    except Exception:
        return False


async def fix_existing_accounts_profiles() -> None:
    accounts = load_json_accounts()
    if not accounts:
        _log("accounts.json empty! Age account gen koro.", "\033[91m")
        return

    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_ctx, limit=15)

    _log(f"Updating Color Bio + Avatar ({DEFAULT_AVATAR_ID}) + Banner ({DEFAULT_BANNER_ID}) on {len(accounts)} accounts...", "\033[96m")
    async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=15)) as http:
        for idx, acc in enumerate(accounts, 1):
            reg = canon_region(acc.get("region"), default="BD")
            jwt = str(acc.get("jwt_token") or acc.get("token") or "")
            aid = str(acc.get("account_id") or "")
            srv = str(acc.get("server_url") or CLIENTBP_SERVERS.get(reg, CLIENTBP_SERVERS["DEFAULT"])[0])
            rel = str(acc.get("act_release_version") or GEN_RELEASE_VER)
            if not (jwt and aid.isdigit() and _is_jwt_valid(jwt)):
                uid_g, pwd_g = str(acc.get("uid") or ""), str(acc.get("password") or "")
                if not (uid_g and pwd_g):
                    continue
                sess = await login_guest_jwt(http, uid_g, pwd_g, reg)
                if not sess:
                    _log(f"#{idx} {acc.get('name', uid_g)} login failed", "\033[91m")
                    continue
                jwt = sess["jwt_token"]
                aid = str(sess["account_id"])
                srv = sess["server_url"]
                rel = sess["act_release_version"]
                acc["jwt_token"] = jwt
                acc["account_id"] = aid
                acc["server_url"] = srv
                acc["act_release_version"] = rel

            ob = await _apply_newbie_onboarding(
                http, jwt, srv, rel, None,
                bio_text=DEFAULT_BIO,
                char_id=DEFAULT_CHAR_ID,
                avatar_id=DEFAULT_AVATAR_ID,
                banner_id=DEFAULT_BANNER_ID,
            )
            acc.update({
                "banner_id": ob["banner_id"],
                "banner_ok": ob["banner_ok"],
                "banner_err": ob["banner_err"],
                "avatar_id": ob["avatar_id"],
                "avatar_ok": ob["avatar_ok"],
                "bio": ob["bio"],
                "bio_ok": ob["bio_ok"],
            })
            save_account(acc)
            bn_st = "OK" if ob["banner_ok"] else ob["banner_err"]
            st_s = f"AV={'OK' if ob['avatar_ok'] else 'NO'} BIO={'OK' if ob['bio_ok'] else 'NO'} BN={bn_st}"
            _log(f"#{idx} {acc.get('name', aid)} ({aid}) -> {st_s}", "\033[92m" if ob["bio_ok"] else "\033[93m")


async def generate_and_activate_one(
    session: aiohttp.ClientSession,
    region: str,
    name_prefix: str,
    proxies: List[str],
    offset: int,
    live_vc: Tuple[str, str, str],
    bio_text: str = DEFAULT_BIO,
    char_id: int = DEFAULT_CHAR_ID,
    avatar_id: int = DEFAULT_AVATAR_ID,
    banner_id: int = DEFAULT_BANNER_ID,
) -> Tuple[Optional[Dict[str, Any]], str]:
    global _DIRECT_COOLDOWN_UNTIL
    reg_upper = canon_region(region, default="BD")
    is_ind = reg_upper == "IND"
    lang = REGION_LANG.get(reg_upper, "en")

    seed = str(uuid.uuid4())
    model, cpu, gpu, w, h, dpi, ram = random.choice(DEVICE_SPECS)
    dev_uuid = _deterministic_uuid(f"dev:{seed}")
    device_id = f"02-{dev_uuid}"
    stable_ip = _deterministic_ip(seed, reg_upper)

    gen_ua = f"GarenaMSDK/4.0.44({model};Android 13;{lang};{reg_upper};app {GEN_APP_VER} {GEN_APP_VER_CODE};)"
    password = _rand_hex(16).upper()
    name = _random_name(name_prefix)

    proxy_candidates: List[Optional[str]] = []
    now_ts = time.time()
    if proxies:
        fresh_px = [p for p in proxies if now_ts >= _BAD_PROXIES.get(p, 0.0)]
        pool = fresh_px if fresh_px else proxies
        t_pool = len(pool)
        for step in range(min(t_pool, 10)):
            proxy_candidates.append(pool[(offset + step) % t_pool])
        if now_ts >= _DIRECT_COOLDOWN_UNTIL:
            proxy_candidates.append(None)
    else:
        if now_ts < _DIRECT_COOLDOWN_UNTIL:
            await asyncio.sleep(min(2.0, _DIRECT_COOLDOWN_UNTIL - now_ts))
        proxy_candidates.append(None)

    uid = ""
    open_id = ""
    access_token = ""
    used_proxy: Optional[str] = None
    last_err = "init"

    for px in proxy_candidates:
        tmo = 5.5 if px else 8.0
        st_reg, res_reg, txt_reg = await _post_signed(
            session,
            "https://100067.connect.garena.com/api/v2/oauth/guest:register",
            {"app_id": 100067, "client_type": 2, "password": password, "source": 2},
            gen_ua,
            px,
            timeout_sec=tmo,
        )
        uid = str(res_reg.get("data", {}).get("uid") or "")
        if st_reg != 200 or not uid:
            code_r = res_reg.get("code") or res_reg.get("error") or ""
            last_err = f"Reg {st_reg} {code_r or txt_reg[:28]}"
            if px is None and (st_reg in (429, 403) or str(code_r) == "1006" or "too_many" in txt_reg.lower()):
                _DIRECT_COOLDOWN_UNTIL = time.time() + 18.0
            elif px is not None and st_reg in (0, 403, 407, 429, 502, 503):
                _BAD_PROXIES[px] = time.time() + 150.0
            continue

        st_tok, res_tok, txt_tok = await _post_signed(
            session,
            "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant",
            {
                "client_id": 100067,
                "client_secret": GEN_HKEY,
                "client_type": 2,
                "device_id": device_id,
                "password": password,
                "response_type": "token",
                "uid": int(uid),
            },
            gen_ua,
            px,
            timeout_sec=tmo,
        )
        tok_data = res_tok.get("data") if isinstance(res_tok.get("data"), dict) else res_tok
        open_id = tok_data.get("open_id") or ""
        access_token = tok_data.get("access_token") or ""
        if st_tok == 200 and open_id and access_token:
            used_proxy = px
            break
        last_err = f"Tok {st_tok} {txt_tok[:28]}"
        if px is not None:
            _BAD_PROXIES[px] = time.time() + 90.0
        uid = ""

    if not uid or not open_id or not access_token:
        return None, last_err

    _PENDING_DEVICES[str(uid)] = {
        "unique_device_id": f"Google|{dev_uuid}",
        "brand": model.split(" ")[0],
        "model": model,
        "gpu_renderer": gpu,
        "system_software": "Android OS 13 / API-33 (TQ3A.230805.001)",
        "screen_width": w,
        "screen_height": h,
        "screen_dpi": dpi,
        "memory": ram,
        "processor_details": cpu,
        "client_ip": stable_ip,
    }

    live_rel, live_cv, live_su = live_vc
    live_sign = _VERCFG_SIGN_CACHE.get(reg_upper, "")

    profiles = [(live_rel, GEN_APP_VER, GEN_APP_VER_CODE, "OB56_EXACT")]
    if live_sign and live_sign != "1.d730388340c30660":
        profiles.append((live_rel, live_cv, GEN_APP_VER_CODE, "OB56_LIVE"))
    if live_cv != GEN_APP_VER:
        profiles.append((live_rel, live_cv, GEN_APP_VER_CODE, "OB56_EXACT"))
    profiles.append((live_rel, GEN_APP_VER, GEN_APP_VER_CODE, "OB56_BAK"))

    win_v = _WIN_VARIANT.get(reg_upper)
    if win_v:
        profiles.sort(key=lambda p: 0 if p[3] == win_v else 1)

    login_servers: List[str] = []
    if live_su and live_su.startswith("http"):
        login_servers.append(live_su)
    for cand_srv in (
        ["https://loginbp.freefireind.in", "https://loginbp.ppmainecoonghj.com"]
        if is_ind else
        ["https://loginbp.ppmainecoonghj.com"]
    ):
        if cand_srv not in login_servers:
            login_servers.append(cand_srv)

    act_tmo = aiohttp.ClientTimeout(total=10, connect=3.5)
    mr_done_hosts = set()

    for act_rel, act_ver, act_ver_code, variant in profiles:
        sync_ts = int(datetime.now(timezone.utc).timestamp())
        sync_str = datetime.fromtimestamp(sync_ts + 21600, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        for login_base in login_servers:
            login_host = re.sub(r"^https?://", "", login_base).split("/")[0]
            act_headers = {
                "Accept": "*/*",
                "Accept-Encoding": "deflate, gzip",
                "Authorization": "Bearer",
                "Content-Type": "application/x-www-form-urlencoded",
                "Host": login_host,
                "ReleaseVersion": act_rel,
                "User-Agent": GEN_UA_UNITY,
                "X-GA": "v1 1",
                "X-GA-SV": str(sync_ts),
                "X-Unity-Version": GEN_UVER,
            }

            async def _do_major_register() -> int:
                nonlocal name, last_err
                st_mr = 0
                for _ in range(2):
                    reg_fields = {
                        1: name,
                        2: access_token,
                        3: open_id,
                        5: 102000007,
                        6: 4,
                        7: 1,
                        13: 1,
                        14: _encode_f14(open_id),
                        15: lang,
                        16: 2,
                        20: act_ver,
                        21: 1,
                        22: OB56_F108,
                    }
                    try:
                        async with session.post(
                            f"{login_base}/MajorRegister",
                            headers={**act_headers, "Authorization": f"Bearer {access_token}"},
                            data=aes_encrypt_ob56(build_proto(reg_fields)),
                            proxy=used_proxy,
                            timeout=act_tmo,
                        ) as mr:
                            mr_buf = await mr.read()
                            st_mr = mr.status
                            mr_dec = _decode_err_body(mr_buf)
                            if 200 <= mr.status < 300 and "DIRTY" not in mr_dec.upper():
                                mr_done_hosts.add(login_base)
                                return st_mr
                            last_err = f"MajReg {mr.status} {mr_dec[:28]}"
                            if mr.status == 503:
                                return st_mr
                    except Exception as e:
                        last_err = f"MajReg {type(e).__name__}"
                    name = f"ZX_VIP{_rand_digits(4)}"[:12]
                return st_mr

            mr_status = 200 if login_base in mr_done_hosts else await _do_major_register()
            if mr_status == 503:
                continue
            if login_base in mr_done_hosts:
                await asyncio.sleep(0.12)

            login_fields = build_ob56_login_fields(
                dev_uuid, stable_ip, reg_upper, sync_str, open_id, access_token,
                ver=act_ver, ver_code=act_ver_code, variant=variant,
                vercfg_sign=live_sign, for_get_login=False, model=model,
            )
            login_payload = aes_encrypt_ob56(build_proto(login_fields))

            ml1_buf = b""
            st_ml1 = 0
            for ml_try in range(2):
                try:
                    async with session.post(
                        f"{login_base}/MajorLogin",
                        headers=act_headers,
                        data=login_payload,
                        proxy=used_proxy,
                        timeout=act_tmo,
                    ) as ml1:
                        ml1_buf = await ml1.read()
                        st_ml1 = ml1.status
                except Exception as e:
                    last_err = f"MajLogin({variant}) {type(e).__name__}"
                    st_ml1 = 0
                    break
                if st_ml1 == 404 and ml_try == 0:
                    mr_done_hosts.discard(login_base)
                    mr_status = await _do_major_register()
                    await asyncio.sleep(0.25)
                    continue
                if st_ml1 == 503 and ml_try == 0:
                    await asyncio.sleep(0.45)
                    continue
                break

            if st_ml1 == 0:
                continue
            if _is_ban_indicator(ml1_buf) or st_ml1 == 403:
                return None, f"MajLogin HTTP {st_ml1} BANNED"
            if st_ml1 != 200:
                ml_dec = _decode_err_body(ml1_buf)
                last_err = f"MajLogin({variant}) {st_ml1} MR={mr_status} {ml_dec}".strip()
                continue

            _WIN_VARIANT[reg_upper] = variant
            t1 = parse_proto_response(ml1_buf)
            r1_raw = _parse_proto_raw_bytes(ml1_buf)
            jwt_token = t1.get(8) if isinstance(t1.get(8), str) else ""
            if not jwt_token:
                jwt_token = _extract_jwt_fallback(ml1_buf)
            if not jwt_token:
                last_err = f"MajLogin({variant}) 200 no JWT"
                continue

            raw_srv = t1.get(10) if isinstance(t1.get(10), str) else ""
            ml_city = t1.get(19) if isinstance(t1.get(19), str) else ""
            ml_state = t1.get(20) if isinstance(t1.get(20), str) else ""
            account_id = _extract_account_id_from_jwt(jwt_token) or _valid_numeric_id(t1.get(1))
            aes_buf, iv_buf = _extract_aes_key_iv(r1_raw)
            server_time = t1.get(21) if isinstance(t1.get(21), int) else int(time.time())

            if not raw_srv or not raw_srv.startswith("http"):
                region_code = "RU" if reg_upper == "CIS" else reg_upper
                try:
                    async with session.post(
                        f"{login_base}/ChooseRegion",
                        headers={**act_headers, "Authorization": f"Bearer {jwt_token}"},
                        data=aes_encrypt_ob56(build_proto({1: region_code})),
                        proxy=used_proxy,
                        timeout=act_tmo,
                    ) as cr:
                        await cr.read()
                except Exception:
                    pass
                await asyncio.sleep(0.25)
                sync_ts2 = int(datetime.now(timezone.utc).timestamp())
                sync_str2 = datetime.fromtimestamp(sync_ts2 + 21600, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                act_headers = {**act_headers, "X-GA-SV": str(sync_ts2)}
                login_payload = aes_encrypt_ob56(build_proto(build_ob56_login_fields(
                    dev_uuid, stable_ip, reg_upper, sync_str2, open_id, access_token,
                    ver=act_ver, ver_code=act_ver_code, variant=variant,
                    vercfg_sign=live_sign, for_get_login=False, model=model,
                )))
                try:
                    async with session.post(
                        f"{login_base}/MajorLogin",
                        headers=act_headers,
                        data=login_payload,
                        proxy=used_proxy,
                        timeout=act_tmo,
                    ) as ml2:
                        ml2_buf = await ml2.read()
                    if _is_ban_indicator(ml2_buf):
                        return None, "MajLogin2 BANNED"
                    t2 = parse_proto_response(ml2_buf)
                    r2_raw = _parse_proto_raw_bytes(ml2_buf)
                    jt2 = t2.get(8) if isinstance(t2.get(8), str) else _extract_jwt_fallback(ml2_buf)
                    if jt2:
                        jwt_token = jt2
                    if isinstance(t2.get(10), str) and t2[10]:
                        raw_srv = t2[10]
                    if isinstance(t2.get(19), str) and t2[19]:
                        ml_city = t2[19]
                    if isinstance(t2.get(20), str) and t2[20]:
                        ml_state = t2[20]
                    account_id = _extract_account_id_from_jwt(jwt_token) or _valid_numeric_id(t2.get(1)) or account_id
                    pair2 = _extract_aes_key_iv(r2_raw)
                    if pair2[0]:
                        aes_buf = pair2[0]
                    if pair2[1]:
                        iv_buf = pair2[1]
                    if isinstance(t2.get(21), int):
                        server_time = t2[21]
                except Exception as e:
                    last_err = f"MajLogin2 {type(e).__name__}"
                    continue

            if not account_id:
                last_err = "MajLogin no account_id"
                continue

            client_candidates: List[str] = []
            if raw_srv:
                client_candidates.append((raw_srv if raw_srv.startswith("http") else f"https://{raw_srv}").rstrip("/"))
            for c_url in CLIENTBP_SERVERS.get(reg_upper, CLIENTBP_SERVERS["DEFAULT"]):
                if c_url not in client_candidates:
                    client_candidates.append(c_url)

            srv_url = client_candidates[0]
            level = 1
            exp = 0
            likes = 0
            real_nickname = name
            func_addrs = "202.81.106.63:39698"
            info_addrs = "202.81.106.105:39800"
            gld_banners: List[int] = []
            gld_ts = int(datetime.now(timezone.utc).timestamp())
            gld_str = datetime.fromtimestamp(gld_ts + 21600, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            gld_payload = aes_encrypt_ob56(build_proto(build_ob56_login_fields(
                dev_uuid, stable_ip, reg_upper, gld_str, open_id, access_token,
                ver=act_ver, ver_code=act_ver_code, variant=variant,
                vercfg_sign=live_sign, for_get_login=True,
                city=ml_city, state=ml_state, model=model,
            )))
            for c_url in client_candidates:
                c_host = re.sub(r"^https?://", "", c_url).split("/")[0]
                try:
                    async with session.post(
                        f"{c_url}/GetLoginData",
                        headers={**act_headers, "Host": c_host, "X-GA-SV": str(gld_ts), "Authorization": f"Bearer {jwt_token}"},
                        data=gld_payload,
                        proxy=used_proxy,
                        timeout=act_tmo,
                    ) as gld:
                        if gld.status == 200:
                            srv_url = c_url
                            gld_raw = await gld.read()
                            gld_banners = scan_item_ids(gld_raw)["banners"]
                            gtree = parse_proto_response(gld_raw)
                            if isinstance(gtree.get(4), str) and gtree[4]:
                                real_nickname = gtree[4]
                            if isinstance(gtree.get(6), int):
                                level = gtree[6]
                            if isinstance(gtree.get(7), int):
                                exp = gtree[7]
                            if isinstance(gtree.get(8), int):
                                likes = gtree[8]
                            if isinstance(gtree.get(14), str) and ":" in gtree[14]:
                                func_addrs = gtree[14]
                            if isinstance(gtree.get(32), str) and ":" in gtree[32]:
                                info_addrs = gtree[32]
                            break
                except Exception:
                    continue

            onboard = await _apply_newbie_onboarding(
                session, jwt_token, srv_url, act_rel, used_proxy,
                bio_text=bio_text, char_id=char_id, avatar_id=avatar_id,
                banner_id=banner_id, extra_banners=gld_banners,
            )

            return {
                "name": real_nickname,
                "region": reg_upper,
                "uid": int(uid) if str(uid).isdigit() else uid,
                "password": password,
                "account_id": str(account_id),
                "level": level,
                "exp": exp,
                "likes": likes,
                "gen_release_version": GEN_RELEASE_VER,
                "act_release_version": act_rel,
                "server_url": srv_url,
                "functional_addrs": func_addrs,
                "informational_addrs": info_addrs,
                "server_time": int(server_time),
                "aes_ak": aes_buf.hex() if aes_buf else OB56_AES_KEY.hex(),
                "iv_i": iv_buf.hex() if iv_buf else OB56_AES_IV.hex(),
                "open_id": open_id,
                "access_token": access_token,
                "jwt_token": jwt_token,
                "roles_ok": onboard["roles_ok"],
                "award_ok": onboard["award_ok"],
                "avatar_id": onboard["avatar_id"],
                "avatar_ok": onboard["avatar_ok"],
                "banner_id": onboard["banner_id"],
                "banner_ok": onboard["banner_ok"],
                "banner_err": onboard["banner_err"],
                "bio": onboard["bio"],
                "bio_ok": onboard["bio_ok"],
                "proxy_used": used_proxy or "DIRECT",
                "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }, "OK"

    return None, last_err


def _render_progress(region: str, done: int, total: int, status: str, uid_list: List[str], elapsed: float) -> None:
    bar_len = 16
    filled = int(bar_len * done / total) if total > 0 else 0
    bar = "█" * filled + "░" * (bar_len - filled)
    pct = int(100 * done / total) if total > 0 else 0
    t_str = datetime.now().strftime("%H:%M:%S")
    px_tag = f"P:{len(_PROXIES)}" if _PROXIES else "DIR"
    uid_tail = f" | ID:{uid_list[-1]}" if uid_list else ""
    print(
        f"\033[90m[{t_str}] \033[1;96m[ZX TURBO · {region:<3} · {px_tag}] "
        f"\033[93m[{bar}] {pct:3d}% ({done}/{total}) \033[90m{elapsed:.1f}s \033[97m{status}\033[92m{uid_tail}\033[0m",
        flush=True,
    )


async def auto_generate_accounts(
    count: int = 5,
    region: str = "BD",
    name_prefix: str = "ZX",
    workers: Optional[int] = None,
    bio_text: str = DEFAULT_BIO,
    char_id: int = DEFAULT_CHAR_ID,
    avatar_id: int = DEFAULT_AVATAR_ID,
    banner_id: int = DEFAULT_BANNER_ID,
) -> List[Dict[str, Any]]:
    global _PROXIES
    reg = canon_region(region, default="BD")
    _PROXIES = load_proxies()
    created_accounts: List[Dict[str, Any]] = []
    created_ids: List[str] = []
    loop = asyncio.get_running_loop()
    started = time.monotonic()

    default_w = GEN_PROXY_WORKERS if _PROXIES else GEN_DIRECT_WORKERS
    worker_cnt = max(1, min(40, int(workers or default_w)))
    worker_cnt = min(worker_cnt, max(count * 2, 4))

    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_ctx, limit=worker_cnt * 3, ttl_dns_cache=300)
    timeout = aiohttp.ClientTimeout(total=12, connect=3.5)

    stop_ev = asyncio.Event()
    state_lock = asyncio.Lock()
    attempt_counter = 0
    max_attempts = max(30, count * 15)
    last_err_shown = 0.0

    async with aiohttp.ClientSession(connector=conn, timeout=timeout) as session:
        live_vc = await _fetch_live_vercfg(session, reg)
        _render_progress(reg, 0, count, f"Turbo x{worker_cnt} ({live_vc[0]})...", created_ids, 0.0)

        async def _worker(wid: int) -> None:
            nonlocal attempt_counter, last_err_shown
            while not stop_ev.is_set():
                async with state_lock:
                    if len(created_accounts) >= count or attempt_counter >= max_attempts:
                        stop_ev.set()
                        return
                    attempt_counter += 1
                    my_offset = (attempt_counter * 7) + (wid * 13)

                try:
                    acc_obj, reason = await generate_and_activate_one(
                        session,
                        reg,
                        name_prefix,
                        _PROXIES,
                        my_offset,
                        live_vc,
                        bio_text=bio_text,
                        char_id=char_id,
                        avatar_id=avatar_id,
                        banner_id=banner_id,
                    )
                except asyncio.CancelledError:
                    return
                except Exception as e:
                    acc_obj, reason = None, f"{type(e).__name__}: {str(e)[:32]}"

                if not acc_obj:
                    now_m = time.monotonic()
                    if now_m - last_err_shown > 4.0 and not stop_ev.is_set():
                        last_err_shown = now_m
                        _log(f"Retry ({reason})", "\033[91m")
                    await asyncio.sleep(0.15)
                    continue

                keep = False
                async with state_lock:
                    if len(created_accounts) < count:
                        created_accounts.append(acc_obj)
                        created_ids.append(str(acc_obj.get("account_id") or acc_obj.get("uid")))
                        keep = True
                        if len(created_accounts) >= count:
                            stop_ev.set()

                if keep:
                    await loop.run_in_executor(None, save_account, acc_obj)
                    _render_progress(
                        reg,
                        len(created_accounts),
                        count,
                        f"{acc_obj.get('name', '')} OK!",
                        created_ids,
                        time.monotonic() - started,
                    )

        tasks = [asyncio.create_task(_worker(i)) for i in range(worker_cnt)]
        try:
            await stop_ev.wait()
        finally:
            for t in tasks:
                if not t.done():
                    t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    await loop.run_in_executor(None, flush_devices)
    return created_accounts


def _print_summary(accounts: List[Dict[str, Any]], region: str, elapsed: float) -> None:
    w = 46
    bc = "\033[1;92m" if accounts else "\033[1;91m"
    print(f"\n{bc}┏{'━' * w}┓\033[0m")
    print(_box_row(f"      \033[1;93m✦ \033[1;97mZX TURBO COMPLETE · {region:<3} ({elapsed:.1f}s) \033[1;93m✦\033[0m", w, bc))
    print(f"{bc}┣{'━' * w}┫\033[0m")
    for idx, a in enumerate(accounts, 1):
        nick = str(a.get("name") or "ZX")[:9]
        aid = str(a.get("account_id") or a.get("uid"))[:11]
        av = "AV" if a.get("avatar_ok") else "--"
        bi = "BI" if a.get("bio_ok") else "--"
        bn = "BN" if a.get("banner_ok") else "--"
        print(_box_row(f" \033[90m{idx:>2}.\033[1;97m {nick:<9} \033[96m{aid:<11} \033[92m{av}/{bi}/{bn}\033[0m", w, bc))
    print(f"{bc}┣{'━' * w}┫\033[0m")
    print(_box_row(f"  \033[90mColor Bio:\033[92m Active  \033[90mAvatar:\033[96m {DEFAULT_AVATAR_ID}\033[0m", w, bc))
    print(_box_row("  \033[90mSaved    :\033[92m accounts.json & accounts.txt\033[0m", w, bc))
    print(f"{bc}┗{'━' * w}┛\033[0m\n", flush=True)


async def interactive_gen() -> List[Dict[str, Any]]:
    loop = asyncio.get_running_loop()

    async def _ask(prompt: str) -> str:
        return (await loop.run_in_executor(None, input, prompt)).strip()

    w = 46
    bc = "\033[1;96m"
    px_cnt = len(load_proxies())
    default_w = GEN_PROXY_WORKERS if px_cnt > 0 else GEN_DIRECT_WORKERS
    px_lbl = f"\033[1;92m{px_cnt} Loaded\033[0m" if px_cnt > 0 else "\033[93mDIRECT Mode\033[0m"

    os.system("cls" if os.name == "nt" else "clear")
    print(f"{bc}┏{'━' * w}┓\033[0m")
    print(_box_row("     \033[1;93m✦ \033[1;97mZX TURBO GEN \033[96m· COLOR BIO+AV \033[1;93m✦\033[0m", w, bc))
    print(_box_row(f"     \033[90mBy ZX Jihad | Proxy: {px_lbl}", w, bc))
    print(f"{bc}┣{'━' * w}┫\033[0m")
    for i in range(0, len(REGION_LABELS), 2):
        left_c, left_n = REGION_LABELS[i]
        left_s = f"\033[1;92m[{i + 1:>2}]\033[97m {left_c:<3} \033[90m{left_n[:8]:<8}\033[0m"
        if i + 1 < len(REGION_LABELS):
            right_c, right_n = REGION_LABELS[i + 1]
            right_s = f"\033[1;95m[{i + 2:>2}]\033[97m {right_c:<3} \033[90m{right_n[:8]:<8}\033[0m"
            print(_box_row(f" {left_s} {right_s}", w, bc))
        else:
            print(_box_row(f" {left_s}", w, bc))
    print(_box_row(" \033[1;93m[ 0]\033[97m Apply Color Bio+Avatar on accounts.json\033[0m", w, bc))
    print(f"{bc}┣{'━' * w}┫\033[0m")
    print(_box_row(f" \033[90mBio   :\033[92m {DEFAULT_BIO[:34]}...\033[0m", w, bc))
    print(_box_row(f" \033[90mAvatar:\033[96m {DEFAULT_AVATAR_ID}  \033[90mBanner:\033[93m {DEFAULT_BANNER_ID}\033[0m", w, bc))
    print(f"{bc}┗{'━' * w}┛\033[0m")

    r_in = (await _ask("\033[1;96m ╰─➤ Region [1 = BD, 0 = Fix Existing]: \033[0m")).upper()
    if r_in == "0":
        await fix_existing_accounts_profiles()
        return []

    region = "BD"
    if r_in.isdigit() and 1 <= int(r_in) <= len(REGION_LABELS):
        region = REGION_LABELS[int(r_in) - 1][0]
    elif r_in:
        region = canon_region(r_in, default="BD")

    c_in = await _ask("\033[1;93m ╰─➤ Account Count [5]: \033[0m")
    count = int(c_in) if c_in.isdigit() and int(c_in) > 0 else 5

    p_in = await _ask("\033[1;95m ╰─➤ Name Prefix [ZX]: \033[0m")
    prefix = p_in.upper() if p_in else "ZX"

    w_in = await _ask(f"\033[1;92m ╰─➤ Turbo Workers [{default_w}, max 40]: \033[0m")
    workers = int(w_in) if w_in.isdigit() and int(w_in) > 0 else default_w

    print(
        f"\n\033[1;92m ✓ TURBO: {count}x {region} ({prefix}) | Workers:{workers} | Color Bio + Avatar\033[0m\n",
        flush=True,
    )
    t0 = time.monotonic()
    created = await auto_generate_accounts(
        count=count,
        region=region,
        name_prefix=prefix,
        workers=workers,
        bio_text=DEFAULT_BIO,
        char_id=DEFAULT_CHAR_ID,
        avatar_id=DEFAULT_AVATAR_ID,
        banner_id=DEFAULT_BANNER_ID,
    )
    _print_summary(created, region, time.monotonic() - t0)
    return created


if __name__ == "__main__":
    try:
        asyncio.run(interactive_gen())
    except KeyboardInterrupt:
        print("\n\033[93m[ZX TURBO] Stopped.\033[0m")
