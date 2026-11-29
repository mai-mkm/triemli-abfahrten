"""Diagnostic browser probe: capture rendered SBB page and candidate badges, not validated colors."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

out=Path("sbb-evidence")
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page(locale="de-CH",viewport={"width":1440,"height":1000})
    page.goto("https://www.sbb.ch/de/planen/reise",wait_until="domcontentloaded",timeout=90000)
    page.wait_for_timeout(5000)
    page.screenshot(path=str(out/"page.png"),full_page=True)
    candidates=page.evaluate("""() => [...document.querySelectorAll('svg,img,[aria-label]')].slice(0,1000).map(e=>({tag:e.tagName, label:e.getAttribute('aria-label'), alt:e.getAttribute('alt'), src:e.getAttribute('src'), text:(e.textContent||'').trim().slice(0,120), background:getComputedStyle(e).backgroundColor,color:getComputedStyle(e).color})).filter(e=>e.label||e.alt||e.text||e.src)""")
    (out/"diagnostic.json").write_text(json.dumps({"url":page.url,"title":page.title(),"status":"page_diagnostic_only","candidates":candidates},ensure_ascii=False,indent=2))
    browser.close()
