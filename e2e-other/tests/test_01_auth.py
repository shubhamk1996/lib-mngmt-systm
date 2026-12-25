"""Login, logout, sessions and access control."""
import pytest
import requests
from conftest import ADMIN_PASSWORD, API, HOME, PASSWORD, WEB, ui_login, uid
from playwright.sync_api import expect


def test_login_book_animation(new_page, snap):
    """Closed cover, page turn, login form (real animation)"""
    page = new_page(motion="no-preference")
    page.goto(WEB + "/")
    expect(page.get_by_role("button", name="Open the login book")).to_be_visible()
    snap(page, "cover_closed")
    page.get_by_role("button", name="Open the login book").click()
    expect(page.locator(".form-container")).to_have_css("opacity", "1")
    snap(page, "book_open")


@pytest.mark.parametrize("role", ["admin", "librarian", "user"])
def test_login_and_logout(role, new_page, seed, snap):
    """Valid login lands on the role's home; logout ends the session"""
    name = {"admin": "admin", "librarian": "lib-seed"}.get(role) or seed.user()["id"]
    page = new_page()
    ui_login(page, role, name, ADMIN_PASSWORD if role == "admin" else PASSWORD)
    page.wait_for_url(f"**{HOME[role]}")
    expect(page.locator(".sidebar")).to_be_visible()
    snap(page, "home")
    page.reload()
    expect(page.locator(".sidebar")).to_be_visible()
    page.get_by_role("button", name="Logout").click()
    page.wait_for_url(WEB + "/")
    page.goto(WEB + HOME[role])
    page.wait_for_url(WEB + "/")
    snap(page, "after_logout")


@pytest.mark.parametrize("role", ["admin", "librarian", "user"])
def test_wrong_password_shows_error(role, new_page, seed, snap):
    """Wrong password shows a readable error and stays on the login page"""
    page = new_page()
    ui_login(page, role, "admin", "wrong-password")
    expect(page.locator(".login-error")).to_contain_text("Invalid")
    assert page.url == WEB + "/"
    snap(page, "error")


def test_empty_login_is_blocked(new_page, snap):
    """Required fields stop an empty submit"""
    page = new_page()
    page.goto(WEB + "/")
    page.get_by_role("button", name="Open the login book").click()
    page.get_by_role("button", name="Authenticate & Open").click()
    assert page.get_by_label("User ID / Email").evaluate("e => e.validity.valueMissing")
    snap(page, "required")


def test_user_can_login_with_email(new_page, seed):
    """A student can sign in with email, in any letter case"""
    user = seed.user()
    page = new_page()
    ui_login(page, "user", user["email"].upper(), PASSWORD)
    page.wait_for_url(f"**{HOME['user']}")


@pytest.mark.parametrize("path", ["/admin/librarians", "/admin/analytics", "/librarian/circulation",
                                  "/librarian/users", "/user/activity", "/user/feed"])
def test_protected_pages_redirect_when_signed_out(path, new_page):
    """Protected pages send anonymous visitors to the login page"""
    page = new_page()
    page.goto(WEB + path)
    page.wait_for_url(WEB + "/")


def test_member_cannot_open_staff_pages_or_apis(login, seed):
    """A student is refused staff screens and staff APIs"""
    user = seed.user()
    page = login("user", user["id"])
    page.goto(WEB + "/librarian/users")
    page.wait_for_url(f"**{HOME['user']}")
    session = seed.session("user", user["id"], PASSWORD)
    for path in ("/api/users", "/api/books", "/api/librarians", "/api/loans", "/api/fines/payments", "/api/stats"):
        assert session.get(API + path).status_code == 403, path
        assert requests.get(API + path).status_code == 401, path


def test_repeated_wrong_passwords_are_throttled():
    """SECURITY: after many wrong passwords the server should slow or block"""
    target = uid("guess")  # a throwaway name, so later tests are not locked out
    codes = [requests.post(f"{API}/api/auth/login", json={"role": "admin", "username": target,
             "password": f"guess-{i}"}).status_code for i in range(20)]
    assert 429 in codes, f"20 wrong passwords were all answered with {set(codes)}: no rate limit"
