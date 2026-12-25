import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect
from sqlalchemy import create_engine, text

BASE = "http://localhost:3001"
RESULTS = Path(__file__).parent / "results"
HOME = {"Admin": "admin", "Librarian": "librarian", "User": "user"}
expect.set_options(timeout=30_000)  # the dev server compiles each page on first visit


@pytest.fixture(scope="session")
def db():
    url = os.environ["DATABASE_URL"]
    assert url.endswith("_test"), "Refusing to run against a non-test database."
    return create_engine(url, isolation_level="AUTOCOMMIT")


@pytest.fixture(scope="session")
def query(db):
    def run(sql, **params):
        with db.connect() as connection:
            result = connection.execute(text(sql), params)
            return [dict(row._mapping) for row in result] if result.returns_rows else []

    return run


@pytest.fixture(scope="session")
def open_as(browser):
    """A logged-in browser window per role, signing in through the flip book."""
    pages = {}

    def login(role, username, password):
        if role in pages:
            return pages[role]
        context = browser.new_context(record_video_dir=str(RESULTS / "videos"))
        page = context.new_page()
        page.set_default_timeout(30_000)
        page.goto(BASE)
        page.get_by_role("button", name="Open the login book").click()
        page.locator(".card-btn").filter(has_text=re.compile(f"^{role}$")).click()
        page.get_by_label("User ID / Email").fill(username)
        page.get_by_label("Password").fill(password)
        page.get_by_role("button", name="Authenticate & Open").click()
        page.wait_for_url(f"**/{HOME[role]}/**")
        pages[role] = page
        return page

    login.pages = pages
    yield login
    for page in pages.values():
        page.context.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and "open_as" in item.funcargs:
        for role, page in item.funcargs["open_as"].pages.items():
            page.screenshot(path=str(RESULTS / f"FAIL-{item.name}-{role}.png"), full_page=True)
