"""The interface opens in English, and Arabic stays one click away.

The owner's rule: every app opens in the language a client judges it in, the switch lives inside
the app, and Arabic mode comes back whole, with its own digits. The pair of checks is the evidence:
no Arabic left in English mode, no Western digits left in Arabic mode.
"""
import os
import re

import pytest

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
ARABIC = re.compile(r"[\u0600-\u06FF]")
ARABIC_DIGITS = re.compile(r"[\u0660-\u0669]")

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


def test_the_page_opens_in_english_left_to_right(page):
    page.goto("/?lang=en", wait_until="domcontentloaded")
    page.wait_for_selector("h1", state="visible", timeout=20000)
    page.wait_for_timeout(1200)
    assert page.evaluate("() => document.documentElement.lang") == "en"
    assert page.evaluate("() => document.documentElement.dir") == "ltr"
    assert "Product pricing" in page.locator("h1").first.inner_text()


def test_the_english_screen_carries_no_arabic_but_the_switch(page):
    page.goto("/?lang=en", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    body = page.locator("body").inner_text()
    switch = page.locator("#btn-lang").inner_text().strip()
    leftover = ARABIC.findall(body.replace(switch, ""))
    assert not leftover, f"Arabic left on the English screen: {''.join(leftover)[:60]}"


def test_the_arabic_screen_is_whole_and_right_to_left(page):
    page.goto("/?lang=ar", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    assert page.evaluate("() => document.documentElement.dir") == "rtl"
    assert page.evaluate("() => document.documentElement.lang") == "ar"
    assert "تسعير" in page.locator("h1").first.inner_text()
    assert ARABIC.search(page.locator("body").inner_text())


def test_the_english_screen_counts_in_western_digits(page):
    page.goto("/?lang=en", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    assert not ARABIC_DIGITS.search(page.locator("body").inner_text())


def test_the_arabic_screen_counts_in_arabic_digits(page):
    page.goto("/?lang=ar", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    body = page.locator("body").inner_text()
    assert ARABIC_DIGITS.search(body), "Arabic mode is still counting in Western digits"


def test_the_switch_moves_between_the_two_languages(page):
    page.goto("/?lang=en", wait_until="domcontentloaded")
    page.wait_for_selector("#btn-lang", state="visible", timeout=20000)
    assert page.locator("#btn-lang").inner_text().strip() == "العربية"
    page.click("#btn-lang")
    page.wait_for_timeout(1500)
    assert page.evaluate("() => document.documentElement.dir") == "rtl"
    assert page.locator("#btn-lang").inner_text().strip() == "English"
