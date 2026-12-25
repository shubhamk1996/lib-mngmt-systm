"""Books, users, circulation, fines and payments."""
import re
from datetime import date, timedelta

import pytest
from conftest import PASSWORD, dialog, flash, open_page, row, ui_login, uid
from playwright.sync_api import expect


def fill_book(form, book_id, title, copies):
    form.get_by_label("Book ID / ISBN").fill(book_id)
    form.get_by_label("Book Title").fill(title)
    form.get_by_label("Author").fill("Dr. A. P. Godse")
    form.get_by_label("Branch").select_option("ME")
    form.get_by_label("Total Copies").fill(str(copies))


def test_book_add_search_edit_remove(login, db, snap):
    """Add, search, edit, remove copies; checked in the book table"""
    book_id, title = uid("BK"), uid("Applied Mathematics")
    page = login("librarian")
    open_page(page, "/librarian/books")
    page.get_by_role("button", name="+ Add Book").click()
    form = dialog(page, "Add New Book")
    fill_book(form, book_id, title, 5)
    snap(page, "add_filled")
    form.get_by_role("button", name="+ Add to Catalog").click()
    flash(page, "Book added")
    page.get_by_role("searchbox").fill(title)
    expect(page.locator("tbody tr")).to_have_count(1)
    snap(page, "added_and_searched")
    saved = db.one("SELECT * FROM book WHERE Book_ID=%s", book_id)
    assert (saved["Total_Copies"], saved["Available_Copies"], saved["Branch_Code"]) == (5, 5, "ME")

    page.get_by_role("button", name="+ Add Book").click()
    form = dialog(page, "Add New Book")
    fill_book(form, book_id, "Duplicate", 1)
    form.get_by_role("button", name="+ Add to Catalog").click()
    expect(form).to_contain_text("already exists")
    snap(page, "duplicate_error")
    form.get_by_role("button", name="Cancel").click()

    row(page, book_id).get_by_role("button", name="Edit").click()
    dialog(page, "Edit Book").get_by_label("Total Copies").fill("8")
    dialog(page, "Edit Book").get_by_role("button", name="Save").click()
    flash(page, "Book updated")
    assert db.one("SELECT Total_Copies t FROM book WHERE Book_ID=%s", book_id)["t"] == 8

    for copies, left in ((3, 5), (5, 0)):
        row(page, book_id).get_by_role("button", name="Remove").click()
        form = dialog(page, "Remove Book Copies")
        form.get_by_label("Copies to Remove").fill(str(copies))
        snap(page, f"remove_{copies}")
        form.get_by_role("button", name="Remove").click()
        expect(form).to_be_hidden()
        saved = db.one("SELECT Total_Copies t FROM book WHERE Book_ID=%s", book_id)
        assert (saved["t"] if saved else 0) == left
    expect(page.locator("tbody")).to_contain_text("No books found")


@pytest.mark.parametrize("copies", ["0", "-2", ""])
def test_book_invalid_copies_not_saved(copies, login, db, snap):
    """Zero, negative or empty copies are not saved"""
    book_id = uid("BK")
    page = login("librarian")
    open_page(page, "/librarian/books")
    page.get_by_role("button", name="+ Add Book").click()
    form = dialog(page, "Add New Book")
    fill_book(form, book_id, "Bad copies", copies)
    form.get_by_role("button", name="+ Add to Catalog").click()
    expect(form).to_be_visible()
    snap(page, "blocked")
    assert db.one("SELECT 1 FROM book WHERE Book_ID=%s", book_id) is None


