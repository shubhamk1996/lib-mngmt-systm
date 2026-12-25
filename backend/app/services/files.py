"""Uploads are stored under random names and accepted only by their real content."""

import re
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.exceptions import AppError, NotFoundError

IMAGES = {b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpg"}
DOCUMENTS = {b"%PDF-": "pdf"}
MAX_BYTES = 5 * 1024 * 1024
_NAME = re.compile(r"^[0-9a-f]{32}\.(png|jpg|pdf)$")


def save_upload(upload: UploadFile, allowed: dict[bytes, str]) -> str:
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise AppError("The file is larger than 5 MB.")
    ext = next((ext for magic, ext in allowed.items() if data.startswith(magic)), None)
    if not ext:
        raise AppError(f"Only {', '.join(sorted(allowed.values())).upper()} files are accepted.")
    name = f"{uuid.uuid4().hex}.{ext}"
    folder = Path(get_settings().upload_dir)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(data)
    return name


def path_of(name: str) -> Path:
    path = Path(get_settings().upload_dir) / name
    if not _NAME.match(name) or not path.is_file():
        raise NotFoundError("File not found.")
    return path
