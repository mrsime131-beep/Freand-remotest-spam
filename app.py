import asyncio
import base64
import json
import os
import re
import socket
import ssl
import sys
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import aiohttp
from flask import Flask, jsonify, request

import gen

try:
    import get_proxy
except Exception:
    get_proxy = None

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

app = Flask(__name__)

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
W = 52
BACKUP_PROXY_TARGET = 200
MIN_PROXY_THRESHOLD = 30
PROXY_COOLDOWN_SEC = 120.0
MAX_SEND_COUNT = 500

_PX_LOCK = threading.Lock()
_PX_LIST: List[str] = []
_PX_IDX = 0
_PX_BAD_UNTIL: Dict[str, float] = {}
_PX_REFILLING = False


class C:
    R = "\033[0m"
    DIM = "\033[90m"
    G = "\033[1;92m"
    C = "\033[1;96m"
    Y = "\033[1;93m"
    RD = "\033[1;91m"
    W = "\033[1;97m"


def _vis_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


def _row(text: str, bc: str = C.C) -> str:
    pad_n = max(0, W - 1 - _vis_len(text))
    return f"{bc}┃{C.R} {text}{' ' * pad_n}{bc}┃{C.R}"


def _top(bc: str = C.C) -> str:
    return f"{bc}┏{'━' * W}┓{C.R}"


def _mid(bc: str = C.C) -> str:
    return f"{bc}┣{'━' * W}┫{C.R}"


def _bot(bc: str = C.C) -> str:
    return f"{bc}┗{'━' * W}┛{C.R}"


def _canon(region: Any, default: str = "BD") -> str:
    if hasattr(gen, "canon_region"):
        return gen.canon_region(region, default=default)
    r = str(region or "").strip().upper()
    aliases = {
        "IN": "IND", "INDIA": "IND", "BANGLADESH": "BD", "INDONESIA": "ID",
        "SINGAPORE": "SG", "VIETNAM": "VN", "THAILAND": "TH", "PAKISTAN": "PK",
        "MENA": "ME", "MEA": "ME", "BRAZIL": "BR", "LATAM": "SAC", "RU": "CIS",
    }
    r = aliases.get(r, r)
    return r if r in gen.REGION_LANG else default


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


def _default_server(region: str) -> str:
    r = _canon(region, default="BD")
    if r == "IND":
        return "https://clientbp.freefireind.in"
    if r in ("BR", "SAC"):
        return "https://client.us.freefiremobile.com"
    return "https://clientbp.ppmainecoonghj.com"


def _filter_accounts_by_server(accounts: List[Dict[str, Any]], server_name: str) -> List[Dict[str, Any]]:
    target_reg = _canon(server_name, default="BD")
    matched: List[Dict[str, Any]] = []
    for acc in accounts:
        raw_reg = str(acc.get("region") or "").strip()
        if not raw_reg:
            matched.append(acc)
            continue
        if _canon(raw_reg, default="") == target_reg:
            matched.append(acc)
    return matched


def _reload_proxies() -> List[str]:
    global _PX_LIST
    try:
        loaded = list(gen.load_proxies() or [])
    except Exception:
        loaded = []
    with _PX_LOCK:
        _PX_LIST = loaded[:BACKUP_PROXY_TARGET]
        return list(_PX_LIST)


def _healthy_proxy_count() -> int:
    now = time.time()
    with _PX_LOCK:
        return sum(1 for p in _PX_LIST if now >= _PX_BAD_UNTIL.get(p, 0.0))


def _trigger_background_refill() -> None:
    global _PX_REFILLING
    if get_proxy is None:
        return
    with _PX_LOCK:
        if _PX_REFILLING:
            return
        _PX_REFILLING = True

    def _job() -> None:
        global _PX_REFILLING, _PX_LIST, _PX_BAD_UNTIL
        try:
            live = get_proxy.harvest_proxies(target_count=BACKUP_PROXY_TARGET, workers=80, quiet=True)
            if live:
                with _PX_LOCK:
                    _PX_LIST = list(live[:BACKUP_PROXY_TARGET])
                    _PX_BAD_UNTIL.clear()
        except Exception:
            pass
        finally:
            with _PX_LOCK:
                _PX_REFILLING = False

    threading.Thread(target=_job, daemon=True).start()


