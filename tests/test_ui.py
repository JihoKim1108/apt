"""Browser tests for the apartment page (Playwright): python -m pytest tests/test_ui.py"""
import functools
import http.server
import json
import os
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(Path.home() / "프로젝트/us-market-council/.venv/ms-playwright"))
from playwright.sync_api import sync_playwright  # noqa: E402


@pytest.fixture(scope="module")
def server():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def test_published_pages_have_no_internal_text():
    for page in ("apt/index.html",):
        html = (ROOT / page).read_text(encoding="utf-8")
        for bad in ("계산 필요", "ConnectionResetError", "Traceback", "E Fact", "{{", "개편안대로면", "재지정 결과에 따라"):
            assert bad not in html, (page, bad)


def _market(stale):
    m = json.loads((ROOT / "apt/data/market.json").read_text(encoding="utf-8"))
    m["meta"]["stale_regions"] = stale
    m["meta"]["warnings"] = [f"{c} 수집 실패, 지난 데이터 유지: ConnectionResetError(104, 'x')" for c in stale]
    return json.dumps(m, ensure_ascii=False)


@pytest.mark.parametrize("stale,loud,text", [("41430", False, "의왕시는"), ("11440", True, "마포구는")])
def test_apt_failed_region_is_named_and_raw_error_hidden(server, browser, stale, loud, text):
    pg = browser.new_page()
    body = _market([stale])
    pg.route("**/market.json", lambda r: r.fulfill(status=200, content_type="application/json", body=body))
    pg.goto(server + "/apt/index.html")
    pg.wait_for_function("document.getElementById('apt-data-when').textContent.includes('갱신')")
    assert pg.is_visible("#apt-warn") is loud
    where = "#apt-warn-text" if loud else "#apt-data-note"
    assert text in pg.text_content(where) and "이전 값을 표시합니다" in pg.text_content(where)
    assert "ConnectionResetError" not in pg.inner_text("body")
    pg.close()


@pytest.mark.parametrize("today,title", [("2027-05-01", None), ("2027-06-10", "곧 만료, 정책 확인 필요"), ("2027-07-02", "정책 정보가 오래됨")])
def test_apt_policy_expiry_notice(server, browser, today, title):
    ctx = browser.new_context()
    pg = ctx.new_page()
    pg.clock.set_fixed_time(today + "T03:00:00Z")
    pg.goto(server + "/apt/index.html")
    pg.wait_for_function("document.getElementById('apt-data-when').textContent.includes('갱신')")
    assert pg.is_visible("#apt-policy-warn") is bool(title)
    if title:
        assert title in pg.text_content("#apt-policy-warn")
    ctx.close()


# ── 3단계: 입력 → 결과 흐름, 홈 카드, 휴대폰 길이 ─────────────
def _apt(browser, server, **kw):
    ctx = browser.new_context(**kw)
    pg = ctx.new_page()
    pg.goto(server + "/apt/index.html")
    pg.wait_for_function("window.AptData && document.getElementById('apt-data-when').textContent.includes('갱신')")
    return ctx, pg


PHONE = {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True}


def test_apt_empty_inputs_never_show_a_shortfall(server, browser):
    ctx, pg = _apt(browser, server)
    assert "부족" not in pg.inner_text("#apt-bench-out")
    assert "내 조건 입력 후 계산" in pg.inner_text("#apt-bench-out")
    pg.fill("[name=cash]", "0")
    pg.wait_for_function("document.getElementById('apt-bench-out').innerText.includes('부족')")
    ctx.close()


def test_apt_keyboard_flow_restore_and_reset(server, browser):
    ctx, pg = _apt(browser, server, **PHONE)
    pg.focus("[name=myComplex]")
    pg.keyboard.type("골드타운")
    assert pg.get_attribute("[name=myComplex]", "aria-expanded") == "true"
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    assert pg.input_value("[name=myComplex]").startswith("성복역롯데캐슬골드타운")
    pg.fill("[name=cash]", "20000")
    pg.wait_for_function("document.querySelector('#apt-limit-out .ru-answer')")
    assert "이 집을 살 현금이면" in pg.inner_text(".ru-answer")
    pg.wait_for_function("document.getElementById('apt-form').innerText.includes('2억원')")
    assert pg.locator("#apt-reach-out tbody tr:visible").count() == 5
    assert pg.locator("#apt-sc-cmp tbody tr").count() == 3
    assert pg.evaluate("document.documentElement.scrollHeight / innerHeight") <= 12
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
    pg.reload()
    pg.wait_for_selector("#apt-restored:not([hidden])")
    assert pg.input_value("[name=cash]") == "20000"
    pg.click("#apt-reset")
    assert pg.input_value("[name=myComplex]") == "" and pg.input_value("[name=cash]") == ""
    pg.reload()
    pg.wait_for_function("window.AptData")
    pg.wait_for_timeout(300)
    assert not pg.is_visible("#apt-restored")
    ctx.close()


