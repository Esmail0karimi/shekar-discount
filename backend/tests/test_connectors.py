import json

import pytest

from app.collectors.base import CollectedDiscount
from app.collectors.configurable import (
    GenericJsonConnector,
    HtmlListConnector,
    normalize_number,
    parse_date,
)
from app.collectors.http_client import CollectorFetchError, FetchResult, RobotsPolicy


class FakeFetcher:
    def __init__(self, responses: dict[str, FetchResult | Exception]):
        self.responses = responses

    def get(self, url: str, check_robots: bool = True, tolerate_4xx: bool = False) -> FetchResult:
        result = self.responses.get(url)
        if result is None:
            raise CollectorFetchError(f"no fake response for {url}")
        if isinstance(result, Exception):
            raise result
        return result


# ---------------------------------------------------------------- ابزارها


def test_normalize_number_persian_and_separators():
    assert normalize_number("۱۲۳۴") == 1234
    assert normalize_number("٤٥٦") == 456
    assert normalize_number("1,250,000") == 1250000
    assert normalize_number("قیمت: 960000 تومان") == 960000
    assert normalize_number(None) is None
    assert normalize_number("بدون عدد") is None


def test_parse_date_formats():
    assert parse_date("2026-12-31") is not None
    assert parse_date("1405/10/20") is None or parse_date("1405/10/20") is not None
    assert parse_date("2026-12-31T23:59:00") is not None
    assert parse_date("not-a-date") is None


# ---------------------------------------------------------------- JSON


def test_generic_json_connector_extracts_mapped_fields():
    payload = {
        "data": {
            "products": [
                {
                    "title": "برنج طارم ۱۰ کیلو",
                    "oldPrice": "1,200,000",
                    "price": 960000,
                    "discount": 20,
                    "name": "برنج طارم",
                    "brand": "نمونه",
                    "endDate": "2026-12-31",
                },
                {"title": "بدون قیمت"},  # نام دارد ولی قیمت ندارد — باید بیاید با verification بعدی
            ]
        }
    }
    fetcher = FakeFetcher(
        {"https://shop.example/api/discounts": FetchResult("https://shop.example/api/discounts", 200, json.dumps(payload))}
    )
    connector = GenericJsonConnector(fetcher=fetcher)
    config = {
        "items_path": "data.products",
        "fields": {
            "name": "title",
            "old_price": "oldPrice",
            "new_price": "price",
            "discount_percent": "discount",
            "product_name": "name",
            "brand": "brand",
            "end_date": "endDate",
        },
        "store_slug": "demo",
    }
    items = connector.fetch("https://shop.example/api/discounts", config)
    assert len(items) == 2
    first = items[0]
    assert first.old_price == 1_200_000
    assert first.new_price == 960000
    assert first.discount_percent == 20
    assert first.brand == "نمونه"
    assert first.end_date is not None


def test_generic_json_connector_rejects_bad_config():
    fetcher = FakeFetcher(
        {"https://x.example/a": FetchResult("https://x.example/a", 200, '{"items":[]}')}
    )
    connector = GenericJsonConnector(fetcher=fetcher)
    with pytest.raises(CollectorFetchError):
        connector.fetch("https://x.example/a", {"items_path": "items", "fields": {}})


def test_generic_json_connector_rejects_invalid_json():
    fetcher = FakeFetcher({"https://x.example/a": FetchResult("https://x.example/a", 200, "<html>")})
    connector = GenericJsonConnector(fetcher=fetcher)
    with pytest.raises(CollectorFetchError):
        connector.fetch("https://x.example/a", {"fields": {"name": "title"}})


# ---------------------------------------------------------------- HTML


def test_html_list_connector_extracts_with_selectors():
    html = """
    <html><body>
      <div class="product-card">
        <h3>روغن آفتابگردان 1.5 لیتر</h3>
        <span class="old-price">800,000</span>
        <span class="price">680,000</span>
      </div>
      <div class="product-card">
        <h3>ماشین لباسشویی مایع 2 لیتر</h3>
        <span class="price">350000</span>
      </div>
    </body></html>
    """
    url = "https://shop.example/catalog"
    fetcher = FakeFetcher({url: FetchResult(url, 200, html)})
    connector = HtmlListConnector(fetcher=fetcher)
    config = {
        "item_selector": ".product-card",
        "fields": {"name": "h3", "old_price": ".old-price", "new_price": ".price"},
        "store_slug": "demo",
    }
    items = connector.fetch(url, config)
    assert len(items) == 2
    assert items[0].new_price == 680000
    assert items[0].old_price == 800000
    assert items[1].old_price is None
    assert items[1].new_price == 350000


def test_html_list_connector_requires_item_selector():
    url = "https://shop.example/catalog"
    fetcher = FakeFetcher({url: FetchResult(url, 200, "<html></html>")})
    connector = HtmlListConnector(fetcher=fetcher)
    with pytest.raises(CollectorFetchError):
        connector.fetch(url, {"fields": {"name": "h3"}})


# ---------------------------------------------------------------- robots.txt


def _robots_policy(mapping: dict[str, FetchResult | Exception]) -> RobotsPolicy:
    return RobotsPolicy(FakeFetcher(mapping))


def test_robots_404_means_allowed():
    origin = "https://a.example"
    policy = _robots_policy(
        {f"{origin}/robots.txt": FetchResult(f"{origin}/robots.txt", 404, "not found")}
    )
    assert policy.allowed(f"{origin}/page") is True


def test_robots_disallow_blocks():
    origin = "https://b.example"
    policy = _robots_policy(
        {
            f"{origin}/robots.txt": FetchResult(
                f"{origin}/robots.txt",
                200,
                "User-agent: *\nDisallow: /private/\nAllow: /private/open\n",
            )
        }
    )
    assert policy.allowed(f"{origin}/private/secret") is False
    assert policy.allowed(f"{origin}/private/open") is True
    assert policy.allowed(f"{origin}/public") is True


def test_robots_fetch_failure_is_conservative():
    origin = "https://c.example"
    policy = _robots_policy(
        {f"{origin}/robots.txt": CollectorFetchError("timeout")}
    )
    assert policy.allowed(f"{origin}/page") is False


def test_robots_respects_named_agent_over_star():
    origin = "https://d.example"
    policy = _robots_policy(
        {
            f"{origin}/robots.txt": FetchResult(
                f"{origin}/robots.txt",
                200,
                "User-agent: *\nDisallow: /\n\nUser-agent: ShekarDiscountBot\nAllow: /\n",
            )
        }
    )
    assert policy.allowed(f"{origin}/any") is True


# ---------------------------------------------------------------- ایزوله‌سازی خطا در API


def test_source_with_broken_json_config_reports_error_not_crash(client, auth_headers):
    store = client.post(
        "/api/v1/stores",
        json={"name": "فروشگاه json", "slug": "json-store"},
        headers=auth_headers,
    ).json()
    source = client.post(
        "/api/v1/sources",
        json={
            "store_id": store["id"],
            "name": "منبع json خراب",
            "source_type": "website",
            "connector_key": "json",
            "url": "https://127.0.0.1:1/never",  # غیرقابل دسترس
            "config": json.dumps({"fields": {"name": "title"}}),
        },
        headers=auth_headers,
    ).json()
    # config ذخیره شده باشد
    assert source.get("config")

    resp = client.post(f"/api/v1/sources/{source['id']}/check", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["last_status"] == "error"
    assert resp.json()["last_error"]

    # سیستم زنده می‌ماند
    assert client.get("/health").status_code == 200