def test_user_register_profile_edit_password_remove(login, new_page, db, snap):
    """Register a student, view profile, edit, set password, sign in as them, remove"""
    user_id = uid("STU")
    page = login("librarian")
    open_page(page, "/librarian/users")
    page.get_by_role("button", name="+ Add User").click()
    form = dialog(page, "User Registration")
    form.get_by_label("User ID").fill(user_id)
    form.get_by_label("User Type").select_option("Student")
    for label, value in (("PRN / Employee ID", uid("PRN")), ("Full Name", f"Sneha More {user_id}"),
                         ("Email", f"{user_id}@example.com"), ("Course", "Diploma"),
                         ("Sub-course / Branch", "Computer Engineering"), ("Contact No.", "9876543210"),
                         ("Password (min 6 characters)", PASSWORD)):
        form.get_by_label(label, exact=True).fill(value)
    form.get_by_label("Year").select_option("TY")
    snap(page, "register_filled")
    form.get_by_role("button", name="+ Register User").click()
    flash(page, "User registered")
    saved = db.one("SELECT * FROM student WHERE Student_ID=%s", user_id)
    assert saved["Year"] == "TY" and saved["Password"].startswith("scrypt$")
    page.get_by_role("searchbox").fill(user_id)
    row(page, user_id).get_by_role("button", name=f"Sneha More {user_id}").click()
    expect(dialog(page, f"Sneha More {user_id}")).to_contain_text("Total Transactions")
    snap(page, "profile")
    page.keyboard.press("Escape")

    row(page, user_id).get_by_role("button", name="Edit").click()
    form = dialog(page, "Edit User")
    form.get_by_label("Course", exact=True).fill("B.Tech")
    form.get_by_role("button", name="Save").click()
    flash(page, "User updated")
    assert db.one("SELECT Course c FROM student WHERE Student_ID=%s", user_id)["c"] == "B.Tech"

    row(page, user_id).get_by_role("button", name="Set Password").click()
    form = dialog(page, "Set Password")
    form.get_by_label("Password (min 6 characters)").fill("Changed@789")
    form.get_by_role("button", name="Save").click()
    flash(page, "Password updated")
    member = new_page()
    ui_login(member, "user", user_id, "Changed@789")
    member.wait_for_url("**/user/activity")
    snap(member, "new_user_signed_in")

    row(page, user_id).get_by_role("button", name="Remove").click()
    dialog(page, "Remove User").get_by_role("button", name="Remove").click()
    flash(page, "Removed user")
    assert db.one("SELECT 1 FROM student WHERE Student_ID=%s", user_id) is None


def pick(page, label, text, option):
    page.get_by_role("combobox", name=label).press_sequentially(text, delay=20)
    page.get_by_role("option").get_by_role("button").filter(has_text=option).click()


def test_issue_search_and_return(login, seed, db, snap):
    """Issue from Quick Book Issue, see it in tables, return it; checked in transaction and book"""
    user, book = seed.user(), seed.book(copies=2)
    page = login("librarian")
    button = page.get_by_role("button", name="Issue Book")
    expect(button).to_be_disabled()
    pick(page, "Student / Staff Name", user["name"], user["id"])
    pick(page, "Book ID / ISBN", book["id"], book["id"])
    snap(page, "issue_filled")
    button.click()
    flash(page, "Issued")
    expect(row(page, user["id"])).to_contain_text(book["title"])
    snap(page, "issued")
    loan = db.one("SELECT * FROM `transaction` WHERE Student_ID=%s", user["id"])
    assert loan["Status"] == "Issued"
    assert str(loan["Due_Date"]) == str(date.today() + timedelta(days=7))
    assert db.one("SELECT Available_Copies a FROM book WHERE Book_ID=%s", book["id"])["a"] == 1

    pick(page, "Student / Staff Name", user["name"], user["id"])
    pick(page, "Book ID / ISBN", book["id"], book["id"])
    button.click()
    flash(page, "Return it before")
    snap(page, "second_book_refused")

    open_page(page, "/librarian/issued")
    page.get_by_role("searchbox").fill(user["id"])
    expect(row(page, user["id"])).to_contain_text("Issued")
    snap(page, "active_issued")
    open_page(page, "/librarian/circulation")
    row(page, user["id"]).get_by_role("button", name="Return").click()
    dialog(page, "Return Book").get_by_role("button", name="Confirm Return").click()
    flash(page, "Returned")
    page.get_by_role("button", name="Recent Return").click()
    expect(row(page, user["id"])).to_be_visible()
    page.get_by_placeholder("Search ID, name, book…").fill(user["id"])
    expect(page.locator(".full-history-panel")).to_contain_text("1 record")
    snap(page, "returned_and_history")
    assert db.one("SELECT Status s FROM `transaction` WHERE Student_ID=%s", user["id"])["s"] == "Returned"
    assert db.one("SELECT Available_Copies a FROM book WHERE Book_ID=%s", book["id"])["a"] == 2


