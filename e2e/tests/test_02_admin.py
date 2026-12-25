"""Admin: librarians, login activity, book request decisions, analytics."""
import base64

from conftest import API, PASSWORD, dialog, flash, open_page, row, ui_login, uid
from playwright.sync_api import expect

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhWpkqwAAAABJRU5ErkJggg==")


def test_librarian_add_edit_password_remove(login, new_page, db, snap):
    """Add librarian with photo, edit, change password, remove; checked in the librarian table"""
    lib = uid("lib")
    page = login("admin")
    snap(page, "directory")
    page.get_by_role("button", name="+ Add Librarian").click()
    form = dialog(page, "Add New Librarian")
    form.get_by_label("Librarian ID").fill(lib)
    form.get_by_label("Full Name").fill("Rajesh Sharma")
    form.get_by_label("Email Address").fill(f"{lib}@example.com")
    form.get_by_label("Shift Timing").select_option("Evening")
    form.get_by_label("Password (min 6 characters)").fill(PASSWORD)
    form.get_by_label("Photo").set_input_files({"name": "me.png", "mimeType": "image/png", "buffer": PNG})
    snap(page, "add_filled")
    form.get_by_role("button", name="+ Register Librarian").click()
    expect(form).to_be_hidden()
    expect(row(page, lib)).to_contain_text("Rajesh Sharma")
    saved = db.one("SELECT * FROM librarian WHERE Librarian_ID=%s", lib)
    assert saved and saved["Shift"] == "Evening" and saved["Photo"], saved
    assert saved["Password"].startswith("scrypt$"), "password must be hashed"
    expect(row(page, lib).locator("img")).to_have_js_property("naturalWidth", 1)
    snap(page, "added")

    row(page, lib).get_by_role("button", name="Edit").click()
    form = dialog(page, "Edit Librarian")
    form.get_by_label("Full Name").fill("Rajesh K Sharma")
    form.get_by_label("Shift Timing").select_option("Full Day")
    snap(page, "edit_filled")
    form.get_by_role("button", name="Save").click()
    flash(page, "Librarian updated")
    expect(row(page, lib)).to_contain_text("Full Day")
    assert db.one("SELECT Librarian_Name n FROM librarian WHERE Librarian_ID=%s", lib)["n"] == "Rajesh K Sharma"

    row(page, lib).get_by_role("button", name="Change Password").click()
    form = dialog(page, "Change Password")
    form.get_by_label("Password (min 6 characters)").fill("NewPass@456")
    form.get_by_role("button", name="Save").click()
    flash(page, "Password updated")
    other = new_page()
    ui_login(other, "librarian", lib, "NewPass@456")
    other.wait_for_url("**/librarian/circulation")
    snap(other, "new_password_works")

    row(page, lib).get_by_role("button", name="Remove").click()
    snap(page, "remove_confirm")
    dialog(page, "Remove Librarian").get_by_role("button", name="Remove").click()
    expect(row(page, lib)).to_have_count(0)
    assert db.one("SELECT 1 FROM librarian WHERE Librarian_ID=%s", lib) is None
    other.reload()
    other.wait_for_url(lambda url: url.rstrip("/").count("/") == 2)  # removed librarian is signed out


def test_duplicate_librarian_and_bad_photo(login, db, snap):
    """Duplicate ID shows an error; a non-image photo is refused with a message"""
    page = login("admin")
    for librarian, photo in (("lib-seed", None), (uid("lib"), b"not an image")):
        page.get_by_role("button", name="+ Add Librarian").click()
        form = dialog(page, "Add New Librarian")
        form.get_by_label("Librarian ID").fill(librarian)
        form.get_by_label("Full Name").fill("Copy Cat")
        form.get_by_label("Email Address").fill(f"{librarian}@example.com")
        form.get_by_label("Password (min 6 characters)").fill(PASSWORD)
        if photo:
            form.get_by_label("Photo").set_input_files({"name": "x.png", "mimeType": "image/png", "buffer": photo})
        form.get_by_role("button", name="+ Register Librarian").click()
        if photo:
            flash(page, "photo failed")
        else:
            expect(form).to_contain_text("already exists")
            snap(page, "duplicate")
            form.get_by_role("button", name="Cancel").click()
    snap(page, "bad_photo")


def test_login_activity_records_login_and_logout(login, db, snap):
    """Librarian sign-in and sign-out appear in Login Activity and login_log"""
    desk = login("librarian")
    admin = login("admin")
    open_page(admin, "/admin/activity")
    admin.get_by_role("searchbox").fill("lib-seed")
    expect(row(admin, "lib-seed")).to_contain_text("Active")
    snap(admin, "active")
    desk.get_by_role("button", name="Logout").click()
    expect(row(admin, "lib-seed")).to_contain_text("Offline")
    snap(admin, "offline")
    assert db.one("SELECT * FROM login_log ORDER BY Log_ID DESC LIMIT 1")["Logout_Time"]


def test_book_request_full_cycle(login, db, snap):
    """Librarian requests books, edits, admin approves and fulfils; checked in book_request"""
    title = uid("Operating Systems")
    desk = login("librarian")
    open_page(desk, "/librarian/requests")
    desk.get_by_role("button", name="+ Request Books").click()
    form = dialog(desk, "Request New Books")
    form.get_by_label("Book Title").fill(title)
    form.get_by_label("Author").fill("Galvin")
    form.get_by_label("Branch").select_option("IT")
    form.get_by_label("No. of Copies").fill("4")
    form.get_by_label("Remark").fill("Needed for TY batch")
    snap(desk, "request_filled")
    form.get_by_role("button", name="Send to Admin").click()
    expect(row(desk, title)).to_contain_text("Pending")
    row(desk, title).get_by_role("button", name="Edit").click()
    dialog(desk, "Edit Request").get_by_label("No. of Copies").fill("6")
    dialog(desk, "Edit Request").get_by_role("button", name="Save").click()
    flash(desk, "Request updated")
    saved = db.one("SELECT * FROM book_request WHERE title=%s", title)
    assert (saved["copies"], saved["status"], saved["branch_code"]) == (6, "Pending", "IT")

    admin = login("admin")
    open_page(admin, "/admin/requests")
    for status in ("Approved", "Fulfilled"):
        row(admin, title).get_by_role("button", name="Update").click()
        form = dialog(admin, "Update Request")
        form.get_by_label("Status").select_option(status)
        form.get_by_label("Remark").fill(f"{status} by admin")
        form.get_by_role("button", name="Save").click()
        expect(row(admin, title)).to_contain_text(status)
        snap(admin, status)
    assert db.one("SELECT status s, admin_remark r FROM book_request WHERE title=%s", title) == \
        {"s": "Fulfilled", "r": "Fulfilled by admin"}


def test_analytics_charts_all_ranges(login, seed, snap):
    """Admin and librarian analytics render every chart for every duration"""
    seed.issue(seed.user(), seed.book())
    for role in ("admin", "librarian"):
        page = login(role)
        open_page(page, f"/{role}/analytics")
        for value in ("1d", "7d", "1m", "3m", "6m", "1y"):
            with page.expect_response(lambda r: f"range={value}" in r.url) if value != "6m" else _nothing() as _:
                page.get_by_label("Duration").select_option(value)
            expect(page.locator("canvas")).to_have_count(5)
            snap(page, f"{role}_{value}")


class _nothing:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False
