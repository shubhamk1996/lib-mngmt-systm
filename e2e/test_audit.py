"""Deep audit: every screen and form, negative cases, pagination, scrolling, errors.

Runs after test_app.py and reuses its data. Gallery: results/audit/index.html
"""

import re
from itertools import count

import pytest
from conftest import BASE, RESULTS
from playwright.sync_api import expect
from test_app import admin, choose, desk, dialog, fill, go, member, press, row
from test_responsive import PAGES

OUT = RESULTS / "audit"
NUMBER = count(1)
ROLE = {"admin": admin, "desk": desk, "member": member}
LONG = "x" * 300


def shot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    file = f"{next(NUMBER):03d}-{re.sub(r'[^a-z0-9]+', '-', name.lower())}.png"
    page.screenshot(path=str(OUT / file), full_page=True)
    images = sorted(p.name for p in OUT.glob("*.png"))
    (OUT / "index.html").write_text(
        "".join(f'<h3>{i}</h3><img src="{i}" style="max-width:100%">' for i in images))


# Text cut off by its own box, or buttons too small to press.
DEFECTS = """() => [...document.querySelectorAll('h1,h2,h3,h4,p,span,button,label,th,td,a')]
  .filter(e => e.offsetParent && e.textContent.trim()).flatMap(e => {
    const s = getComputedStyle(e), r = e.getBoundingClientRect(), out = [];
    if (s.overflow === 'hidden' && e.scrollWidth > e.clientWidth + 2) out.push('clipped');
    if (e.tagName === 'BUTTON' && r.height < 24 && !e.className.includes('link')) out.push('tiny button');
    return out.map(x => x + ': ' + e.textContent.trim().slice(0, 40));
  })"""

SCREENS = [(who, path) for who, paths in zip(ROLE, PAGES.values()) for path in paths]


@pytest.mark.parametrize("who,path", SCREENS, ids=[p for _, p in SCREENS])
def test_screen_loads_cleanly(open_as, who, path):
    page = ROLE[who](open_as)
    page.set_viewport_size({"width": 1366, "height": 768})
    problems = []

    def console(message):
        if message.type == "error":
            problems.append(f"console: {message.text[:200]}")

    def response(reply):
        if "/api/" in reply.url and reply.status >= 400 and "/resources" not in reply.url:
            problems.append(f"HTTP {reply.status}: {reply.url}")

    page.on("console", console)
    page.on("response", response)
    try:
        go(page, f"/{path}")
        expect(page.locator(".topbar")).to_be_visible()
        page.wait_for_load_state("networkidle")
        page.mouse.wheel(0, 20000)
        page.wait_for_timeout(1500)  # let chart animations finish
        shot(page, path)
        problems += page.evaluate(DEFECTS)
    finally:
        page.remove_listener("console", console)
        page.remove_listener("response", response)
    assert not problems, "\n".join(problems)


def user_form(**changes):
    values = {"User ID": "NEW-1", "PRN / Employee ID": "P-NEW", "Full Name": "New Person",
              "Email": "new@example.com", "Course": "Diploma", "Sub-course / Branch": "Civil",
              "Password (min 6 characters)": "Stud@123"}
    return {**values, **changes}


def book_form(**changes):
    return {"Book ID / ISBN": "BK-9", "Book Title": "Title", "Author": "A",
            "Total Copies": "1", **changes}


BOOK = ("desk", "librarian/books", "+ Add Book", "Add New Book", "+ Add to Catalog", "book")
USER = ("desk", "librarian/users", "+ Add User", "User Registration", "+ Register User", "student")
NEWS = ("desk", "librarian/newspapers", "+ Add Newspaper", "Add Newspaper", "Save", "newspaper")
ASK = ("desk", "librarian/requests", "+ Request Books", "Request New Books", "Send to Admin",
       "book_request")
STAFF = ("admin", "admin/librarians", "+ Add Librarian", "Add New Librarian",
         "+ Register Librarian", "librarian")

