"""Real work at every screen size, with a screenshot of every step.

Gallery: results/devices/index.html    Step-by-step replays: results/traces/
"""

import os
import re
from datetime import datetime, timedelta

import pytest
from conftest import BASE, RESULTS
from playwright.sync_api import expect
from test_app import choose, dialog, fill, flash, press, row
from test_responsive import OVERFLOW, SIZES

OUT = RESULTS / "devices"
# Space left unused beside the page, and tables wider than their box.
LAYOUT = """() => {
  const main = document.querySelector('.main');
  if (!main) return [];
  const out = [], gap = document.documentElement.clientWidth - main.getBoundingClientRect().right;
  if (gap > 2) out.push('empty space on the right: ' + Math.round(gap) + 'px');
  document.querySelectorAll('.table-scroll, .table-fit').forEach(box => {
    const table = box.querySelector('table');
    if (table && table.offsetWidth > box.clientWidth + 2) out.push('table cut off');
  });
  return out;
}"""


class User:
    """One person on one device. Every action is photographed."""

    def __init__(self, browser, size, role, username, password):
        width, height = SIZES[size]
        touch = width < 1100
        self.context = browser.new_context(
            viewport={"width": width, "height": height}, has_touch=touch,
            record_video_dir=str(RESULTS / "videos"))
        self.context.tracing.start(screenshots=True, snapshots=True)
        self.size, self.role, self.count, self.sideways = size, role, 0, []
        self.page = self.context.new_page()
        self.page.goto(BASE)
        self.shot("login closed")
        self.page.get_by_role("button", name="Open the login book").click()
        self.page.locator(".card-btn").filter(has_text=re.compile(f"^{role}$")).click()
        fill(self.page, {"User ID / Email": username, "Password": password})
        self.page.wait_for_timeout(2500)
        self.shot("login filled")
        press(self.page, "Authenticate & Open")
        self.page.wait_for_url(f"**/{role.lower()}/**")

    def shot(self, name):
        self.count += 1
        folder = OUT / self.size
        folder.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower())
        self.page.screenshot(path=str(folder / f"{self.role}-{self.count:02d}-{slug}.png"),
                             full_page=True)
        if self.page.evaluate(OVERFLOW) > 1:
            self.sideways.append(name)
        self.sideways += [f"{name}: {problem}" for problem in self.page.evaluate(LAYOUT)]
        files = sorted(OUT.glob("*/*.png"))
        (OUT / "index.html").write_text("".join(
            f'<h3>{f.parent.name} / {f.name}</h3>'
            f'<img src="{f.parent.name}/{f.name}" style="max-width:100%">' for f in files))

    def menu(self, label):
        self.page.get_by_role("link", name=re.compile(label)).click()
        expect(self.page.get_by_role("link", name=re.compile(label))).to_have_class(
            re.compile("active"))
        self.page.wait_for_load_state("networkidle")
        self.shot(label)

    def search(self, text):
        self.page.get_by_placeholder(re.compile("Search")).first.fill(text)

    def submit(self, title, button, values=None, selects=None):
        box = dialog(self.page, title)
        fill(box, values or {})
        for label, option in (selects or {}).items():
            choose(box, label, option)
        self.shot(f"{title} filled")
        press(box, button)
        expect(box).to_be_hidden()
        self.shot(f"{title} saved")

    def close(self):
        self.context.tracing.stop(
            path=str(RESULTS / "traces" / f"{self.size}-{self.role}.zip"))
        self.context.close()


