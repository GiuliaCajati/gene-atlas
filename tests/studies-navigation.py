"""Optional browser test for Studies navigation. Uses the same Python Playwright
and Chromium setup as featured-results.py. Run against a built offline atlas:

python tests/studies-navigation.py path/to/Gene-Atlas-GAD1.html
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check_navigation(page, base):
    nav = page.get_by_role("navigation", name="Atlas sections")
    studies_tab = nav.get_by_role("link", name="Studies", exact=True)
    genome_tab = nav.get_by_role("link", name="Genome explorer")
    studies = page.locator("#atlas-studies")
    heading = studies.get_by_role("heading", level=1)
    explore = "#chromosome/7?species=protein-coding&group=all-coding"

    page.goto(base + explore)
    expect(studies_tab).to_be_visible()
    studies_tab.press("Enter")
    expect(heading).to_be_focused()
    expect(studies_tab).to_have_attribute("aria-current", "page")
    expect(genome_tab).to_have_attribute("href", explore)
    for panel in ("#species-tools", "#atlas-page", "#curated-gene", "#atlas-sources"):
        expect(page.locator(panel)).to_be_hidden()

    featured = studies.locator('a[href^="#studies/"]').first
    article_hash = featured.get_attribute("href")
    featured.press("Enter")
    expect(heading).to_be_focused()
    article_title = heading.inner_text()
    nav.get_by_role("link", name="Sources", exact=True).click()
    expect(studies).to_be_hidden()
    page.go_back()
    expect(heading).to_have_text(article_title)
    expect(genome_tab).to_have_attribute("href", explore)

    gene_link = studies.locator('a[href^="#gene/"]').first
    symbol = gene_link.inner_text()
    gene_link.click()
    expect(page.locator("#gb-symbol")).to_have_text(symbol)
    expect(page.locator("#gb-card")).to_be_visible()
    page.go_back()
    expect(heading).to_have_text(article_title)
    page.reload()
    expect(heading).to_have_text(article_title)
    expect(page).to_have_url(base + article_hash)
    studies.get_by_role("link", name="All studies", exact=True).click()
    expect(heading).to_be_focused()
    expect(featured).to_be_visible()

    page.goto(base + "#overview")
    expect(page.locator("#curated-gene")).to_be_visible()
    expect(page.locator("#overview")).to_be_visible()
    expect(studies).to_be_hidden()
    studies_tab.click()
    expect(studies).to_be_visible()
    page.goto(base + "#studies/unknown-study-id")
    expect(featured).to_be_visible()


def check_filters_and_evidence(page, base):
    page.goto(base + "#studies")
    studies = page.locator("#atlas-studies")
    cards = studies.locator('a[href^="#studies/"]')
    count = studies.get_by_role("status")
    query = studies.get_by_role("searchbox", name="Find a study")
    topic = studies.get_by_role("combobox", name="Topic", exact=True)
    organism = studies.get_by_role("combobox", name="Organism", exact=True)
    clear = studies.get_by_role("button", name="Clear filters")
    expect(count).to_have_text("26 stories")
    expect(cards).to_have_count(26)
    for term, slug in [("vitamin C", "collagen-context"), ("vitamin A", "retinoic-acid"),
                       ("GAD1", "smoke-airways"), ("GAD67", "smoke-airways")]:
        query.fill(term)
        expect(count).to_have_text("1 story")
        expect(cards).to_have_count(1)
        expect(cards).to_have_attribute("href", "#studies/" + slug)

    for term, slug in [("sunlight", "sunlight-skin-dna"), ("sauna", "sauna-heat-response")]:
        query.fill(term)
        card = studies.locator(f'a[href="#studies/{slug}"]')
        expect(card).to_have_count(1)
        card.click()
        expect(page).to_have_url(base + "#studies/" + slug)
        studies.get_by_role("link", name="All studies", exact=True).click()
        expect(query).to_have_value(term)

    # A mixed-species story belongs to both the human and the mouse selection.
    query.fill("kynurenine")
    topic.select_option(label="Brain & behavior")
    for label in ("Human", "Mouse"):
        organism.select_option(label=label)
        expect(cards).to_have_count(1)
        expect(cards).to_have_attribute("href", "#studies/muscle-brain-stress")
    organism.select_option(label="C. elegans")
    expect(cards).to_have_count(0)
    expect(count).to_have_text("0 stories")
    organism.select_option(label="Mouse")
    cards.click()
    evidence = studies.locator(".study-evidence")
    expect(evidence).to_be_hidden()
    studies.get_by_text("Measurements and methods", exact=True).click()
    expect(evidence).to_be_visible()
    studies.get_by_text("Read the 2 papers", exact=True).click()
    paper_links = studies.locator(".study-paper-list a")
    expect(paper_links).to_have_count(2)
    assert len(set(paper_links.evaluate_all("links => links.map(a => a.href)"))) == 2

    gene = studies.get_by_role("link", name="KYAT1", exact=True)
    expect(gene).to_have_attribute("href", "#gene/ENSG00000171097?species=all")
    gene.click()
    expect(page.locator("#gb-symbol")).to_have_text("KYAT1")
    page.go_back()
    studies.get_by_role("link", name="All studies", exact=True).click()
    expect(query).to_have_value("kynurenine")
    expect(topic).to_have_value("Brain & behavior")
    expect(organism).to_have_value("Mouse")
    expect(count).to_have_text("1 story")
    clear.click()
    expect(query).to_have_value("")
    expect(topic).to_have_value("")
    expect(organism).to_have_value("")
    expect(cards).to_have_count(26)
    expect(count).to_have_text("26 stories")
    expect(clear).to_be_hidden()


def check_carousel(page, base):
    page.goto(base + "#studies")
    studies = page.locator("#atlas-studies")
    gallery = studies.get_by_role("region", name="Study stories")
    track = gallery.locator(".study-carousel-track")
    slides = track.locator(".study-slide")
    position = gallery.locator(".study-position")
    previous = gallery.get_by_role("button", name="Previous story", exact=True)
    next_story = gallery.get_by_role("button", name="Next story", exact=True)
    expect(slides).to_have_count(26)
    links = slides.locator('a[href^="#studies/"]')
    hrefs = links.evaluate_all("links => links.map(link => link.getAttribute('href'))")
    assert len(set(hrefs)) == 26
    assert set(hrefs[:2]) == {"#studies/sunlight-skin-dna", "#studies/sauna-heat-response"}

    def expect_slide(index):
        expect(slides.nth(index)).to_have_attribute("data-current", "true")
        expect(position).to_have_text(f"{index + 1} of 26")

    expect_slide(0)
    next_story.click()
    expect_slide(1)
    previous.click()
    expect_slide(0)
    track.press("End")
    expect_slide(25)
    track.press("ArrowLeft")
    expect_slide(24)
    track.press("Home")
    expect_slide(0)
    track.press("ArrowRight")
    expect_slide(1)

    # Use the browser's scrolling surface directly, as a touch swipe would.
    track.evaluate("""track => {
        const slides = track.querySelectorAll('.study-slide');
        const left = slides[3].getBoundingClientRect().left - slides[0].getBoundingClientRect().left;
        track.scrollTo({left, behavior: 'instant'});
    }""")
    expect_slide(3)
    links.nth(3).click()
    expect(page).to_have_url(base + hrefs[3])
    page.go_back()
    expect_slide(3)
    links.nth(3).click()
    studies.get_by_role("link", name="Next story", exact=True).click()
    expect(page).to_have_url(base + hrefs[4])
    studies.get_by_role("link", name="Previous story", exact=True).click()
    expect(page).to_have_url(base + hrefs[3])
    studies.get_by_role("link", name="All studies", exact=True).click()
    expect_slide(3)


def check_implications(page, base):
    studies = page.locator("#atlas-studies")
    cases = page.locator("#study-records").evaluate("""element =>
        JSON.parse(element.textContent).studies.map(study => [study.id, study.implication])""")
    for slug, line in cases:
        assert line and line.strip(), f"Missing implication for {slug}"
        page.goto(base + "#studies/" + slug)
        expect(studies.get_by_role("heading", name="Why it might matter", exact=True)).to_be_visible()
        expect(studies.get_by_text(line, exact=True)).to_be_visible()


if __name__ == "__main__":
    url = Path(sys.argv[1]).resolve().as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE_PATH"))
        for width in (1280, 390):
            page = browser.new_page(viewport={"width": width, "height": 850})
            check_navigation(page, url)
            check_carousel(page, url)
            check_filters_and_evidence(page, url)
            check_implications(page, url)
            page.close()
            print(f"Studies navigation passed at {width}px")
        browser.close()
