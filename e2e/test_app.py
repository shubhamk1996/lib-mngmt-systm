"""Real-user journeys. Tests run top to bottom and build on each other."""

import base64
import os
from datetime import date, datetime, timedelta

from conftest import BASE
from playwright.sync_api import expect

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def admin(open_as):
    return open_as("Admin", "admin", os.environ["ADMIN_PASSWORD"])


def desk(open_as):
    return open_as("Librarian", "lib-01", "Libr@123")


def member(open_as):
    return open_as("User", "STU-1", "Stud@123")


def go(page, path):
    page.goto(f"{BASE}{path}")


def press(scope, name):
    scope.get_by_role("button", name=name, exact=True).click()


def dialog(page, title):
    return page.get_by_role("dialog", name=title)


def fill(scope, values):
    for label, value in values.items():
        scope.get_by_label(label, exact=True).fill(value)


def choose(scope, label, option):
    scope.get_by_label(label, exact=True).select_option(label=option)


def row(page, text):
    return page.get_by_role("row").filter(has_text=text).first


def flash(page, text):
    expect(page.locator(".flash-banner")).to_contain_text(text)


def test_01_wrong_password_is_rejected(page):
    go(page, "/")
    page.get_by_role("button", name="Open the login book").click()
    page.locator(".card-btn").filter(has_text="Admin").click()
    fill(page, {"User ID / Email": "admin", "Password": "wrong-password"})
    press(page, "Authenticate & Open")
    expect(page.locator(".login-error")).to_contain_text("Invalid")


def test_02_admin_adds_librarian_with_photo(open_as, query):
    page = admin(open_as)
    expect(page.get_by_text("Manage Books")).to_have_count(0)
    expect(page.get_by_text("Student Records")).to_have_count(0)
    press(page, "+ Add Librarian")
    box = dialog(page, "Add New Librarian")
    fill(box, {"Librarian ID": "lib-01", "Full Name": "Test Librarian",
               "Email Address": "lib@example.com", "Password (min 6 characters)": "Libr@123"})
    box.get_by_label("Photo (JPG or PNG, max 5 MB)").set_input_files(
        {"name": "p.png", "mimeType": "image/png", "buffer": PNG})
    press(box, "+ Register Librarian")
    expect(box).to_be_hidden()
    expect(row(page, "lib-01").get_by_role("img")).to_be_visible()
    saved = query("SELECT * FROM librarian WHERE Librarian_ID='lib-01'")[0]
    assert saved["Password"].startswith("scrypt$") and saved["Photo"]


def test_03_librarian_adds_and_edits_books(open_as, query):
    page = desk(open_as)
    go(page, "/librarian/books")
    for book_id, title, copies in [("BK-1", "Thermodynamics", "2"), ("BK-2", "Last Copy", "1")]:
        press(page, "+ Add Book")
        box = dialog(page, "Add New Book")
        fill(box, {"Book ID / ISBN": book_id, "Book Title": title,
                   "Author": "Author", "Total Copies": copies})
        press(box, "+ Add to Catalog")
        expect(box).to_be_hidden()
    press(row(page, "BK-1"), "Edit")
    box = dialog(page, "Edit Book")
    fill(box, {"Author": "P. K. Nag", "Total Copies": "3"})
    press(box, "Save")
    expect(row(page, "BK-1")).to_contain_text("P. K. Nag")
    saved = query("SELECT * FROM book WHERE Book_ID='BK-1'")[0]
    assert (saved["Total_Copies"], saved["Available_Copies"]) == (3, 3)


def test_04_register_student_and_staff(open_as, query):
    page = desk(open_as)
    go(page, "/librarian/users")
    for user_id, kind, name in [("STU-1", "Student", "Priya Student"), ("STF-1", "Staff", "Ravi Staff")]:
        press(page, "+ Add User")
        box = dialog(page, "User Registration")
        choose(box, "User Type", kind)
        fill(box, {"User ID": user_id, "PRN / Employee ID": f"P-{user_id}", "Full Name": name,
                   "Email": f"{user_id.lower()}@example.com", "Course": "Diploma",
                   "Sub-course / Branch": "Mechanical Engineering",
                   "Password (min 6 characters)": "Stud@123"})
        press(box, "+ Register User")
        expect(box).to_be_hidden()
        expect(row(page, user_id)).to_contain_text(kind)
    rows = query("SELECT User_Type, Password FROM student ORDER BY Student_ID")
    assert [r["User_Type"] for r in rows] == ["Staff", "Student"]
    assert all(r["Password"].startswith("scrypt$") for r in rows)


