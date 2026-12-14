#!/usr/bin/env python3
"""Generate Pixel PIF profiles directly from Google's official Android OTA packages.

Only the small META-INF/com/android/metadata member is fetched via HTTP Range.
No third-party build.prop index, payload dumper, or multi-GB OTA download needed.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import io
import json
from collections import OrderedDict
from pathlib import Path
import re
import sys
import tempfile
import os
import stat
import urllib.error
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "Toolbox-data/pif-devices.json"
DEFAULT = ROOT / "Toolbox-data/Pif-props.json"
OTA_PAGE = "https://developer.android.com/about/versions/17/qpr3/download-ota"
OTA_BASE = "https://dl.google.com/dl/android/aosp/"
DEFAULT_DEVICE = "grizzly"
META_PATH = "META-INF/com/android/metadata"
FILENAME = re.compile(r"(?P<device>[a-z0-9]+)_beta-ota-(?P<build>[a-z0-9.]+)-[0-9a-f]{8}\.zip")
FINGERPRINT = re.compile(
    r"google/(?P<product>[a-z0-9]+_beta)/(?P<device>[a-z0-9]+):"
    r"(?P<android>\d+)/(?P<build>[A-Z0-9._-]+)/"
    r"(?P<incremental>\d+):user/release-keys"
)
RANGE_HEADER = re.compile(r"bytes (\d+)-(\d+)/(\d+)")
MAX_HTML = 5 * 1024 * 1024
CHUNK = 128 * 1024
MAX_READ = 4 * 1024 * 1024


def request(url, *, byte_range=None, max_bytes=MAX_HTML):
    headers = {
        "User-Agent": "Kaorios-PIF/2.0 (official Google OTA metadata)",
        "Accept-Encoding": "identity",
    }
    if url.startswith("https://developer.android.com/"):
        headers["Cookie"] = "devsite_wall_acks=nexus-ota-tos"
    if byte_range is not None:
        headers["Range"] = f"bytes={byte_range[0]}-{byte_range[1]}"
    req = urllib.request.Request(url, headers=headers)
    try:
        response = urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as error:
        raise ValueError(f"HTTP {error.code} from {url}") from error
    with response:
        if response.geturl().split("/")[2] not in ("developer.android.com", "dl.google.com"):
            raise ValueError("Unexpected download host")
        expected_status = 206 if byte_range is not None else 200
        if response.status != expected_status:
            raise ValueError(f"Expected HTTP {expected_status}, got {response.status}")
        if response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("Unexpected content encoding")
        content_range = response.headers.get("Content-Range")
        data = response.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError("Response exceeds the allowed size")
    return data, content_range


def official_images():
    """Discover OTA names on Google's Android Developers page (not a mirror)."""
    html = request(OTA_PAGE)[0].decode("utf-8")
    found = {}
    print("OTA bluejay occurrences:", len(re.findall(r"bluejay_beta-ota", html)))
    for match in FILENAME.finditer(html):
        if match.group("device") == "bluejay":
            print("Google OTA HTML context:", repr(html[max(0, match.start()-500):match.end()+500]))
    index = html.find("id=\"bluejay_ota_zip\"")
    if index >= 0:
        print("Google OTA modal context:", repr(html[index:index+1800]))
    for match in FILENAME.finditer(html):
        device = match.group("device")
        filename = match.group(0)
        if device in found and found[device] != filename:
            raise ValueError(f"Ambiguous OTA files for {device}")
        found[device] = filename
    if len(found) < 20 or DEFAULT_DEVICE not in found:
        raise ValueError(f"Google OTA page is incomplete ({len(found)} devices)")
    return found


