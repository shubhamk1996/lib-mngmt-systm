"""Shared fixtures: browser, screenshots, database checks, API seeding and the final report."""
import json
import os
import re
import uuid
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pymysql
import pytest
import requests
from playwright.sync_api import expect, sync_playwright

WEB, API = os.environ["E2E_WEB"], os.environ["E2E_API"]
OUT = Path(os.environ["E2E_OUT"])
ADMIN_PASSWORD = os.environ["E2E_ADMIN_PASSWORD"]
PASSWORD = "Pass@123"
HOME = {"admin": "/admin/librarians", "librarian": "/librarian/circulation", "user": "/user/activity"}
expect.set_options(timeout=10_000)

RESULTS, NOTES, SHOTS = {}, defaultdict(list), defaultdict(list)


def uid(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:6]}"


class DB:
    def __init__(self):
        self.con = pymysql.connect(
            host=os.environ["E2E_DB_HOST"], port=int(os.environ["E2E_DB_PORT"]),
            user=os.environ["E2E_DB_USER"], password=os.environ["E2E_DB_PASSWORD"],
            database=os.environ["E2E_DB_NAME"], autocommit=True,
            cursorclass=pymysql.cursors.DictCursor,
        )

    def all(self, sql, *args):
        with self.con.cursor() as cur:
            cur.execute(sql, args)
            return list(cur.fetchall())

    def one(self, sql, *args):
        rows = self.all(sql, *args)
        return rows[0] if rows else None


class Seed:
    """Creates prerequisite data through the real API, so each test stands alone."""

    def __init__(self):
        self.admin = self.session("admin", "admin", ADMIN_PASSWORD)
        self.librarian_id = "lib-seed"
        self._ok(self.admin.post(f"{API}/api/librarians", json={
            "id": self.librarian_id, "name": "Seed Librarian", "email": "seed.lib@example.com",
            "shift": "Morning", "password": PASSWORD}), allow=409)
        self.desk = self.session("librarian", self.librarian_id, PASSWORD)

    @staticmethod
    def _ok(response, allow=None):
        assert response.ok or response.status_code == allow, f"seed failed: {response.status_code} {response.text}"
        return response

    def session(self, role, username, password):
        s = requests.Session()
        self._ok(s.post(f"{API}/api/auth/login", json={"role": role, "username": username, "password": password}))
        return s

    def user(self, **extra):
        user_id = uid("STU")
        data = {"id": user_id, "prn": uid("PRN"), "name": f"Asha Patil {user_id[-6:]}", "user_type": "Student",
                "course": "Diploma", "subcourse": "Computer Engineering", "year": "TY",
                "contact": "9876543210", "email": f"{user_id.lower()}@example.com", "password": PASSWORD}
        data.update(extra)
        self._ok(self.desk.post(f"{API}/api/users", json=data))
        return data

    def book(self, copies=3, **extra):
        book_id = uid("BK")
        data = {"id": book_id, "title": f"Data Structures {book_id[-6:]}", "author": "Dr. A. P. Godse",
                "branch_code": "CO", "copies": copies}
        data.update(extra)
        self._ok(self.desk.post(f"{API}/api/books", json=data))
        return data

    def issue(self, user, book):
        self._ok(self.desk.post(f"{API}/api/loans/issue", json={"user_id": user["id"], "book_id": book["id"]}))


@pytest.fixture(scope="session")
def db():
    return DB()


@pytest.fixture(scope="session")
def seed():
    return Seed()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=not os.getenv("HEADED"), slow_mo=int(os.getenv("SLOWMO", "0")))
        yield b
        b.close()


@pytest.fixture
def new_page(browser, request):
    """Factory for a fresh browser (own cookies). Records JS errors and failed API calls."""
    contexts, name = [], request.node.name

    def make(width=1366, height=768, motion="reduce", **kwargs):
        context = browser.new_context(viewport={"width": width, "height": height}, reduced_motion=motion, **kwargs)
        context.set_default_timeout(10_000)
        contexts.append(context)
        page = context.new_page()
        page.on("pageerror", lambda e: NOTES[name].append(f"JS ERROR: {e}"))
        page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
                and NOTES[name].append(f"console: {m.text[:200]}"))
        page.on("response", lambda r: r.status >= 400 and "/api/" in r.url and not r.url.endswith("/api/auth/me")
                and NOTES[name].append(f"HTTP {r.status} {r.request.method} {r.url.replace(WEB, '')}"))
        return page

    yield make
    failed = RESULTS.get(request.node.nodeid, {}).get("outcome") == "failed"
    for context in contexts:
        for page in context.pages:
            if failed:
                shot(page, name, "FAILED_here")
        context.close()


