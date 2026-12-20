import os
import re
import sys
import time
from collections import deque
from concurrent.futures import (
    FIRST_COMPLETED,
    ThreadPoolExecutor,
    as_completed,
    wait,
)
from urllib.request import ProxyHandler, Request, build_opener, urlopen

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROXY_FILE = os.path.join(CURRENT_DIR, "proxy.txt")
PROXIES_FILE = os.path.join(CURRENT_DIR, "proxies.txt")

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
IP_PORT_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}:\d{1,5}\b")

SOURCES = [
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=all&ssl=all&anonymity=all",
    "https://api.proxyscrape.com/v3/free-proxy-list/get?request=displayproxies&protocol=http&proxy_format=ipport&format=text&timeout=5000",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/https.txt",
    "https://raw.githubusercontent.com/prxchk/proxy-list/main/http.txt",
    "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/http/http.txt",
    "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/https/https.txt",
    "https://raw.githubusercontent.com/Zaeem20/FREE_PROXIES_LIST/master/http.txt",
    "https://raw.githubusercontent.com/Zaeem20/FREE_PROXIES_LIST/master/https.txt",
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt",
    "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/https.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/https.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
    "https://raw.githubusercontent.com/sunny9577/proxy-scraper/master/generated/http_proxies.txt",
]

TEST_URLS = [
    "http://httpbin.org/ip",
    "http://ip-api.com/json/?fields=query",
]

TARGET_COUNT = 200
SOURCE_WORKERS = 12
DEFAULT_WORKERS = 80
MAX_WORKERS = 120
MAX_CANDIDATES = 4000
SOURCE_TIMEOUT = 6
CHECK_TIMEOUT = 2.5


def _vis_len(value: str) -> int:
    return len(ANSI_RE.sub("", value))


def _box_line(text: str, width: int = 44, bc: str = "\033[1;96m") -> str:
    pad = max(0, width - 1 - _vis_len(text))
    return f"{bc}┃\033[0m {text}{' ' * pad}{bc}┃\033[0m"


def _print_banner() -> None:
    width = 44
    bc = "\033[1;96m"
    print(f"\n{bc}┏{'━' * width}┓\033[0m")
    print(_box_line("      \033[1;93m✦ \033[1;97mZX PROXY HARVESTER \033[96m· TURBO \033[1;93m✦\033[0m", width, bc))
    print(_box_line("      \033[90mBy ZX Jihad · Live IP Verifier\033[0m", width, bc))
    print(f"{bc}┗{'━' * width}┛\033[0m", flush=True)


def _valid_ip_port(value: str) -> bool:
    try:
        ip, port_text = value.rsplit(":", 1)
        port = int(port_text)
        octets = ip.split(".")
        return (
            len(octets) == 4
            and 1 <= port <= 65535
            and all(part.isdigit() and 0 <= int(part) <= 255 for part in octets)
        )
    except (ValueError, TypeError):
        return False


def _fetch_source(url: str) -> list:
    try:
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 ZX-Proxy-Harvester"})
        with urlopen(request, timeout=SOURCE_TIMEOUT) as response:
            if response.status != 200:
                return []
            body = response.read(2_000_000).decode("utf-8", errors="ignore")

        found = set()
        for match in IP_PORT_RE.findall(body):
            if _valid_ip_port(match):
                found.add(f"http://{match}")
        return list(found)
    except Exception:
        return []


def fetch_all_candidates(quiet: bool = False) -> list:
    if not quiet:
        print(
            f"\033[96m[ZX THREAD] Fetching {len(SOURCES)} sources...\033[0m",
            flush=True,
        )

    found = set()
    with ThreadPoolExecutor(max_workers=min(SOURCE_WORKERS, len(SOURCES))) as executor:
        futures = {executor.submit(_fetch_source, url): url for url in SOURCES}
        for future in as_completed(futures):
            try:
                items = future.result()
                before = len(found)
                found.update(items)
                added = len(found) - before
                if not quiet:
                    print(
                        f"\033[92m[ZX FETCH] +{added} new | {len(found)} unique proxies\033[0m",
                        flush=True,
                    )
            except Exception:
                continue

    return list(found)


def _check_proxy(proxy: str):
    opener = build_opener(ProxyHandler({"http": proxy, "https": proxy}))
    for test_url in TEST_URLS:
        started = time.monotonic()
        try:
            request = Request(
                test_url,
                headers={"User-Agent": "Mozilla/5.0 ZX-Proxy-Checker", "Connection": "close"},
            )
            with opener.open(request, timeout=CHECK_TIMEOUT) as response:
                payload = response.read(4096)
                if response.status == 200 and payload:
                    latency_ms = int((time.monotonic() - started) * 1000)
                    return latency_ms, proxy
        except Exception:
            continue
    return None


