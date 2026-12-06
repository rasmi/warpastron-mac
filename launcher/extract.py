"""Fetch the official WarpAstron updater and unpack the parts we run on macOS.

Nothing from WarpAstron is shipped with this launcher. This module downloads
the official Windows zip (or uses one you already downloaded), checks it
against known SHA-256 hashes, and reads WarpAstron's Python modules and images
out of the PyInstaller-built .exe inside it. It writes them to a local cache
on this Mac only.

The PyInstaller format reader below is our own code.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import marshal
import re
import shutil
import ssl
import struct
import tempfile
import urllib.request
import zipfile
import zlib
from pathlib import Path

# Releases this launcher has been tested with. Anything else is refused,
# because the app's internals (or its Python version) may have changed.
KNOWN_RELEASES = {
    "1.0.0": {
        "url": "https://www.warpastron.com/wp-content/uploads/2026/11/"
               "WarpAstron-Product-Firmware-Updater-1.0.0-Windows-x64.zip",
        "zip_sha256": "ff93bb66ad62b8d5aadc8d737fc60690577919ad6c32b81dd89dbf46313c103c",
        "exe_name": "WarpAstron Product Firmware Updater.exe",
        "exe_sha256": "0510c8be8aac0329c54d1b1917ad228718b24f4b26dfef0d2c3a3bbe06c02f79",
    },
}
DEFAULT_RELEASE = "1.0.0"

MAX_DOWNLOAD = 64 * 1024 * 1024
ASSET_NAMES = {
    "advanced-hand-controller-product.png",
    "updater-icon.png",
    "warpastron-logo-about.png",
    "warpastron-logo.png",
    "wd20ep-product.png",
}
MODULE_RE = re.compile(r"^wd_updater(\.[a-z_][a-z0-9_]*)*$")
COOKIE_MAGIC = b"MEI\014\013\012\013\016"
COOKIE_FMT = "!8sIIii64s"
TOC_FMT = "!iIIIBc"


class ExtractError(RuntimeError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(url: str) -> bytes:
    import certifi  # the managed Python has no system CA store

    ctx = ssl.create_default_context(cafile=certifi.where())
    req = urllib.request.Request(url, headers={"User-Agent": "mac-launcher/1.0"})
    with urllib.request.urlopen(req, context=ctx, timeout=60) as resp:
        data = resp.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ExtractError("Download is larger than expected; stopping.")
    return data


def _carchive(exe: bytes):
    pos = exe.rfind(COOKIE_MAGIC)
    if pos < 0:
        raise ExtractError("The .exe is not a PyInstaller app this launcher understands.")
    size = struct.calcsize(COOKIE_FMT)
    _, pkg_len, toc_off, toc_len, pyver, _ = struct.unpack(COOKIE_FMT, exe[pos:pos + size])
    base = pos + size - pkg_len
    if base < 0 or pyver != 312:
        raise ExtractError(f"Unexpected archive layout (Python {pyver}).")
    toc = exe[base + toc_off: base + toc_off + toc_len]
    entries, off = {}, 0
    while off < len(toc):
        entry_len, epos, clen, ulen, cflag, tcode = struct.unpack(TOC_FMT, toc[off:off + 18])
        if entry_len < 18:
            raise ExtractError("Corrupt archive table.")
        name = toc[off + 18: off + entry_len].rstrip(b"\0").decode("utf-8")
        off += entry_len
        entries[name] = (base + epos, clen, ulen, cflag, tcode)
    return entries


def _entry_bytes(exe: bytes, entry) -> bytes:
    pos, clen, ulen, cflag, _ = entry
    data = exe[pos:pos + clen]
    if cflag:
        data = zlib.decompress(data)
    if len(data) != ulen:
        raise ExtractError("Archive entry size mismatch.")
    return data


def _pyz_modules(pyz: bytes):
    if pyz[:4] != b"PYZ\0":
        raise ExtractError("Missing Python module archive.")
    magic = pyz[4:8]
    if magic != importlib.util.MAGIC_NUMBER:
        raise ExtractError("The updater was built for a different Python version than this one.")
    (toc_pos,) = struct.unpack("!i", pyz[8:12])
    toc = marshal.loads(pyz[toc_pos:])
    items = toc.items() if isinstance(toc, dict) else toc
    for name, (typecode, pos, length) in items:
        if MODULE_RE.match(name):
            code = zlib.decompress(pyz[pos:pos + length])
            yield name, typecode == 1, magic + b"\0" * 12 + code


def extract_app(exe: bytes, dest: Path) -> None:
    entries = _carchive(exe)
    pyz_name = next((n for n, e in entries.items() if e[4] in (b"z", b"Z")), None)
    if pyz_name is None:
        raise ExtractError("Missing Python module archive.")
    count = 0
    for name, is_pkg, pyc in _pyz_modules(_entry_bytes(exe, entries[pyz_name])):
        parts = name.split(".")
        target = dest.joinpath(*parts, "__init__.pyc") if is_pkg else dest.joinpath(*parts[:-1], parts[-1] + ".pyc")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(pyc)
        count += 1
    if count == 0 or not (dest / "wd_updater" / "gui.pyc").exists():
        raise ExtractError("The updater's modules were not found in the .exe.")
    (dest / "assets").mkdir(exist_ok=True)
    for asset in ASSET_NAMES:
        entry = entries.get("assets\\" + asset) or entries.get("assets/" + asset)
        if entry:
            (dest / "assets" / asset).write_bytes(_entry_bytes(exe, entry))


def prepare(cache_root: Path, adapter: Path, release: str = DEFAULT_RELEASE,
            zip_path: Path | None = None, refresh: bool = False, log=print) -> Path:
    """Return a folder holding the runnable app, building it if needed."""
    info = KNOWN_RELEASES[release]
    app_dir = cache_root / release / "app"
    if refresh and app_dir.exists():
        shutil.rmtree(app_dir)
    if not (app_dir / "wd_updater" / "gui.pyc").exists():
        if zip_path:
            log(f"Using {zip_path}")
            data = zip_path.read_bytes()
        else:
            log(f"Downloading the official updater {release} from warpastron.com…")
            data = download(info["url"])
        if _sha256(data) != info["zip_sha256"]:
            raise ExtractError(
                "This zip doesn't match the tested WarpAstron updater "
                f"{release} (SHA-256 differs). Stopping without running it.")
        log("SHA-256 matches the tested release.")
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            exe = zf.read(info["exe_name"])
        if _sha256(exe) != info["exe_sha256"]:
            raise ExtractError("The .exe inside the zip doesn't match the tested release.")
        cache_root.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(dir=cache_root))
        try:
            extract_app(exe, tmp)
            (cache_root / release).mkdir(parents=True, exist_ok=True)
            tmp.rename(app_dir)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)
        log(f"Unpacked to {app_dir}")
    # Always install the current copy of our macOS adapter.
    shutil.copyfile(adapter, app_dir / "wd_updater" / "platform_adapters" / "macos.py")
    return app_dir