class RemoteZip(io.RawIOBase):
    """A seekable, read-only byte-range view of a Google-hosted OTA ZIP."""

    def __init__(self, url):
        super().__init__()
        if not url.startswith(OTA_BASE) or not re.fullmatch(
                r"[a-z0-9_.-]+\.zip", url[len(OTA_BASE):]):
            raise ValueError("Untrusted OTA URL")
        self.url = url
        first, content_range = request(url, byte_range=(0, 0), max_bytes=1)
        match = RANGE_HEADER.fullmatch(content_range or "")
        if (match is None or match.group(1) != "0" or match.group(2) != "0"
                or len(first) != 1):
            raise ValueError("Google download does not support byte ranges")
        self.size = int(match.group(3))
        if self.size < 128 or self.size > 16 * 1024**3:
            raise ValueError("Unexpected OTA ZIP size")
        self.position = 0
        self.cache = OrderedDict()

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_CUR:
            offset += self.position
        elif whence == io.SEEK_END:
            offset += self.size
        elif whence != io.SEEK_SET:
            raise ValueError("Invalid seek mode")
        if offset < 0 or offset > self.size:
            raise ValueError("Seeking outside OTA image")
        self.position = offset
        return offset

    def block(self, index):
        if index in self.cache:
            self.cache.move_to_end(index)
            return self.cache[index]
        start = index * CHUNK
        end = min(self.size, start + CHUNK) - 1
        data, content_range = request(self.url, byte_range=(start, end), max_bytes=CHUNK)
        if (content_range != f"bytes {start}-{end}/{self.size}"
                or len(data) != end - start + 1):
            raise ValueError("Inconsistent OTA byte-range response")
        self.cache[index] = data
        if len(self.cache) > 8:
            self.cache.popitem(last=False)
        return data

    def read(self, size=-1):
        if size is None or size < 0:
            size = self.size - self.position
        size = min(size, self.size - self.position)
        if size > MAX_READ:
            raise ValueError("Refusing to download a large OTA segment")
        parts = []
        remaining = size
        while remaining:
            index = self.position // CHUNK
            offset = self.position % CHUNK
            chunk = self.block(index)
            piece = chunk[offset:offset + remaining]
            if not piece:
                raise ValueError("Unexpected end of OTA range")
            parts.append(piece)
            self.position += len(piece)
            remaining -= len(piece)
        return b"".join(parts)