NEGATIVE = {
    "book empty": (BOOK, {}),
    "book duplicate id": (BOOK, book_form(**{"Book ID / ISBN": "BK-1"})),
    "book zero copies": (BOOK, book_form(**{"Total Copies": "0"})),
    "user empty": (USER, {}),
    "user bad email": (USER, user_form(Email="wrong")),
    "user short password": (USER, user_form(**{"Password (min 6 characters)": "123"})),
    "user duplicate id": (USER, user_form(**{"User ID": "STU-1"})),
    "user duplicate email": (USER, user_form(Email="stu-1@example.com")),
    "user letters in contact": (USER, user_form(**{"Contact No.": "abcdefghij"})),
    "librarian duplicate id": (STAFF, {"Librarian ID": "lib-01", "Full Name": "B",
                                       "Email Address": "b@example.com",
                                       "Password (min 6 characters)": "Libr@123"}),
    "newspaper script link": (NEWS, {"Newspaper Name": "N",
                                     "E-paper Link (https://…)": "javascript:alert(1)"}),
    "newspaper blank name": (NEWS, {"Newspaper Name": "   "}),
    "request zero copies": (ASK, {"Book Title": "T", "No. of Copies": "0"}),
    "request empty": (ASK, {}),
}


@pytest.mark.parametrize("case", NEGATIVE)
def test_bad_input_is_refused(open_as, query, case):
    (who, path, opener, title, submit, table), values = NEGATIVE[case]
    page = ROLE[who](open_as)
    go(page, f"/{path}")
    total = f"SELECT COUNT(*) n FROM {table}"
    before = query(total)[0]["n"]
    press(page, opener)
    box = dialog(page, title)
    shot(page, f"form {title} blank")
    fill(box, values)
    press(box, submit)
    page.wait_for_timeout(1500)
    shot(page, f"refused {case}")
    expect(box).to_be_visible()
    assert query(total)[0]["n"] == before, f"'{case}' was saved"


def test_one_book_per_user(open_as, query):
    page = desk(open_as)
    go(page, "/librarian/circulation")
    expect(page.get_by_role("button", name="Issue Book")).to_be_disabled()
    page.get_by_label("Student / Staff Name").fill("Ravi")
    page.locator(".combobox-list button").filter(has_text="Ravi").click()
    page.get_by_label("Book ID / ISBN").fill("BK-1")
    page.locator(".combobox-list button").filter(has_text="BK-1").click()
    press(page, "Issue Book")
    expect(page.locator(".flash-banner")).to_contain_text("already has")
    shot(page, "second book refused")
    assert query("SELECT COUNT(*) n FROM `transaction` WHERE Student_ID='STF-1'")[0]["n"] == 1


def test_user_with_issued_book_cannot_be_removed(open_as, query):
    page = desk(open_as)
    go(page, "/librarian/users")
    press(row(page, "STF-1"), "Remove")
    press(dialog(page, "Remove User"), "Remove")
    expect(page.get_by_text("still issued").first).to_be_visible()
    shot(page, "remove user refused")
    assert query("SELECT COUNT(*) n FROM student WHERE Student_ID='STF-1'")[0]["n"] == 1


def test_member_cannot_open_librarian_screens(open_as):
    page = member(open_as)
    for api in ("/api/users", "/api/loans", "/api/librarians", "/api/fines/payments"):
        assert page.request.get(BASE + api).status in (401, 403), api
    go(page, "/librarian/books")
    page.wait_for_timeout(3000)
    shot(page, "member blocked")
    expect(page.get_by_role("button", name="+ Add Book")).to_have_count(0)


def test_password_set_and_change(open_as, browser, query):
    page = member(open_as)
    go(page, "/user/activity")
    press(page, "Change Password")
    box = dialog(page, "Change Password")
    fill(box, {"Current Password": "wrong-one", "New Password": "Next@123"})
    press(box, "Save")
    expect(box).to_contain_text("wrong")
    shot(page, "wrong current password")
    old = query("SELECT Password p FROM student WHERE Student_ID='STU-1'")[0]["p"]
    fill(box, {"Current Password": "Stud@123"})
    press(box, "Save")
    expect(box).to_be_hidden()
    assert query("SELECT Password p FROM student WHERE Student_ID='STU-1'")[0]["p"] != old


