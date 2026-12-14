import io
import mimetypes
import os
import uuid
from datetime import datetime, timedelta, timezone

from PIL import Image

from app.shared.config import settings

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
UPLOAD_ROOT = os.path.join(ROOT, "uploads")
CHUNK_SIZE = 64 * 1024
JST = timezone(timedelta(hours=9))


class UploadError(Exception):
    pass


def read_bounded(stream, max_bytes=None):
    if max_bytes is None:
        max_bytes = settings.upload_max_bytes
    chunks = []
    total = 0
    limit = max_bytes + 1
    while total < limit:
        chunk = stream.read(min(CHUNK_SIZE, limit - total))
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
    return b"".join(chunks)


def save_receipt_image(data):
    if not data:
        raise UploadError("empty")
    if len(data) > settings.upload_max_bytes:
        raise UploadError("too_large")
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
        image_format = image.format
    except Exception:
        raise UploadError("not_an_image")
    if image.width < 200 or image.height < 200:
        raise UploadError("too_small")
    extension = Image.registered_extensions().get("." + str(image_format).lower())
    if extension is None:
        extension = ".img"
    now = datetime.now(JST)
    folder = os.path.join(UPLOAD_ROOT, now.strftime("%Y"), now.strftime("%m"))
    os.makedirs(folder, exist_ok=True)
    name = uuid.uuid4().hex + extension
    path = os.path.join(folder, name)
    with open(path, "wb") as stored:
        stored.write(data)
    relative = os.path.relpath(path, UPLOAD_ROOT).replace(os.sep, "/")
    return relative, len(data), image.size


def absolute_path(relative):
    safe = os.path.normpath(relative).replace("\\", "/")
    if safe.startswith("..") or os.path.isabs(safe):
        raise UploadError("bad_path")
    return os.path.join(UPLOAD_ROOT, safe)