def _acquire_proxy_fast(used_in_req: set) -> Optional[str]:
    global _PX_IDX
    now = time.time()
    with _PX_LOCK:
        if not _PX_LIST:
            return None
        total = len(_PX_LIST)
        for _ in range(total):
            px = _PX_LIST[_PX_IDX % total]
            _PX_IDX = (_PX_IDX + 1) % total
            if px in used_in_req:
                continue
            if now >= _PX_BAD_UNTIL.get(px, 0.0):
                used_in_req.add(px)
                return px
        for _ in range(total):
            px = _PX_LIST[_PX_IDX % total]
            _PX_IDX = (_PX_IDX + 1) % total
            if now >= _PX_BAD_UNTIL.get(px, 0.0):
                return px
    return None


def _mark_proxy_bad(px: str) -> None:
    if not px:
        return
    with _PX_LOCK:
        _PX_BAD_UNTIL[px] = time.time() + PROXY_COOLDOWN_SEC
    if _healthy_proxy_count() < MIN_PROXY_THRESHOLD:
        _trigger_background_refill()


async def _send_request_http(
    http: aiohttp.ClientSession,
    own_uid: int,
    target_uid: int,
    jwt_token: str,
    server_url: str,
    release_ver: str,
    proxy: Optional[str] = None,
) -> Tuple[bool, int, str]:
    srv = server_url.rstrip("/")
    hdrs = gen._client_headers(jwt_token, srv, release_ver)
    payload = gen.aes_encrypt_ob56(
        gen.build_proto({1: int(own_uid), 2: int(target_uid), 4: 1})
    )
    tmo = aiohttp.ClientTimeout(total=3.2, connect=1.8) if proxy else aiohttp.ClientTimeout(total=6.0, connect=2.5)
    try:
        async with http.post(
            f"{srv}/RequestAddingFriend",
            headers=hdrs,
            data=payload,
            proxy=proxy,
            timeout=tmo,
        ) as resp:
            raw = await resp.read()
            if 200 <= resp.status < 300:
                return True, resp.status, "OK"
            reason = gen._decode_err_body(raw) if raw else f"HTTP {resp.status}"
            return False, resp.status, reason or f"HTTP {resp.status}"
    except Exception as e:
        return False, 0, f"{type(e).__name__}: {str(e)[:32]}"


