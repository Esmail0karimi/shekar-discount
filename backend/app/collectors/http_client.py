"""کلاینت HTTP امن برای Collectorها.

قوانین:
- timeout و محدودیت حجم پاسخ
- User-Agent شفاف (شناسایی ربات)
- رعایت robots.txt (در صورت عدم دسترسی به آن، در همان اجرا از خزیدن صرف‌نظر می‌شود)
- محدودیت نرخ هر دامنه (حداقل فاصله بین درخواست‌ها)
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from urllib.parse import urlparse, urljoin

import httpx

DEFAULT_USER_AGENT = (
    "ShekarDiscountBot/0.1 (+https://github.com/Esmail0karimi/shekar-discount; "
    "public-discount-collection)"
)


class CollectorFetchError(Exception):
    """خطای دریافت منبع (شبکه، وضعیت نامعتبر، robots و...)."""


@dataclass
class FetchResult:
    url: str
    status_code: int
    text: str


class RobotsPolicy:
    """بررسی ساده و صریح robots.txt برای یک دامنه."""

    def __init__(self, fetcher: "HttpFetcher"):
        self._fetcher = fetcher
        # origin -> (allowed_groups: dict[str, list[tuple[str,str]]], fetched_ok: bool)
        self._cache: dict[str, tuple[dict[str, list[tuple[str, str]]], bool]] = {}

    @staticmethod
    def _parse(text: str) -> dict[str, list[tuple[str, str]]]:
        groups: dict[str, list[tuple[str, str]]] = {}
        agents: list[str] = []
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.strip().lower()
            value = value.strip()
            if key == "user-agent":
                agents = [value.lower()]
                groups.setdefault(value.lower(), [])
            elif key in ("allow", "disallow"):
                for agent in agents or ["*"]:
                    groups.setdefault(agent, []).append((key, value))
        return groups

    @staticmethod
    def _rule_matches(rule: str, path: str) -> bool:
        """تطابق پیشوندی طبق استاندارد robots.txt (با پشتیبانی از * و $)."""
        if not rule:
            return False
        anchored = rule.endswith("$")
        core = rule[:-1] if anchored else rule
        pattern = "^" + re.escape(core).replace(r"\*", ".*") + ("$" if anchored else "")
        return re.match(pattern, path) is not None

    def allowed(self, url: str, user_agent: str = DEFAULT_USER_AGENT) -> bool:
        """True یعنی خزیدن مجاز است. در صورت عدم دسترسی به robots.txt → False (محافظه‌کارانه)."""
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._cache:
            robots_url = urljoin(origin + "/", "robots.txt")
            try:
                res = self._fetcher.get(robots_url, check_robots=False, tolerate_4xx=True)
                if res.status_code in (404, 410):
                    self._cache[origin] = ({}, True)  # نبود robots = همه چیز مجاز
                elif res.status_code == 200:
                    self._cache[origin] = (self._parse(res.text), True)
                else:
                    self._cache[origin] = ({}, False)
            except CollectorFetchError:
                self._cache[origin] = ({}, False)

        groups, fetched_ok = self._cache[origin]
        if not fetched_ok:
            return False

        ua_token = user_agent.split("/", 1)[0].lower()
        rules = groups.get(ua_token) or groups.get("*") or []
        path = parsed.path or "/"
        best_allow: bool | None = None
        best_len = -1
        for action, rule in rules:
            if self._rule_matches(rule, path):
                length = len(rule)
                if length > best_len or (length == best_len and action == "allow"):
                    best_len = length
                    best_allow = action == "allow"
        if best_allow is None:
            return True
        return best_allow

class HttpFetcher:
    def __init__(
        self,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = 12.0,
        max_bytes: int = 2_000_000,
        min_interval_per_host: float = 1.0,
    ):
        self.user_agent = user_agent
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.min_interval_per_host = min_interval_per_host
        self._last_hit: dict[str, float] = {}
        self.robots = RobotsPolicy(self)

    def _throttle(self, host: str) -> None:
        last = self._last_hit.get(host)
        if last is not None:
            wait = self.min_interval_per_host - (time.monotonic() - last)
            if wait > 0:
                time.sleep(wait)
        self._last_hit[host] = time.monotonic()

    def get(self, url: str, check_robots: bool = True, tolerate_4xx: bool = False) -> FetchResult:
        if check_robots and not self.robots.allowed(url):
            raise CollectorFetchError(f"خزیدن مجاز نیست یا robots.txt در دسترس نیست: {url}")

        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            raise CollectorFetchError(f"طرح نامعتبر: {url}")

        self._throttle(parsed.netloc)
        try:
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=True,
                headers={"User-Agent": self.user_agent, "Accept-Language": "fa,en;q=0.8"},
            ) as client:
                resp = client.get(url)
        except httpx.HTTPError as exc:
            raise CollectorFetchError(f"خطای شبکه: {exc}") from exc

        if resp.status_code >= 400 and not tolerate_4xx:
            raise CollectorFetchError(f"وضعیت HTTP {resp.status_code} برای {url}")

        content = resp.content[: self.max_bytes]
        try:
            text = content.decode(resp.encoding or "utf-8", errors="replace")
        except (LookupError, TypeError):
            text = content.decode("utf-8", errors="replace")

        return FetchResult(url=str(resp.url), status_code=resp.status_code, text=text)


# نمونه واحد مشترک برای همه Connectorها (محدودیت نرخ سراسری)
shared_fetcher = HttpFetcher()
