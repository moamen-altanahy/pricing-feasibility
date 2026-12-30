"""The browser suite: the pricing sheet a reader opens, driven in a real Chromium.

The other suites talk HTTP. This one loads the served page, reads the product and month the form
offers, fills the margin and asks for the CSV the page offers, and checks the record it publishes.
It needs a running server (BASE_URL, default http://127.0.0.1:8000) and is marked `browser` so the
plain coverage run does not try to start one.
"""
import json
import os

import pytest

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")

pytestmark = pytest.mark.browser

sync_api = pytest.importorskip(
    "playwright.sync_api", reason="the browser suite needs the playwright package"
)


@pytest.fixture(scope="module")
def page():
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(base_url=BASE)
        pg = context.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        pg.failures = errors
        yield pg
        browser.close()


def test_the_sheet_renders_with_its_form(page):
    response = page.goto("/", wait_until="domcontentloaded")
    assert response is not None and response.status == 200
    page.wait_for_selector("h1", state="visible", timeout=20000)
    # The page opens in English; the Arabic heading is asserted in the Arabic mode test.
    assert "Product pricing" in page.locator("h1").first.inner_text()
    page.wait_for_function("document.querySelectorAll('#recipe option').length > 0", timeout=20000)
    page.wait_for_function("document.querySelectorAll('#month option').length > 0", timeout=20000)


def test_the_margin_rule_is_enforced_in_the_page(page):
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_selector("#margin", state="visible", timeout=20000)
    page.fill("#margin", "140")
    page.locator("#margin").blur()
    page.wait_for_selector('#margin[aria-invalid="true"]', state="attached", timeout=10000)


def test_the_report_downloads(page):
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_selector("#dl", state="visible", timeout=20000)
    with page.expect_download(timeout=30000) as caught:
        page.click("#dl")
    download = caught.value
    assert download.suggested_filename


def test_health_and_the_status_record_answer(page):
    assert page.request.get("/health").status == 200
    response = page.request.get("/status.json")
    assert response.status == 200
    record = json.loads(response.body())
    assert record.get("tests"), "the status record carries no test numbers"


def test_the_page_leaves_no_script_errors(page):
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_selector("h1", state="visible", timeout=20000)
    assert page.failures == [], "\n".join(page.failures)