def issue(page, person, book_id):
    go(page, "/librarian/circulation")
    page.get_by_label("Student / Staff Name").fill(person)
    page.locator(".combobox-list button").filter(has_text=person).click()
    page.get_by_label("Book ID / ISBN").fill(book_id)
    page.locator(".combobox-list button").filter(has_text=book_id).click()
    press(page, "Issue Book")
    flash(page, "Issued")


def test_05_issue_book_due_in_seven_days(open_as, query):
    page = desk(open_as)
    expect(page.get_by_text("Fine Collector")).to_have_count(0)
    issue(page, "Priya", "BK-1")
    loan = query("SELECT * FROM `transaction` WHERE Student_ID='STU-1'")[0]
    assert loan["Due_Date"] == date.today() + timedelta(days=7)
    assert query("SELECT Available_Copies a FROM book WHERE Book_ID='BK-1'")[0]["a"] == 2
    expect(row(page, "STU-1")).to_contain_text("Priya Student")


def test_06_unavailable_book_is_visible_but_disabled(open_as):
    page = desk(open_as)
    issue(page, "Ravi", "BK-2")
    page.get_by_label("Book ID / ISBN").fill("BK-2")
    option = page.locator(".combobox-list button").filter(has_text="BK-2")
    expect(option).to_be_visible()
    expect(option).to_be_disabled()


def test_07_warning_mails_on_day_6_and_7_only_once(query, db, monkeypatch, browser_name):
    from sqlalchemy.orm import Session

    from app.core.config import Settings
    from app.services import reminders

    sent = []
    monkeypatch.setattr(reminders, "send", lambda mail, settings: sent.append(mail))
    due = query("SELECT Due_Date d FROM `transaction` WHERE Student_ID='STU-1'")[0]["d"]
    settings = Settings(smtp_host="fake", smtp_from="lib@example.com")
    with Session(db.execution_options(isolation_level="READ COMMITTED")) as session:
        for days_before in (2, 1, 1, 0, 0):
            reminders.send_due_reminders(session, settings, due - timedelta(days=days_before))
    mine = [m for m in sent if m["To"] == "stu-1@example.com"]
    assert len(mine) == 2
    assert "Rs. 5 per day" in mine[0].get_content()


def test_08_overdue_return_charges_five_rupees_a_day(open_as, query):
    query("UPDATE `transaction` SET Due_Date=:d WHERE Student_ID='STU-1'",
          d=date.today() - timedelta(days=4))
    page = desk(open_as)
    go(page, "/librarian/circulation")
    press(row(page, "STU-1"), "Return")
    box = dialog(page, "Return Book")
    choose(box, "Fine", "Not collected (user pays later)")
    press(box, "Confirm Return")
    expect(box).to_be_hidden()
    loan = query("SELECT * FROM `transaction` WHERE Student_ID='STU-1'")[0]
    assert loan["Status"] == "Returned" and float(loan["Fine_Amount_INR"]) == 20
    assert not loan["Fine_Paid"]


def test_09_member_pays_by_qr_and_librarian_verifies(open_as, query):
    page = member(open_as)
    press(page, "Pay Fine")
    box = dialog(page, "Pay ₹20")
    expect(box.get_by_role("img", name="UPI payment QR code")).to_be_visible()
    fill(box, {"UTR / Transaction Reference No.": "UTR123456789"})
    press(box, "I have paid")
    expect(page.get_by_text("Awaiting verification")).to_be_visible()
    staff = desk(open_as)
    go(staff, "/librarian/payments")
    press(row(staff, "UTR123456789"), "Verify")
    expect(row(staff, "UTR123456789")).to_contain_text("Verified")
    assert query("SELECT Fine_Paid p FROM `transaction` WHERE Student_ID='STU-1'")[0]["p"]


def test_10_book_request_approve_and_fulfil(open_as, query):
    staff = desk(open_as)
    go(staff, "/librarian/requests")
    press(staff, "+ Request Books")
    box = dialog(staff, "Request New Books")
    fill(box, {"Book Title": "Robotics", "No. of Copies": "5", "Remark": "Needed for lab"})
    choose(box, "Branch", "Mechanical Engineering (ME)")
    press(box, "Send to Admin")
    expect(box).to_be_hidden()
    boss = admin(open_as)
    go(boss, "/admin/requests")
    for status in ("Approved", "Fulfilled"):
        press(row(boss, "Robotics"), "Update")
        box = dialog(boss, "Update Request")
        choose(box, "Status", status)
        fill(box, {"Remark": f"{status} by admin"})
        press(box, "Save")
        expect(box).to_be_hidden()
        expect(row(boss, "Robotics")).to_contain_text(status)
    staff.reload()
    expect(row(staff, "Robotics")).to_contain_text("Fulfilled by admin")
    saved = query("SELECT * FROM book_request")[0]
    assert (saved["status"], saved["copies"]) == ("Fulfilled", 5)