def test_unavailable_book_cannot_be_picked(login, seed, snap):
    """A book with no free copies is disabled in the drop-down"""
    user, book = seed.user(), seed.book(copies=1)
    seed.issue(user, book)
    page = login("librarian")
    page.get_by_role("combobox", name="Book ID / ISBN").fill(book["id"])
    expect(page.get_by_role("option").get_by_role("button").filter(has_text=book["id"])).to_be_disabled()
    snap(page, "disabled_option")


def make_overdue(db, user_id, days=5):
    db.all("UPDATE `transaction` SET Issue_Date=%s, Due_Date=%s WHERE Student_ID=%s",
           date.today() - timedelta(days=7 + days), date.today() - timedelta(days=days), user_id)


def return_overdue(page, user, choice):
    page.get_by_role("button", name="Due", exact=True).click()
    row(page, user["id"]).get_by_role("button", name="Return").click()
    form = dialog(page, "Return Book")
    form.get_by_label("Fine").select_option(choice)
    form.get_by_role("button", name="Confirm Return").click()
    flash(page, "Returned")


def test_overdue_fine_collected_in_cash(login, seed, db, snap):
    """5 days late = Rs 25, collected at return"""
    user, book = seed.user(), seed.book()
    seed.issue(user, book)
    make_overdue(db, user["id"])
    page = login("librarian")
    page.get_by_role("button", name="Due", exact=True).click()
    expect(row(page, user["id"])).to_contain_text("5 days")
    expect(row(page, user["id"])).to_contain_text("₹25")
    snap(page, "due_tab")
    return_overdue(page, user, "yes")
    saved = db.one("SELECT * FROM `transaction` WHERE Student_ID=%s", user["id"])
    assert float(saved["Fine_Amount_INR"]) == 25 and saved["Fine_Paid"] == 1
    assert db.one("SELECT method m, status s FROM fine_payment WHERE user_id=%s", user["id"]) == \
        {"m": "Cash", "s": "Verified"}


@pytest.mark.parametrize("method,decision", [("UPI", "Verify"), ("Bank", "Reject"), ("UPI", "Cash Received")])
def test_online_fine_payment(method, decision, login, seed, db, snap):
    """Unpaid fine: student pays online, librarian verifies/rejects or takes cash"""
    user, book = seed.user(), seed.book()
    seed.issue(user, book)
    make_overdue(db, user["id"])
    desk = login("librarian")
    return_overdue(desk, user, "no")
    member = login("user", user["id"])
    snap(member, "fine_shown")
    if decision != "Cash Received":
        member.get_by_role("button", name="Pay Fine").click()
        form = dialog(member, "Pay ₹25")
        expect(form.get_by_alt_text("UPI payment QR code")).to_be_visible()
        form.get_by_label("Paid using").select_option(method)
        form.get_by_label("UTR / Transaction Reference No.").fill(uid("UTR").replace("-", ""))
        snap(member, "payment_filled")
        form.get_by_role("button", name="I have paid").click()
        expect(member.locator("tbody")).to_contain_text("Awaiting verification")
        snap(member, "awaiting")
    open_page(desk, "/librarian/payments")
    snap(desk, "payments_page")
    table = desk.locator(".table-card").nth(1 if decision == "Cash Received" else 0)
    table.locator("tbody tr").filter(has_text=user["id"]).get_by_role("button", name=decision).click()
    flash(desk, re.compile("verified|rejected|recorded"))
    paid = db.one("SELECT Fine_Paid p FROM `transaction` WHERE Student_ID=%s", user["id"])["p"]
    assert paid == (0 if decision == "Reject" else 1)
    member.reload()
    expect(member.locator("tbody")).to_contain_text("Pay Fine" if decision == "Reject" else "Paid")
    snap(member, "final_state")


def test_user_with_issued_book_cannot_be_removed(login, seed, db, snap):
    """Removing a user who still holds a book is refused"""
    user = seed.user()
    seed.issue(user, seed.book())
    page = login("librarian")
    open_page(page, "/librarian/users")
    row(page, user["id"]).get_by_role("button", name="Remove").click()
    form = dialog(page, "Remove User")
    form.get_by_role("button", name="Remove").click()
    expect(form).to_contain_text("still issued")
    snap(page, "refused")
    assert db.one("SELECT 1 x FROM student WHERE Student_ID=%s", user["id"])
