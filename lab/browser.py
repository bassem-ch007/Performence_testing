"""Read-only Chromium check against the running Compose services."""
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as driver:
    browser = driver.chromium.launch(args=["--no-sandbox"])
    for width in (1280, 375):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.set_default_timeout(12000)
        page.goto("http://storefront/", wait_until="networkidle")
        expect(page.locator("#notice")).to_be_empty()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.fill("input", "Halo")
        with page.expect_response("**/products/search?keyword=Halo") as search:
            page.click("form button")
        assert search.value.ok
        page.get_by_role("button", name="Halo 01").first.click()
        expect(page.locator("dialog h2")).to_have_text("Halo 01")
        page.click("#close")
        page.click("#cart")
        expect(page.locator("dialog h2")).to_have_text("Mon panier")
        expect(page.locator("#error")).to_be_empty()
        print("Browser check passed at", width, "px")
        page.close()
    browser.close()