def shot(page, test_name, label):
    folder = OUT / "screenshots" / re.sub(r"[^\w.-]+", "_", test_name)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{len(SHOTS[test_name]) + 1:02d}_{re.sub(r'[^\w-]+', '_', label)}.jpg"
    try:
        page.screenshot(path=str(path), full_page=True, type="jpeg", quality=65, animations="disabled", timeout=8000,
                        style="html, body { height: auto !important; overflow: visible !important; }")
        SHOTS[test_name].append(str(path.relative_to(OUT)))
    except Exception as error:  # a screenshot must never fail a test
        NOTES[test_name].append(f"screenshot failed: {error}")


@pytest.fixture
def snap(request):
    return lambda page, label: shot(page, request.node.name, label)


@pytest.fixture
def login(new_page, snap, seed):
    """Signs in exactly like a person: open the book, pick a role, type, click."""

    def do(role, username=None, password=None, **kwargs):
        username = username or {"admin": "admin", "librarian": "lib-seed"}[role]
        password = password or (ADMIN_PASSWORD if role == "admin" else PASSWORD)
        page = new_page(**kwargs)
        ui_login(page, role, username, password)
        page.wait_for_url(f"**{HOME[role]}")
        expect(page.locator(".sidebar")).to_be_visible()
        return page

    return do


def ui_login(page, role, username, password):
    page.goto(WEB + "/")
    page.get_by_role("button", name="Open the login book").click()
    page.locator(".card-btn", has_text=role.capitalize()).click()
    page.get_by_label("User ID / Email").press_sequentially(username, delay=10)
    page.get_by_label("Password", exact=True).press_sequentially(password, delay=10)
    page.get_by_role("button", name="Authenticate & Open").click()


def open_page(page, path):
    page.locator(f'.nav-item[href="{path}"]').click()
    page.wait_for_url(f"**{path}")


def row(page, text):
    return page.locator("tbody tr").filter(has_text=text).first


def dialog(page, title):
    return page.get_by_role("dialog", name=title)


def flash(page, text):
    expect(page.get_by_role("status")).to_contain_text(text)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    if report.when == "call" or report.outcome != "passed":
        entry = RESULTS.setdefault(item.nodeid, {"outcome": "passed", "error": "", "name": item.name,
                                                 "doc": (item.function.__doc__ or "").strip()})
        if report.outcome != "passed":
            entry["outcome"] = report.outcome
            entry["error"] = str(report.longrepr)[-1800:]


def pytest_sessionfinish(session):
    OUT.mkdir(parents=True, exist_ok=True)
    count = lambda o: sum(r["outcome"] == o for r in RESULTS.values())
    lines = [f"# AutoStack Library - test report ({datetime.now():%Y-%m-%d %H:%M})", "",
             f"**Total {len(RESULTS)} | Passed {count('passed')} | Failed {count('failed')} | Skipped {count('skipped')}**",
             "", "| Result | Test | What it checks |", "|---|---|---|"]
    lines += [f"| {r['outcome'].upper()} | {r['name']} | {r['doc']} |" for r in RESULTS.values()]
    lines += ["", "## Failures"]
    for r in RESULTS.values():
        if r["outcome"] == "failed":
            lines += ["", f"### {r['name']}", "```", r["error"], "```"]
    lines += ["", "## Browser errors and rejected API calls (some are expected in negative tests)"]
    for name, notes in NOTES.items():
        lines += ["", f"**{name}**"] + [f"- {n}" for n in dict.fromkeys(notes)]
    (OUT / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    (OUT / "results.json").write_text(json.dumps(
        {"results": list(RESULTS.values()), "notes": NOTES, "screenshots": SHOTS}, indent=1), encoding="utf-8")
    gallery = "".join(f"<h3>{n}</h3>" + "".join(
        f'<a href="{p}"><img src="{p}" loading="lazy" width="320" title="{p}"></a> ' for p in ps)
        for n, ps in SHOTS.items())
    (OUT / "screenshots.html").write_text(f"<meta charset=utf-8><h1>Screenshots</h1>{gallery}", encoding="utf-8")
