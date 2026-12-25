"""Newspapers, contests, library feed, e-library and the member's own account."""
from datetime import datetime, timedelta

import pytest
from conftest import PASSWORD, dialog, flash, open_page, row, ui_login, uid
from playwright.sync_api import expect


def test_newspaper_add_edit_view_remove(login, seed, db, snap):
    """Librarian manages newspapers, student reads them"""
    name = uid("Sakal")
    desk = login("librarian")
    open_page(desk, "/librarian/newspapers")
    desk.get_by_role("button", name="+ Add Newspaper").click()
    form = dialog(desk, "Add Newspaper")
    form.get_by_label("Newspaper Name").fill(name)
    form.get_by_label("Language").fill("Marathi")
    form.get_by_label("Headlines / Summary").fill("Library week begins")
    form.get_by_label("E-paper Link").fill("https://example.com/paper")
    snap(desk, "filled")
    form.get_by_role("button", name="Save").click()
    flash(desk, "Newspaper added")
    assert db.one("SELECT language l FROM newspaper WHERE name=%s", name)["l"] == "Marathi"
    row(desk, name).get_by_role("button", name="Edit").click()
    dialog(desk, "Edit Newspaper").get_by_label("Language").fill("Hindi")
    dialog(desk, "Edit Newspaper").get_by_role("button", name="Save").click()
    expect(row(desk, name)).to_contain_text("Hindi")

    member = login("user", seed.user()["id"])
    open_page(member, "/user/newspapers")
    expect(row(member, name)).to_contain_text("Library week begins")
    expect(member.get_by_role("button", name="Remove")).to_have_count(0)
    snap(member, "student_view")

    row(desk, name).get_by_role("button", name="Remove").click()
    dialog(desk, "Remove Newspaper").get_by_role("button", name="Remove").click()
    expect(row(desk, name)).to_have_count(0)
    assert db.one("SELECT 1 FROM newspaper WHERE name=%s", name) is None


def test_newspaper_rejects_script_link(login, db, snap):
    """A javascript: link is refused"""
    name = uid("Bad")
    page = login("librarian")
    open_page(page, "/librarian/newspapers")
    page.get_by_role("button", name="+ Add Newspaper").click()
    form = dialog(page, "Add Newspaper")
    form.get_by_label("Newspaper Name").fill(name)
    form.get_by_label("E-paper Link").fill("javascript:alert(1)")
    form.get_by_role("button", name="Save").click()
    expect(form.locator(".modal-msg")).not_to_be_empty()
    snap(page, "refused")
    assert db.one("SELECT 1 FROM newspaper WHERE name=%s", name) is None


