"""Optional integration test for the real, rendered gene list.

Install Python Playwright and its Chromium browser (python -m playwright install chromium).
Then run: python tests/featured-results.py path/to/Gene-Atlas-GAD1.html
CHROMIUM_EXECUTABLE_PATH may point to an existing compatible Chromium installation.
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


INSULIN = "?species=protein-coding&group=blood-sugar&topic=insulin-release"
MEAL = "?species=protein-coding&group=energy&topic=digest-food"


def check_navigation(page, base):
    rows = page.locator("#gb-results .gb-gene-symbol")
    current = page.locator("#gb-results [aria-current=true] .gb-gene-symbol")
    records = page.locator("#gb-card")
    insulin = ["ABCC8", "GCK", "KCNJ11"]
    query = page.locator("#gb-query")

    def check_rows(symbols):
        expect(rows).to_have_count(len(symbols))
        assert sorted(rows.all_text_contents()) == sorted(symbols)

    def open_row(symbol):
        row = page.locator("#gb-results a").filter(has=page.get_by_text(symbol, exact=True))
        row.press("Enter")
        expect(row).to_be_focused()
        expect(row).to_be_in_viewport()

    def check_selection(symbol, chr_id, symbols):
        check_rows(symbols)
        expect(current).to_have_text(symbol)
        expect(records).to_be_visible()
        expect(page.locator("#gb-symbol")).to_have_text(symbol)
        expect(page.locator("#g7-body-title")).to_contain_text(symbol)
        expect(page.locator("#g7-chroms [aria-current=true] .g7-chrid")).to_have_text(chr_id)

    page.goto(base + "#genome" + INSULIN)
    check_rows(insulin)
    for symbol, chr_id in [("GCK", "7"), ("ABCC8", "11"), ("KCNJ11", "11")]:
        open_row(symbol)
        check_selection(symbol, chr_id, insulin)
    page.go_back()
    check_selection("ABCC8", "11", insulin)
    page.go_forward()
    check_selection("KCNJ11", "11", insulin)
    page.reload()
    check_selection("KCNJ11", "11", insulin)

    page.goto(base + "#chromosome/11" + INSULIN)
    check_rows(["ABCC8", "KCNJ11"])
    open_row("ABCC8")
    check_selection("ABCC8", "11", ["ABCC8", "KCNJ11"])
    page.reload()
    check_selection("ABCC8", "11", ["ABCC8", "KCNJ11"])

    page.goto(base + "#genome" + INSULIN)
    query.fill("glucokinase")
    check_rows(["GCK"])
    open_row("GCK")
    expect(query).to_have_value("glucokinase")
    check_selection("GCK", "7", ["GCK"])
    query.fill("")
    check_rows(insulin)

    page.goto(base + "#genome" + MEAL)
    meal = ["AMY2A", "LCT", "PNLIP", "SI"]
    open_row("LCT")
    check_selection("LCT", "2", meal)
    open_row("PNLIP")
    check_selection("PNLIP", "10", meal)
    page.goto(base + "#gene/ENSG00000175535/pancreas" + MEAL + "&protein=ENSG00000175535")
    check_selection("PNLIP", "10", ["AMY2A", "PNLIP"])
    query.fill("amylase")
    expect(query).to_be_visible()
    expect(query).to_have_value("amylase")
    check_rows(["AMY2A"])
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


if __name__ == "__main__":
    page_path = Path(sys.argv[1]).resolve()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE_PATH"))
        for width in (1280, 390):
            page = browser.new_page(viewport={"width": width, "height": 850})
            check_navigation(page, page_path.as_uri())
            page.close()
            print(f"Featured gene results passed at {width}px")
        browser.close()
