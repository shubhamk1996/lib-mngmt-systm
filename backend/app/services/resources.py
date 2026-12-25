"""E-books (Open Library) and research papers (arXiv). Neither needs an API key."""

import json
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from app.core.exceptions import AppError

CACHE_SECONDS = 6 * 3600
ARXIV_GAP_SECONDS = 3  # required by arXiv's terms of use
_cache: dict[tuple[str, str], tuple[float, list[dict]]] = {}
_arxiv_lock = threading.Lock()
_arxiv_last = 0.0
_ATOM = {"a": "http://www.w3.org/2005/Atom"}


def _download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "AutoStackLibrary/3.0"})
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read()


def parse_open_library(payload: bytes) -> list[dict]:
    items = []
    for doc in json.loads(payload).get("docs", []):
        archive = doc.get("ia") or []
        url = (
            f"https://archive.org/details/{urllib.parse.quote(archive[0])}"
            if archive
            else f"https://openlibrary.org{doc.get('key', '')}"
        )
        items.append(
            {
                "title": doc.get("title", "Untitled"),
                "authors": ", ".join(doc.get("author_name", [])[:3]),
                "year": str(doc.get("first_publish_year") or ""),
                "url": url,
            }
        )
    return items


def parse_arxiv(payload: bytes) -> list[dict]:
    items = []
    for entry in ET.fromstring(payload).findall("a:entry", _ATOM):
        authors = [a.findtext("a:name", "", _ATOM) for a in entry.findall("a:author", _ATOM)]
        items.append(
            {
                "title": " ".join(entry.findtext("a:title", "", _ATOM).split()),
                "authors": ", ".join(authors[:3]),
                "year": entry.findtext("a:published", "", _ATOM)[:4],
                "url": entry.findtext("a:id", "", _ATOM).replace("http://", "https://"),
            }
        )
    return items


def _open_library(query: str) -> list[dict]:
    params = {
        "q": f"{query} ebook_access:public",
        "fields": "key,title,author_name,first_publish_year,ia",
        "limit": 18,
    }
    url = "https://openlibrary.org/search.json?" + urllib.parse.urlencode(params)
    return parse_open_library(_download(url))


def _arxiv(topic: str) -> list[dict]:
    global _arxiv_last
    clean = topic.replace('"', " ")
    params = {"search_query": f'all:"{clean}"', "max_results": 18, "sortBy": "relevance"}
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
    with _arxiv_lock:
        time.sleep(max(0.0, _arxiv_last + ARXIV_GAP_SECONDS - time.monotonic()))
        try:
            return parse_arxiv(_download(url))
        finally:
            _arxiv_last = time.monotonic()


def search(kind: str, topic: str) -> list[dict]:
    key = (kind, topic.lower())
    cached = _cache.get(key)
    if cached and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]
    try:
        if kind == "papers":
            items = _arxiv(topic)
        else:
            items = _open_library(topic if kind == "ebooks" else "general knowledge")
    except (OSError, ValueError, ET.ParseError) as error:
        if cached:
            return cached[1]
        raise AppError("The online library is not responding. Please try again later.") from error
    _cache[key] = (time.time(), items)
    return items