@pytest.mark.parametrize("size", SIZES)
def test_full_journey(browser, query, size):
    n = list(SIZES).index(size) + 1
    lib, book, member_id = f"dev{n}-lib", f"DEV{n}-BK", f"DEV{n}-U"
    title, quiz, post = f"Device Request {n}", f"Device Quiz {n}", f"Device Post {n}"
    people = []

    def login(*args):
        people.append(User(browser, size, *args))
        return people[-1]

    try:
        admin = login("Admin", "admin", os.environ["ADMIN_PASSWORD"])
        press(admin.page, "+ Add Librarian")
        admin.submit("Add New Librarian", "+ Register Librarian", {
            "Librarian ID": lib, "Full Name": f"Librarian {n}",
            "Email Address": f"{lib}@example.com", "Password (min 6 characters)": "Libr@123"})

        desk = login("Librarian", lib, "Libr@123")
        page = desk.page
        desk.menu("Book Storage")
        press(page, "+ Add Book")
        desk.submit("Add New Book", "+ Add to Catalog", {
            "Book ID / ISBN": book, "Book Title": f"Device Book {n}", "Author": "A",
            "Total Copies": "2"})
        desk.search(book)
        press(row(page, book), "Edit")
        desk.submit("Edit Book", "Save", {"Author": "Edited Author"})
        expect(row(page, book)).to_contain_text("Edited Author")

        desk.menu("User Directory")
        press(page, "+ Add User")
        desk.submit("User Registration", "+ Register User", {
            "User ID": member_id, "PRN / Employee ID": f"P{n}", "Full Name": f"Member {n}",
            "Email": f"dev{n}@example.com", "Course": "Diploma", "Sub-course / Branch": "Civil",
            "Password (min 6 characters)": "Stud@123"})

        def issue():
            desk.menu("Circulation Desk")
            page.get_by_label("Student / Staff Name").fill(member_id)
            page.locator(".combobox-list button").filter(has_text=member_id).click()
            page.get_by_label("Book ID / ISBN").fill(book)
            desk.shot("book dropdown")
            page.locator(".combobox-list button").filter(has_text=book).click()
            press(page, "Issue Book")
            flash(page, "Issued")
            desk.shot("book issued")

        issue()
        press(row(page, member_id), "Return")
        desk.submit("Return Book", "Confirm Return")

        desk.menu("Book Requests")
        press(page, "+ Request Books")
        desk.submit("Request New Books", "Send to Admin",
                    {"Book Title": title, "No. of Copies": "3", "Remark": "For class"})

        desk.menu("Newspapers")
        press(page, "+ Add Newspaper")
        desk.submit("Add Newspaper", "Save", {"Newspaper Name": f"Device News {n}"})

        desk.menu("Contests")
        press(page, "+ New Contest")
        now = datetime.now()
        box = dialog(page, "New Contest")
        fill(box, {"Title": quiz, "Prize for Winner": "Pen",
                   "Starts": f"{now - timedelta(hours=1):%Y-%m-%dT%H:%M}",
                   "Ends": f"{now + timedelta(hours=1):%Y-%m-%dT%H:%M}", "Question": "1 + 1?"})
        for i, value in enumerate(["2", "3", "4", "5"], start=1):
            box.get_by_placeholder(f"Option {i}", exact=True).fill(value)
        desk.submit("New Contest", "Save")

        admin.menu("Book Requests")
        press(row(admin.page, title), "Update")
        admin.submit("Update Request", "Save", {"Remark": "OK"}, {"Status": "Approved"})
        expect(row(admin.page, title)).to_contain_text("Approved")
        for label in ("Login Activity", "Analytics", "Manage Librarians"):
            admin.menu(label)

        issue()  # so the member has a book to see
        member = login("User", member_id, "Stud@123")
        mine = member.page
        member.shot("my activity")
        expect(row(mine, f"Device Book {n}")).to_be_visible()
        member.menu("Newspapers")
        member.menu("Contests")
        press(mine.locator(".tile").filter(has_text=quiz), "Take Quiz")
        box = dialog(mine, quiz)
        box.get_by_role("radio", name="2", exact=True).check()
        member.shot("quiz answered")
        press(box, "Submit Answers")
        flash(mine, "You scored 1")
        member.shot("quiz result")
        member.menu("Library Feed")
        press(mine, "+ Share")
        member.submit("Share with the Library", "Send for Approval",
                      {"Title": post, "Your text / abstract": "Written on this device."})

        desk.menu("Library Feed")
        press(page.locator("article.post").filter(has_text=post), "Review")
        desk.submit("Review Post", "Save")
        for label in ("Active Issued Books", "Fine Payments", "Analytics"):
            desk.menu(label)

        mine.reload()
        card = mine.locator("article.post").filter(has_text=post)
        card.get_by_role("button", name="♡ 0").click()
        card.get_by_placeholder("Write a comment…").fill("Nice")
        press(card, "Post")
        expect(card.locator(".comment")).to_contain_text("Nice")
        member.shot("liked and commented")
        member.menu("E-Library")
        member.menu("My Activity")

        saved = query(
            "SELECT (SELECT Author FROM book WHERE Book_ID=:b) author,"
            " (SELECT COUNT(*) FROM `transaction` WHERE Student_ID=:u) loans,"
            " (SELECT status FROM book_request WHERE title=:r) request,"
            " (SELECT status FROM post WHERE title=:p) post", b=book, u=member_id, r=title, p=post
        )[0]
        assert saved == {"author": "Edited Author", "loans": 2, "request": "Approved",
                         "post": "Approved"}
        sideways = {p.role: p.sideways for p in people if p.sideways}
        assert not sideways, f"Layout problems on {size}: {sideways}"
    except Exception:
        for person in people:
            person.shot("FAILURE")
        raise
    finally:
        for person in people:
            person.close()