def test_contest_create_take_quiz_leaderboard_delete(login, seed, db, snap):
    """Create a 2-question contest, student takes it, score and leaderboard, delete"""
    title = uid("GK Quiz")
    desk = login("librarian")
    open_page(desk, "/librarian/contests")
    desk.get_by_role("button", name="+ New Contest").click()
    form = dialog(desk, "New Contest")
    form.get_by_label("Title", exact=True).fill(title)
    form.get_by_label("Description").fill("General knowledge")
    form.get_by_label("Prize for Winner").fill("Book voucher")
    now = datetime.now()
    form.get_by_label("Starts").fill((now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"))
    form.get_by_label("Ends").fill((now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
    form.get_by_role("button", name="+ Add question").click()
    for i in range(2):
        box = form.locator("fieldset").nth(i)
        box.get_by_label("Question", exact=True).fill(f"Question number {i + 1}?")
        for n in range(4):
            box.get_by_placeholder(f"Option {n + 1}").fill(f"Answer {n + 1}")
        box.get_by_label("Option 2 is correct").check()
    snap(desk, "contest_filled")
    form.get_by_role("button", name="Save").click()
    flash(desk, "Contest created")
    contest = db.one("SELECT * FROM contest WHERE title=%s", title)
    assert contest

    user = seed.user()
    member = login("user", user["id"])
    open_page(member, "/user/contests")
    tile = member.locator(".tile").filter(has_text=title)
    snap(member, "open_contest")
    tile.get_by_role("button", name="Take Quiz").click()
    quiz = dialog(member, title)
    quiz.locator("fieldset").nth(0).get_by_label("Answer 2").check()
    quiz.locator("fieldset").nth(1).get_by_label("Answer 3").check()
    snap(member, "quiz_answered")
    quiz.get_by_role("button", name="Submit Answers").click()
    flash(member, "You scored 1")
    expect(tile).to_contain_text("Your score: 1/2")
    expect(tile.get_by_role("button", name="Take Quiz")).to_have_count(0)
    tile.get_by_role("button", name="Leaderboard").click()
    expect(dialog(member, "Leaderboard")).to_contain_text(user["name"])
    snap(member, "leaderboard")
    assert db.one("SELECT score s FROM contest_entry WHERE contest_id=%s", contest["id"])["s"] == 1

    desk.locator(".tile").filter(has_text=title).get_by_role("button", name="Delete").click()
    dialog(desk, "Delete Contest").get_by_role("button", name="Remove").click()
    flash(desk, "Contest deleted")
    assert db.one("SELECT 1 FROM contest WHERE title=%s", title) is None


def share(page, title, pdf=None):
    page.get_by_role("button", name="+ Share").click()
    form = dialog(page, "Share with the Library")
    form.get_by_label("Type").select_option("Research Paper")
    form.get_by_label("Title").fill(title)
    form.get_by_label("Your text / abstract").fill("A short study on library automation.")
    if pdf:
        form.get_by_label("PDF").set_input_files({"name": "p.pdf", "mimeType": "application/pdf", "buffer": pdf})
    return form


def test_feed_post_approve_like_comment_delete(login, seed, db, snap):
    """Post with PDF, librarian approves, like and comment, delete"""
    title = uid("Paper")
    member = login("user", seed.user()["id"])
    open_page(member, "/user/feed")
    form = share(member, title, b"%PDF-1.4\n%%EOF")
    snap(member, "post_filled")
    form.get_by_role("button", name="Send for Approval").click()
    flash(member, "approval")
    post = member.locator("article").filter(has_text=title)
    expect(post).to_contain_text("Pending")
    assert db.one("SELECT status s FROM post WHERE title=%s", title)["s"] == "Pending"

    desk = login("librarian")
    open_page(desk, "/librarian/feed")
    desk.locator("article").filter(has_text=title).get_by_role("button", name="Review").click()
    review = dialog(desk, "Review Post")
    review.get_by_label("Decision").select_option("approve")
    review.get_by_label("Remark").fill("Good work")
    review.get_by_role("button", name="Save").click()
    flash(desk, "published")

    member.reload()
    post.get_by_role("button", name="♡ 0").click()
    expect(post.get_by_role("button", name="♥ 1")).to_be_visible()
    post.get_by_placeholder("Write a comment…").fill("Very useful")
    post.get_by_role("button", name="Post", exact=True).click()
    expect(post.locator(".comment")).to_contain_text("Very useful")
    snap(member, "liked_and_commented")
    with member.expect_download() as download:
        post.get_by_role("link", name="Download PDF").click()
    assert download.value.suggested_filename.endswith(".pdf")
    post_id = db.one("SELECT id FROM post WHERE title=%s", title)["id"]
    assert db.one("SELECT COUNT(*) c FROM post_comment WHERE post_id=%s", post_id)["c"] == 1
    post.get_by_role("button", name="delete", exact=True).click()
    expect(post.locator(".comment")).to_have_count(0)
    post.get_by_role("button", name="Delete", exact=True).click()
    expect(post).to_have_count(0)
    assert db.one("SELECT 1 FROM post WHERE id=%s", post_id) is None


def test_feed_rejects_fake_pdf(login, seed, db, snap):
    """A non-PDF file renamed to .pdf is refused"""
    title = uid("Fake")
    page = login("user", seed.user()["id"])
    open_page(page, "/user/feed")
    form = share(page, title, b"hello, not a pdf")
    form.get_by_role("button", name="Send for Approval").click()
    expect(form).to_contain_text("Only PDF")
    snap(page, "refused")
    assert db.one("SELECT 1 FROM post WHERE title=%s", title) is None


def test_member_changes_own_password(login, seed, new_page, snap):
    """Wrong current password refused; correct one changes it"""
    user = seed.user()
    page = login("user", user["id"])
    page.get_by_role("button", name="Change Password").click()
    form = dialog(page, "Change Password")
    form.get_by_label("Current Password").fill("wrong-one")
    form.get_by_label("New Password").fill("Fresh@123")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text("current password is wrong")
    snap(page, "wrong_current")
    form.get_by_label("Current Password").fill(PASSWORD)
    form.get_by_role("button", name="Save").click()
    flash(page, "Password changed")
    again = new_page()
    ui_login(again, "user", user["id"], "Fresh@123")
    again.wait_for_url("**/user/activity")


def test_elibrary_tabs(login, seed, snap):
    """E-Books, Research Papers, Knowledge (needs internet)"""
    page = login("user", seed.user()["id"])
    open_page(page, "/user/library")
    for tab in ("E-Books", "Research Papers", "Knowledge Books"):
        page.get_by_role("button", name=tab).click()
        expect(page.get_by_text("Searching…")).to_be_hidden(timeout=40_000)
        snap(page, tab)
        if page.get_by_text("not responding").is_visible():
            pytest.skip("External library service not reachable from this machine")
        expect(page.locator(".tile").first).to_be_visible()


# Values longer than the database columns: the app should show a clear message, not crash.
LONG = [("newspapers", "Language", "newspaper", {"name": "x", "language": "L" * 60, "published_on": "2026-01-01"}),
        ("users", "Full Name", "user", {"name": "N" * 200}),
        ("users", "PRN", "user", {"prn": "P" * 60}),
        ("librarians", "Full Name", "librarian", {"name": "N" * 200})]


@pytest.mark.parametrize("endpoint,field,kind,values", LONG, ids=[f"{x[0]}-{x[1]}" for x in LONG])
def test_too_long_text_gives_clear_error(endpoint, field, kind, values, seed):
    """Over-long input must be a validation error, not a database error"""
    from conftest import API
    session, body = seed.desk, dict(values)
    if kind == "user":
        body = {"id": uid("L"), "prn": "p", "name": "n", "user_type": "Student", "course": "c", "subcourse": "s",
                "email": f"{uid('long')}@example.com", "password": PASSWORD, **values}
    if kind == "librarian":
        session = seed.admin
        body = {"id": uid("L"), "email": "long@example.com", "password": PASSWORD, **values}
    response = session.post(f"{API}/api/{endpoint}", json=body)
    assert response.status_code in (400, 422), f"{field} too long -> HTTP {response.status_code}: {response.text}"