def read_ota_metadata(filename):
    url = OTA_BASE + filename
    with RemoteZip(url) as remote, zipfile.ZipFile(remote) as ota:
        entry = ota.getinfo(META_PATH)
        if entry.file_size > 65536 or entry.compress_size > 65536:
            raise ValueError("Unexpected OTA metadata size")
        raw = ota.read(entry)
    fields = {}
    for line in raw.decode("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError("Malformed OTA metadata")
        key, value = line.split("=", 1)
        if key in fields and fields[key] != value:
            raise ValueError(f"Conflicting OTA metadata: {key}")
        fields[key] = value
    return fields


def make_profile(device, old_profile, filename, metadata):
    fingerprint = metadata.get("post-build", "")
    match = FINGERPRINT.fullmatch(fingerprint)
    if not match or match["device"] != device or match["product"] != f"{device}_beta":
        raise ValueError(f"Invalid post-build fingerprint for {device}")
    filename_match = FILENAME.fullmatch(filename)
    if not filename_match or filename_match["device"] != device:
        raise ValueError(f"Unexpected OTA filename for {device}")
    if filename_match["build"].lower() != match["build"].lower():
        raise ValueError(f"Filename/build mismatch for {device}")
    if metadata.get("post-build-incremental") != match["incremental"]:
        raise ValueError(f"Incremental mismatch for {device}")
    patch = metadata.get("post-security-patch-level", "")
    dt.date.fromisoformat(patch)
    sdk = metadata.get("post-sdk-level")
    if sdk != str(int(match["android"]) + 20):
        # Android 17 uses API level 37, etc. Explicitly check plausible metadata.
        if not sdk or not sdk.isdigit() or int(sdk) < 30:
            raise ValueError(f"Invalid SDK metadata for {device}")
    if metadata.get("pre-device") and device not in metadata["pre-device"].split("|"):
        raise ValueError(f"Device mismatch in OTA metadata for {device}")
    if metadata.get("ota-type", "AB") != "AB":
        raise ValueError(f"Unexpected OTA type for {device}")
    initial_sdk = old_profile["DEVICE_INITIAL_SDK_INT"]
    if not str(initial_sdk).isdigit() or not 1 <= int(initial_sdk) <= int(sdk):
        raise ValueError(f"Invalid initial SDK for {device}")
    return {
        "name": old_profile["name"],
        "MANUFACTURER": "Google",
        "BRAND": "google",
        "MODEL": old_profile["MODEL"],
        "DEVICE": device,
        "PRODUCT": match["product"],
        "FINGERPRINT": fingerprint,
        "SECURITY_PATCH": patch,
        "DEVICE_INITIAL_SDK_INT": str(initial_sdk),
    }


def version(profile):
    match = FINGERPRINT.fullmatch(profile["FINGERPRINT"])
    if match is None:
        raise ValueError("Invalid local PIF fingerprint")
    return int(match["android"]), int(match["incremental"])


def build_catalog():
    old = json.loads(CATALOG.read_text(encoding="utf-8"))
    items = old["devices"]
    by_code = {item["DEVICE"]: item for item in items}
    if len(items) != len(by_code) or len(items) < 20 or DEFAULT_DEVICE not in by_code:
        raise ValueError("Invalid existing PIF catalog")
    discovered = official_images()
    if by_code.keys() - discovered.keys():
        raise ValueError(f"Google page missing devices: {sorted(by_code.keys() - discovered.keys())}")
    if discovered.keys() - by_code.keys():
        raise ValueError(f"New Pixel models need an initial SDK/model mapping: "
                         f"{sorted(discovered.keys() - by_code.keys())}")
    def one(item):
        device = item["DEVICE"]
        metadata = read_ota_metadata(discovered[device])
        return make_profile(device, item, discovered[device], metadata)
    with ThreadPoolExecutor(max_workers=5) as pool:
        profiles = list(pool.map(one, items))
    for old_item, new_item in zip(items, profiles):
        if version(new_item) < version(old_item):
            raise ValueError(f"Refusing PIF downgrade for {old_item['DEVICE']}")
        if new_item["SECURITY_PATCH"] < old_item["SECURITY_PATCH"]:
            raise ValueError(f"Refusing security patch downgrade for {old_item['DEVICE']}")
    return {"devices": profiles}


def publish(catalog, dry_run=False):
    default_profile = next(item for item in catalog["devices"]
                           if item["DEVICE"] == DEFAULT_DEVICE)
    changes = []
    for path, data in ((CATALOG, catalog), (DEFAULT, default_profile)):
        content = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        if path.read_bytes() != content:
            changes.append((path, content))
    if dry_run:
        for path, _ in changes:
            print(f"Would update {path.relative_to(ROOT)}")
        return len(changes)
    staged = []
    try:
        for path, content in changes:
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".pif-", delete=False) as fh:
                tmp = Path(fh.name)
                staged.append((tmp, path))
                fh.write(content)
                fh.flush()
                os.fsync(fh.fileno())
                tmp.chmod(stat.S_IMODE(path.stat().st_mode))
        for temp, path in staged:
            os.replace(temp, path)
    finally:
        for temp, _ in staged:
            temp.unlink(missing_ok=True)
    return len(changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate Google OTA data without modifying JSON files")
    args = parser.parse_args()
    catalog = build_catalog()
    count = publish(catalog, dry_run=args.dry_run)
    print(f"Google official Pixel OTA: {len(catalog['devices'])} devices; "
          f"{count} file(s) {'would change' if args.dry_run else 'updated'}; "
          f"default={DEFAULT_DEVICE}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, UnicodeError, zipfile.BadZipFile,
            urllib.error.URLError) as error:
        print(f"PIF update failed: {error}", file=sys.stderr)
        sys.exit(1)