async def _send_count_accounts(target_uid: int, server_name: str, send_count: int) -> Dict[str, Any]:
    reg = _canon(server_name, default="BD")
    all_accounts = gen.load_json_accounts()
    if not all_accounts:
        return {
            "status": "failed",
            "target_uid": target_uid,
            "server_name": reg,
            "requested_send": send_count,
            "total_accounts": 0,
            "sent_count": 0,
            "failed_count": 0,
            "error": "accounts.json is empty. Run python gen.py first.",
            "developer": "ZX Jihad",
        }

    pool = _filter_accounts_by_server(all_accounts, reg)
    if not pool:
        avail = sorted({_canon(a.get("region"), default="?") for a in all_accounts})
        return {
            "status": "failed",
            "target_uid": target_uid,
            "server_name": reg,
            "requested_send": send_count,
            "total_accounts": 0,
            "sent_count": 0,
            "failed_count": 0,
            "error": f"No {reg} accounts in accounts.json (available: {', '.join(avail)})",
            "developer": "ZX Jihad",
        }

    targets = pool[:send_count]

    if _healthy_proxy_count() == 0:
        _reload_proxies()
    if _healthy_proxy_count() < MIN_PROXY_THRESHOLD:
        _trigger_background_refill()

    has_px = _healthy_proxy_count() > 0
    used_in_req: set = set()
    sem = asyncio.Semaphore(25 if has_px else 8)
    save_lock = asyncio.Lock()

    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_ctx, limit=60, ttl_dns_cache=300)

    async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=10)) as http:
        async def _refresh_session(acc: Dict[str, Any], acc_reg: str) -> Tuple[bool, str, str, str, str]:
            uid_g = str(acc.get("uid") or "")
            pwd_g = str(acc.get("password") or "")
            if not (uid_g and pwd_g):
                return False, "", "", "", ""
            sess = await gen.login_guest_jwt(http, uid_g, pwd_g, acc_reg)
            if not sess:
                return False, "", "", "", ""
            jwt_n = sess["jwt_token"]
            aid_n = str(sess["account_id"])
            srv_n = sess["server_url"]
            rel_n = sess["act_release_version"]
            async with save_lock:
                acc["jwt_token"] = jwt_n
                acc["account_id"] = aid_n
                acc["server_url"] = srv_n
                acc["act_release_version"] = rel_n
                acc["region"] = acc_reg
                gen.save_account(acc)
            return True, jwt_n, aid_n, srv_n, rel_n

        async def _send_one(acc: Dict[str, Any]) -> Dict[str, Any]:
            async with sem:
                acc_reg = _canon(acc.get("region") or reg, default=reg)
                jwt = str(acc.get("jwt_token") or acc.get("token") or "")
                aid_s = str(acc.get("account_id") or "")
                srv_url = str(acc.get("server_url") or _default_server(acc_reg))
                rel_ver = str(acc.get("act_release_version") or gen.GEN_RELEASE_VER)
                nick = str(acc.get("name") or "ZX")

                if not (jwt and aid_s.isdigit() and _is_jwt_valid(jwt)):
                    ref_ok, jwt, aid_s, srv_url, rel_ver = await _refresh_session(acc, acc_reg)
                    if not ref_ok:
                        return {
                            "from_account_id": aid_s,
                            "from_name": nick,
                            "sent": False,
                            "http_code": 0,
                            "proxy_used": "NONE",
                            "error": "MajorLogin refresh failed",
                        }

                px = _acquire_proxy_fast(used_in_req)
                ok, code, reason = await _send_request_http(
                    http, int(aid_s), target_uid, jwt, srv_url, rel_ver, proxy=px
                )
                used_lbl = px or "DIRECT"

                if not ok and px:
                    _mark_proxy_bad(px)
                    px2 = _acquire_proxy_fast(used_in_req)
                    if px2:
                        ok2, code2, reason2 = await _send_request_http(
                            http, int(aid_s), target_uid, jwt, srv_url, rel_ver, proxy=px2
                        )
                        used_lbl = px2
                        if ok2 or code2 != 0:
                            ok, code, reason = ok2, code2, reason2
                    if not ok and code == 0:
                        ok3, code3, reason3 = await _send_request_http(
                            http, int(aid_s), target_uid, jwt, srv_url, rel_ver, proxy=None
                        )
                        if ok3 or code3 != 0:
                            ok, code, reason = ok3, code3, reason3
                            used_lbl = "DIRECT"

                if not ok and (code in (401, 403) or "TOKEN" in reason.upper() or "EXPIRE" in reason.upper()):
                    ref_ok, jwt, aid_s, srv_url, rel_ver = await _refresh_session(acc, acc_reg)
                    if ref_ok:
                        ok, code, reason = await _send_request_http(
                            http, int(aid_s), target_uid, jwt, srv_url, rel_ver, proxy=None
                        )
                        used_lbl = "DIRECT"

                item: Dict[str, Any] = {
                    "from_account_id": aid_s,
                    "from_name": nick,
                    "sent": ok,
                    "http_code": code,
                    "proxy_used": used_lbl,
                }
                if not ok:
                    item["error"] = reason
                return item

        raw_results = await asyncio.gather(*(_send_one(a) for a in targets), return_exceptions=True)

    results: List[Dict[str, Any]] = []
    for r in raw_results:
        if isinstance(r, dict):
            results.append(r)
        else:
            results.append({"from_account_id": "", "from_name": "", "sent": False, "http_code": 0, "error": str(r)})

    sent_cnt = sum(1 for x in results if x.get("sent"))
    fail_cnt = len(results) - sent_cnt
    ts = datetime.now().strftime("%H:%M:%S")
    col = C.G if sent_cnt > 0 else C.RD
    print(
        f"{C.DIM}[{ts}]{C.R} {col}[SEND · {reg}]{C.R} UID={target_uid} -> "
        f"{C.G}{sent_cnt}/{len(results)} Sent{C.R} {C.DIM}(Pool:{len(pool)} Px:{_healthy_proxy_count()}){C.R}",
        flush=True,
    )

    return {
        "status": "success" if sent_cnt > 0 else "failed",
        "target_uid": target_uid,
        "server_name": reg,
        "requested_send": send_count,
        "available_accounts": len(pool),
        "total_accounts": len(results),
        "sent_count": sent_cnt,
        "failed_count": fail_cnt,
        "backup_proxies_ready": _healthy_proxy_count(),
        "results": results,
        "developer": "ZX Jihad",
    }


