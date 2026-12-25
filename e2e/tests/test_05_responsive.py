"""Every screen on phone, tablet, laptop and desktop: screenshot plus layout checks."""
import pytest
from conftest import ADMIN_PASSWORD, API, HOME, PASSWORD, WEB, dialog, ui_login, uid
from playwright.sync_api import expect

SIZES = {"phone-small_360": (360, 740), "phone_390": (390, 844), "phone-landscape_844": (844, 390),
         "tablet_768": (768, 1024), "tablet-landscape_1024": (1024, 768), "laptop_1366": (1366, 768),
         "desktop_1920": (1920, 1080)}
PAGES = {
    "admin": ["librarians", "requests", "activity", "analytics"],
    "librarian": ["circulation", "books", "users", "issued", "requests", "payments", "newspapers",
                  "contests", "feed", "analytics"],
    "user": ["activity", "library", "newspapers", "contests", "feed"],
}

LAYOUT_JS = """() => {
  const w = document.documentElement.clientWidth, problems = [];
  const extra = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - w;
  if (extra > 1) problems.push(`page scrolls sideways by ${extra}px`);
  const out = document.querySelector('.logout-link');
  if (out) { const r = out.getBoundingClientRect();
    if (r.right > w + 1) problems.push(`Logout button is off screen (x=${Math.round(r.left)}, screen=${w})`); }
  const crushed = [...document.querySelectorAll('table.txn-table th')].filter(th => th.scrollWidth > th.clientWidth + 1);
  if (crushed.length) problems.push(`table headings overflow their columns: ${crushed.map(t => t.textContent).join(', ')}`);
  const broken = [...document.querySelectorAll('table.data-table th')].filter(th => th.getBoundingClientRect().height > 60);
  if (broken.length) problems.push(`table is unreadable: ${broken.length} headings wrap letter by letter (${broken.slice(0, 4).map(t => t.textContent).join(', ')})`);
  return problems;
}"""


@pytest.fixture(scope="module")
def demo(seed):
    """A little realistic data so tables are not empty."""
    user = seed.user(name="Priyanka Deshmukh-Kulkarni")
    seed.issue(user, seed.book(title="Fundamentals of Database Management Systems and Applications"))
    seed.desk.post(f"{API}/api/book-requests", json={"title": "Computer Networks", "author": "Tanenbaum",
                   "branch_code": "CO", "copies": 5})
    seed.desk.post(f"{API}/api/newspapers", json={"name": "The Times of India", "language": "English",
                   "published_on": "2026-01-01", "headline": "Annual library week starts on Monday"})
    return user


@pytest.mark.parametrize("size", SIZES)
def test_responsive_login(size, new_page, snap):
    """Login book fits the screen"""
    w, h = SIZES[size]
    page = new_page(w, h, has_touch=w < 1024)
    page.goto(WEB + "/")
    snap(page, "closed")
    page.get_by_role("button", name="Open the login book").click()
    expect(page.locator(".form-container")).to_have_css("opacity", "1")
    snap(page, "open")
    box = page.get_by_role("button", name="Authenticate & Open").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= w, f"login button is cut off: {box} on {w}px"


@pytest.mark.parametrize("role", PAGES)
@pytest.mark.parametrize("size", SIZES)
def test_responsive_portal(size, role, new_page, seed, demo, snap):
    """Every page of the portal fits the screen"""
    w, h = SIZES[size]
    page = new_page(w, h, has_touch=w < 1024)
    name = {"admin": "admin", "librarian": "lib-seed", "user": demo["id"]}[role]
    ui_login(page, role, name, ADMIN_PASSWORD if role == "admin" else PASSWORD)
    page.wait_for_url(f"**{HOME[role]}")
    failures = []
    for slug in PAGES[role]:
        page.goto(f"{WEB}/{role}/{slug}")
        expect(page.locator(".sidebar")).to_be_visible()
        page.wait_for_timeout(900)
        snap(page, slug)
        failures += [f"/{role}/{slug}: {p}" for p in page.evaluate(LAYOUT_JS)]
    assert not failures, "\n".join(failures)


@pytest.mark.parametrize("size", ["phone-small_360", "phone-landscape_844", "tablet_768"])
def test_responsive_forms(size, new_page, snap):
    """Add-user form is usable on small screens"""
    w, h = SIZES[size]
    page = new_page(w, h, has_touch=True)
    ui_login(page, "librarian", "lib-seed", PASSWORD)
    page.wait_for_url("**/librarian/circulation")
    page.goto(f"{WEB}/librarian/users")
    page.get_by_role("button", name="+ Add User").click()
    form = dialog(page, "User Registration")
    snap(page, "form_top")
    submit = form.get_by_role("button", name="+ Register User")
    submit.scroll_into_view_if_needed()
    expect(submit).to_be_in_viewport()
    snap(page, "form_bottom")