def test_apt_unknown_complex_says_why(server, browser):
    ctx, pg = _apt(browser, server)
    pg.fill("[name=myComplex]", "세상에없는단지")
    assert "분석 지역" in pg.inner_text(".apt-cb-msg >> nth=0")
    ctx.close()


def test_apt_home_without_recent_deal_asks_for_a_price(server, browser):
    ctx, pg = _apt(browser, server)
    label = pg.evaluate("AptData.market.complexes.find(c => c.sizes.every(z => !z.med)).label")
    pg.fill("[name=myComplex]", label)
    pg.keyboard.press("Enter")
    pg.fill("[name=cash]", "10000")
    pg.wait_for_function("document.getElementById('apt-limit-out').innerText.includes('매도 예상가를 넣으면')")
    assert "부족" not in pg.inner_text("#apt-bench-out")
    ctx.close()


def test_apt_scenario_order_changes_and_is_remembered(server, browser):
    ctx, pg = _apt(browser, server)
    pg.fill("[name=myComplex]", "골드타운")
    pg.keyboard.press("Enter")
    pg.fill("[name=cash]", "20000")
    pg.wait_for_selector("#apt-order:not([hidden])")
    pg.click("#apt-order label:has(input[value=rent_out])")
    pg.wait_for_function("document.getElementById('apt-sc-out').innerText.includes('세 주고')")
    pg.reload()
    pg.wait_for_selector("#apt-order:not([hidden])")
    assert pg.is_checked("#apt-order input[value=rent_out]")
    ctx.close()


def test_apt_map_choice_becomes_home(server, browser):
    ctx, pg = _apt(browser, server, **PHONE)
    pg.wait_for_function("window.AptMap && document.querySelector('#apt-map .leaflet-pane')", timeout=15000)
    pg.evaluate("AptMap.showComplex(AptData.market.complexes.find(c => c.name.includes('고덕그라시움')).id)")
    pg.wait_for_selector(".apt-m-sheet >> text=지금 집으로")
    assert pg.evaluate("getComputedStyle(document.querySelector('.apt-m-sheet')).position") == "fixed"
    pg.click(".apt-m-sheet >> text=비교할 집으로")
    assert "고덕그라시움" in pg.input_value("[name=tComplex]")
    assert pg.locator(".apt-m-sheet").count() == 0
    ctx.close()


def test_apt_old_anchors_and_short_nav(server, browser):
    html = (ROOT / "apt/index.html").read_text(encoding="utf-8")
    for a in ("nation", "fav", "me", "limit", "bench", "scenario", "reach", "map", "volume", "policy"):
        assert f'id="{a}"' in html, a
    assert html.split('class="ru-subnav"')[1].split("</nav>")[0].count("<li>") <= 6


@pytest.mark.parametrize("page", ["/apt/index.html"])
def test_touch_targets_are_44px(server, browser, page):
    ctx = browser.new_context(**PHONE)
    pg = ctx.new_page()
    pg.goto(server + page)
    pg.wait_for_timeout(800)
    small = pg.evaluate("""() => [...document.querySelectorAll('button, .ru-btn, summary, select, input:not([type=radio]):not([type=checkbox]), nav a, .apt-tabs label')]
      .filter(e => e.offsetParent && !e.closest('.leaflet-container')).map(e => [e.textContent.trim().slice(0, 20) || e.name, e.getBoundingClientRect()])
      .filter(([t, r]) => r.height < 43.5 || r.width < 43.5).map(([t, r]) => t + ' ' + Math.round(r.width) + 'x' + Math.round(r.height))""")
    assert small == []
    ctx.close()