@app.route("/send", methods=["GET", "POST"])
def send_friend():
    raw_uid = request.args.get("uid")
    raw_srv = request.args.get("server_name") or request.args.get("region") or request.args.get("server")
    raw_send = request.args.get("send") or request.args.get("count")

    if request.is_json:
        body = request.get_json(silent=True) or {}
        if raw_uid is None:
            raw_uid = body.get("uid")
        if raw_srv is None:
            raw_srv = body.get("server_name") or body.get("region") or body.get("server")
        if raw_send is None:
            raw_send = body.get("send") or body.get("count")

    uid_s = str(raw_uid or "").strip()
    if not uid_s.isdigit():
        return jsonify({
            "status": "failed",
            "error": "Use GET /send?uid=TARGET_UID&server_name=bd&send=5",
        }), 400

    server_name = str(raw_srv or "bd").strip()
    all_accs = _filter_accounts_by_server(gen.load_json_accounts(), server_name)
    default_cnt = len(all_accs) if all_accs else 1
    try:
        send_count = int(str(raw_send).strip()) if raw_send is not None and str(raw_send).strip() else default_cnt
    except Exception:
        send_count = default_cnt
    send_count = max(1, min(MAX_SEND_COUNT, send_count))

    res = asyncio.run(_send_count_accounts(int(uid_s), server_name, send_count))
    return jsonify(res), (200 if res.get("sent_count", 0) > 0 else 500)


def _print_banner(port: int) -> None:
    os.system("cls" if os.name == "nt" else "clear")
    _reload_proxies()
    px_cnt = _healthy_proxy_count()
    if px_cnt < MIN_PROXY_THRESHOLD:
        _trigger_background_refill()
    accs = gen.load_json_accounts()
    by_reg: Dict[str, int] = {}
    for a in accs:
        r = _canon(a.get("region"), default="BD")
        by_reg[r] = by_reg.get(r, 0) + 1
    reg_summary = " ".join(f"{k}:{v}" for k, v in sorted(by_reg.items())) if by_reg else "0 (Run gen.py)"
    px_lbl = f"{C.G}{px_cnt}/{BACKUP_PROXY_TARGET} Live{C.R}" if px_cnt >= MIN_PROXY_THRESHOLD else f"{C.Y}{px_cnt} (Refilling 200...){C.R}"
    print(_top(C.C))
    print(_row(f"      {C.Y}✦ {C.W}ZX FAST FRIEND API {C.C}· OB56 {C.Y}✦{C.R}", C.C))
    print(_row(f"       {C.DIM}By ZX Jihad · 1-Proxy-Per-Req + Count{C.R}", C.C))
    print(_mid(C.C))
    print(_row(f" {C.G}POOL  :{C.W} {reg_summary[:42]}{C.R}", C.C))
    print(_row(f" {C.Y}PROXY :{C.R} {px_lbl}", C.C))
    print(_row(f" {C.C}GET   :{C.W} /send?uid=UID&server_name=bd&send=5{C.R}", C.C))
    print(_row(f" {C.W}URL   :{C.W} http://127.0.0.1:{port}/send?uid=...{C.R}", C.C))
    print(_bot(C.C), flush=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    _print_banner(port)
    app.run(host="0.0.0.0", port=port, threaded=True)