"""Every screen at phone, tablet and desktop sizes. Runs after test_app.py."""

import pytest
from conftest import BASE, RESULTS
from playwright.sync_api import expect
from test_app import admin, desk, member

SIZES = {
    "iphone-se": (375, 667),
    "iphone-14": (390, 844),
    "android": (412, 915),
    "tablet": (768, 1024),
    "tablet-wide": (1024, 768),
    "laptop": (1366, 768),
    "desktop": (1920, 1080),
}
PAGES = {
    admin: ["admin/librarians", "admin/requests", "admin/activity", "admin/analytics"],
    desk: [f"librarian/{p}" for p in (
        "circulation", "books", "users", "issued", "requests", "payments",
        "newspapers", "contests", "feed", "analytics")],
    member: [f"user/{p}" for p in ("activity", "library", "newspapers", "contests", "feed")],
}
OVERFLOW = "document.documentElement.scrollWidth - document.documentElement.clientWidth"


def shot(page, size, name):
    page.screenshot(path=str(RESULTS / "screens" / size / f"{name}.png"), full_page=True)


@pytest.mark.parametrize("size", SIZES)
def test_login_fits(browser, size):
    width, height = SIZES[size]
    context = browser.new_context(viewport={"width": width, "height": height})
    page = context.new_page()
    page.goto(BASE)
    page.get_by_role("button", name="Open the login book").click()
    submit = page.get_by_role("button", name="Authenticate & Open")
    page.wait_for_timeout(2800)  # page-turn animation
    expect(submit).to_be_in_viewport()
    shot(page, size, "login")
    assert page.evaluate(OVERFLOW) <= 1, f"login scrolls sideways on {size}"
    context.close()


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("who", PAGES, ids=["admin", "librarian", "user"])
def test_pages_fit(open_as, who, size):
    page = who(open_as)
    page.set_viewport_size(dict(zip(("width", "height"), SIZES[size])))
    broken = []
    for path in PAGES[who]:
        page.goto(f"{BASE}/{path}")
        expect(page.locator(".topbar")).to_be_visible()
        page.wait_for_load_state("networkidle")
        shot(page, size, path.replace("/", "-"))
        if page.evaluate(OVERFLOW) > 1:
            broken.append(path)
        expect(page.get_by_role("button", name="Logout")).to_be_visible()
    assert not broken, f"Scroll sideways on {size}: {broken}"