def test_delete_newspaper(open_as, query):
    page = desk(open_as)
    go(page, "/librarian/newspapers")
    press(row(page, "Daily Test"), "Remove")
    shot(page, "confirm delete")
    press(dialog(page, "Remove Newspaper"), "Remove")
    expect(page.get_by_text("No newspapers added yet.")).to_be_visible()
    assert query("SELECT COUNT(*) n FROM newspaper")[0]["n"] == 0


def test_reject_request_with_remark(open_as, query):
    staff = desk(open_as)
    go(staff, "/librarian/requests")
    press(staff, "+ Request Books")
    box = dialog(staff, "Request New Books")
    fill(box, {"Book Title": "Reject Me"})
    press(box, "Send to Admin")
    expect(box).to_be_hidden()
    boss = admin(open_as)
    go(boss, "/admin/requests")
    press(row(boss, "Reject Me"), "Update")
    box = dialog(boss, "Update Request")
    choose(box, "Status", "Rejected")
    fill(box, {"Remark": "No budget"})
    press(box, "Save")
    expect(row(boss, "Reject Me")).to_contain_text("Rejected")
    shot(boss, "request rejected")
    saved = query("SELECT * FROM book_request WHERE title='Reject Me'")[0]
    assert (saved["status"], saved["admin_remark"]) == ("Rejected", "No budget")


def test_pagination_search_and_scroll(open_as, query):
    for number in range(25):
        query("INSERT INTO book (Book_ID, Book_Title, Author, Branch_Code, Branch_Name, Available_Copies, Total_Copies) VALUES (:i, :t, 'A', 'CO', 'Computer Engineering', 1, 1)",
              i=f"PG-{number:02d}", t=f"Paged {number:02d}")
    page = desk(open_as)
    go(page, "/librarian/books")
    pager = page.locator(".pager")
    expect(pager).to_contain_text("Page 1 of 3")
    assert page.locator(".data-table tbody tr").count() == 10
    pager.scroll_into_view_if_needed()
    expect(pager).to_be_in_viewport()
    shot(page, "page 1")
    expect(pager.get_by_role("button", name="Previous")).to_be_disabled()
    press(pager, "Next")
    press(pager, "Next")
    expect(pager).to_contain_text("Page 3 of 3")
    expect(pager.get_by_role("button", name="Next")).to_be_disabled()
    shot(page, "last page")
    page.get_by_placeholder(re.compile("Search")).first.fill("Paged 07")
    expect(page.locator(".data-table tbody tr")).to_have_count(1)
    shot(page, "search result")


TOO_LONG = {
    "book title": ("/api/books", "book", {"id": "BK-LONG", "title": LONG, "author": "A",
                                          "branch_code": "CO", "copies": 1}),
    "user name": ("/api/users", "student", {
        "id": "LONG-1", "prn": "P", "name": LONG, "course": "C", "subcourse": "S",
        "email": "long@example.com", "password": "Stud@123"}),
}


@pytest.mark.parametrize("case", TOO_LONG)
def test_server_refuses_over_long_text(open_as, query, case):
    path, table, body = TOO_LONG[case]
    page = desk(open_as)
    total = f"SELECT COUNT(*) n FROM {table}"
    before = query(total)[0]["n"]
    reply = page.request.post(BASE + path, data=body)
    assert reply.status in (400, 422), f"{reply.status}: {reply.text()[:200]}"
    assert query(total)[0]["n"] == before


def test_typing_stops_at_the_column_size(open_as):
    page = desk(open_as)
    go(page, "/librarian/books")
    press(page, "+ Add Book")
    field = dialog(page, "Add New Book").get_by_label("Book Title", exact=True)
    field.fill(LONG)
    assert len(field.input_value()) == 255