def _save_proxies(proxies: list) -> None:
    data = "\n".join(proxies) + ("\n" if proxies else "")
    for path in (PROXY_FILE, PROXIES_FILE):
        temp_path = path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as file:
            file.write(data)
        os.replace(temp_path, path)


def verify_proxies(candidates: list, target: int, workers: int, quiet: bool = False) -> list:
    candidates = candidates[:MAX_CANDIDATES]
    total = len(candidates)
    alive = []
    checked = 0
    candidate_queue = deque(candidates)
    pending = {}

    if not quiet:
        print(
            f"\033[92m[ZX THREAD] Testing {total} candidates with {workers} workers...\033[0m",
            flush=True,
        )

    executor = ThreadPoolExecutor(max_workers=workers)
    try:
        while candidate_queue and len(pending) < workers:
            proxy = candidate_queue.popleft()
            pending[executor.submit(_check_proxy, proxy)] = proxy

        while pending and len(alive) < target:
            completed, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in completed:
                pending.pop(future, None)
                checked += 1
                try:
                    result = future.result()
                except Exception:
                    result = None

                if result:
                    alive.append(result)
                    if not quiet:
                        count = len(alive)
                        bar_width = 16
                        filled = int(bar_width * count / target)
                        bar = "█" * filled + "░" * (bar_width - filled)
                        percent = int(100 * count / target)
                        latency, live_proxy = result
                        print(
                            f"\033[90m[{time.strftime('%H:%M:%S')}] \033[1;96m[ZX LIVE] "
                            f"\033[93m[{bar}] {percent:3d}% ({count}/{target}) "
                            f"\033[92m{latency}ms \033[97m{live_proxy}\033[0m",
                            flush=True,
                        )
                elif not quiet and checked % 50 == 0:
                    print(
                        f"\033[90m[ZX CHECK] {checked}/{total} checked | {len(alive)} live\033[0m",
                        flush=True,
                    )

                if len(alive) >= target:
                    break

                if candidate_queue:
                    next_proxy = candidate_queue.popleft()
                    pending[executor.submit(_check_proxy, next_proxy)] = next_proxy

            if len(alive) >= target:
                break
    except KeyboardInterrupt:
        if not quiet:
            print("\n\033[93m[ZX THREAD] Stop requested...\033[0m", flush=True)
    finally:
        for future in pending:
            future.cancel()
        executor.shutdown(wait=False, cancel_futures=True)

    return alive


def harvest_proxies(target_count: int = TARGET_COUNT, workers: int = DEFAULT_WORKERS, quiet: bool = False) -> list:
    if not quiet:
        _print_banner()
    started = time.monotonic()
    candidates = fetch_all_candidates(quiet=quiet)
    if not candidates:
        return []

    alive = verify_proxies(candidates, target_count, workers, quiet=quiet)
    alive.sort(key=lambda item: item[0])
    final_list = [proxy for _, proxy in alive[:target_count]]
    elapsed = time.monotonic() - started

    if final_list:
        _save_proxies(final_list)
        if not quiet:
            width = 44
            bc = "\033[1;92m"
            print(f"\n{bc}┏{'━' * width}┓\033[0m")
            print(_box_line(f"  \033[1;92m✓ Saved {len(final_list)} Live Proxies ({elapsed:.1f}s)\033[0m", width, bc))
            print(_box_line(f"  \033[90mFastest:\033[97m {alive[0][0]}ms  \033[90mSaved:\033[96m proxy.txt\033[0m", width, bc))
            print(f"{bc}┗{'━' * width}┛\033[0m\n", flush=True)
    return final_list


def _positive_int(prompt: str, default: int, maximum: int) -> int:
    try:
        raw = input(prompt).strip()
        value = int(raw) if raw else default
        if value < 1:
            return default
        return min(value, maximum)
    except (ValueError, EOFError, KeyboardInterrupt):
        return default


def main() -> None:
    target = _positive_int(
        f"\033[1;96m ╰─➤ How many live proxies? [{TARGET_COUNT}]: \033[0m",
        TARGET_COUNT,
        MAX_CANDIDATES,
    )
    workers = _positive_int(
        f"\033[1;96m ╰─➤ IP worker threads [{DEFAULT_WORKERS}, max {MAX_WORKERS}]: \033[0m",
        DEFAULT_WORKERS,
        MAX_WORKERS,
    )
    harvest_proxies(target, workers, quiet=False)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\033[93m[ZX PROXY] Stopped by user.\033[0m", flush=True)