def test_11_newspaper_reaches_member(open_as, query):
    staff = desk(open_as)
    go(staff, "/librarian/newspapers")
    press(staff, "+ Add Newspaper")
    box = dialog(staff, "Add Newspaper")
    fill(box, {"Newspaper Name": "Daily Test", "Headlines / Summary": "Library opens late"})
    press(box, "Save")
    expect(box).to_be_hidden()
    page = member(open_as)
    go(page, "/user/newspapers")
    expect(row(page, "Daily Test")).to_contain_text("Library opens late")
    assert query("SELECT COUNT(*) n FROM newspaper")[0]["n"] == 1


def test_12_quiz_contest(open_as, query):
    staff = desk(open_as)
    go(staff, "/librarian/contests")
    press(staff, "+ New Contest")
    box = dialog(staff, "New Contest")
    now = datetime.now()
    fill(box, {"Title": "Friday Quiz", "Prize for Winner": "Book voucher",
               "Starts": f"{now - timedelta(hours=1):%Y-%m-%dT%H:%M}",
               "Ends": f"{now + timedelta(hours=1):%Y-%m-%dT%H:%M}", "Question": "2 + 2 = ?"})
    for number, value in enumerate(["4", "3", "5", "6"], start=1):
        box.get_by_placeholder(f"Option {number}", exact=True).fill(value)
    press(box, "Save")
    expect(box).to_be_hidden()
    page = member(open_as)
    go(page, "/user/contests")
    press(page, "Take Quiz")
    box = dialog(page, "Friday Quiz")
    box.get_by_role("radio", name="4", exact=True).check()
    press(box, "Submit Answers")
    flash(page, "You scored 1")
    assert query("SELECT score FROM contest_entry WHERE user_id='STU-1'")[0]["score"] == 1


def test_13_post_approval_like_and_comment(open_as, query):
    page = member(open_as)
    go(page, "/user/feed")
    press(page, "+ Share")
    box = dialog(page, "Share with the Library")
    fill(box, {"Title": "My Paper", "Your text / abstract": "An idea about heat engines."})
    box.get_by_label("PDF (optional, max 5 MB)").set_input_files(
        {"name": "p.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4\n%%EOF"})
    press(box, "Send for Approval")
    expect(box).to_be_hidden()
    assert query("SELECT status FROM post")[0]["status"] == "Pending"
    staff = desk(open_as)
    go(staff, "/librarian/feed")
    press(staff, "Review")
    box = dialog(staff, "Review Post")
    press(box, "Save")
    expect(box).to_be_hidden()
    page.reload()
    page.get_by_role("button", name="♡ 0").click()
    expect(page.get_by_role("button", name="♥ 1")).to_be_visible()
    page.get_by_placeholder("Write a comment…").fill("Great read")
    press(page, "Post")
    expect(page.locator(".comment")).to_contain_text("Great read")
    assert query("SELECT status FROM post")[0]["status"] == "Approved"
    assert query("SELECT COUNT(*) n FROM post_like")[0]["n"] == 1
    assert query("SELECT body FROM post_comment")[0]["body"] == "Great read"


def test_14_analytics_durations(open_as):
    page = desk(open_as)
    go(page, "/librarian/analytics")
    for label in ["1 Day", "7 Days", "1 Month", "3 Months", "6 Months", "1 Year"]:
        choose(page, "Duration", label)
        expect(page.locator("canvas").first).to_be_visible()


def test_15_login_is_remembered_for_14_days(open_as):
    page = member(open_as)
    cookie = next(c for c in page.context.cookies() if c["name"] == "library_session")
    days = (cookie["expires"] - datetime.now().timestamp()) / 86400
    assert 13.9 < days <= 14
    go(page, "/")
    page.wait_for_url("**/user/activity")


def test_16_elibrary_needs_internet(open_as):
    page = member(open_as)
    go(page, "/user/library")
    for tab in ["E-Books", "Research Papers", "Knowledge Books"]:
        press(page, tab)
        expect(page.locator("a.tile").first.or_(page.locator(".login-error"))).to_be_visible(
            timeout=60_000)
        if page.locator(".login-error").count():
            import pytest

            pytest.skip("The external library API did not respond.")
