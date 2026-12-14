#!/usr/bin/env python3
"""Fetch verified Pixel Beta build properties and refresh the PIF catalog."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "Toolbox-data/pif-devices.json"
DEFAULT = ROOT / "Toolbox-data/Pif-props.json"
UPSTREAM = "VictorGabriel7Dev/build.prop"
API = f"https://api.github.com/repos/{UPSTREAM}"
RAW = f"https://raw.githubusercontent.com/{UPSTREAM}"
DEFAULT_DEVICE = "grizzly"  # Pixel 11 Pro
MAX_PATCH_GAP_DAYS = 90  # Exclude discontinued beta cohorts, e.g. Pixel 6/6 Pro.
FINGERPRINT_RE = re.compile(
    r"google/([a-z0-9]+_beta)/([a-z0-9]+):(\d+)/([A-Z0-9._-]+)/([0-9]+):user/release-keys"
)
REQUIRED_PROPS = (
    "ro.system_ext.build.fingerprint", "ro.product.system_ext.manufacturer",
    "ro.product.system_ext.brand", "ro.product.system_ext.model",
    "ro.product.system_ext.device", "ro.product.system_ext.name",
    "ro.product.first_api_level", "ro.build.version.security_patch",
    "ro.build.version.release", "ro.build.version.incremental", "ro.build.id",
)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected redirect from source")


def fetch(url, limit):
    """Fetch a size-bounded source file without following redirects."""
    request = urllib.request.Request(url, headers={
        "User-Agent": "Kaorios-Toolbox-PIF-updater",
        "Accept": "application/vnd.github+json" if url.startswith(API) else "text/plain",
    })
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=20) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("Unexpected source response")
        body = response.read(limit + 1)
    if len(body) > limit:
        raise ValueError("Source file is too large")
    return body


def parse_properties(content):
    props = {}
    for line in content.decode("utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError("Malformed build.prop line")
        key, value = line.split("=", 1)
        if key in REQUIRED_PROPS and key in props and props[key] != value:
            raise ValueError(f"Conflicting property: {key}")
        props[key] = value
    missing = set(REQUIRED_PROPS) - props.keys()
    if missing:
        raise ValueError(f"Missing build properties: {sorted(missing)}")
    return props


def parse_device(codename, metadata, channel, content):
    props = parse_properties(content)
    fingerprint = props["ro.system_ext.build.fingerprint"]
    match = FINGERPRINT_RE.fullmatch(fingerprint)
    if not match:
        raise ValueError(f"Unexpected fingerprint for {codename}")
    product, device, android, build, incremental = match.groups()
    model = metadata["model"]
    sdk = str(metadata["first_api_level"])
    patch = props["ro.build.version.security_patch"]
    dt.date.fromisoformat(patch)
    expected = {
        "ro.product.system_ext.manufacturer": "Google",
        "ro.product.system_ext.brand": "google",
        "ro.product.system_ext.model": model,
        "ro.product.system_ext.device": codename,
        "ro.product.system_ext.name": product,
        "ro.product.first_api_level": sdk,
        "ro.build.version.security_patch": channel["security_patch"],
        "ro.build.version.release": android,
        "ro.build.version.incremental": incremental,
        "ro.build.id": build,
    }
    if (device != codename or product != f"{codename}_beta"
            or android != str(channel["android"])
            or build != channel["build"] or incremental != str(channel["incremental"])
            or any(props[key] != value for key, value in expected.items())
            or not sdk.isdigit() or not 1 <= int(sdk) <= 100):
        raise ValueError(f"Inconsistent build properties for {codename}")
    return {
        "name": f"{model} ({codename})", "MANUFACTURER": "Google", "BRAND": "google",
        "MODEL": model, "DEVICE": codename, "PRODUCT": product,
        "FINGERPRINT": fingerprint, "SECURITY_PATCH": patch, "DEVICE_INITIAL_SDK_INT": sdk,
    }


def get_snapshot():
    branch = json.loads(fetch(f"{API}/branches/main", 16384))
    sha = branch.get("commit", {}).get("sha")
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Invalid upstream commit SHA")
    manifest = json.loads(fetch(f"{RAW}/{sha}/index.json", 262144))
    devices = manifest.get("devices")
    if not isinstance(devices, dict):
        raise ValueError("Invalid upstream device index")

    candidates = []
    for codename, metadata in devices.items():
        if not isinstance(codename, str) or not re.fullmatch(r"[a-z0-9]+", codename):
            raise ValueError("Invalid device codename")
        if not isinstance(metadata, dict):
            raise ValueError(f"Invalid index entry for {codename}")
        channel = metadata.get("channels", {}).get("beta")
        if not channel or int(channel.get("android", 0)) < 17:
            continue
        if not isinstance(metadata.get("model"), str) or not metadata["model"].startswith("Pixel "):
            raise ValueError(f"Invalid model for {codename}")
        patch = dt.date.fromisoformat(channel["security_patch"])
        path = channel["latest"]
        if not isinstance(path, str) or not re.fullmatch(
                rf"{codename}/{codename}_beta_[0-9]+\.prop", path):
            raise ValueError(f"Unsafe beta file path for {codename}")
        candidates.append((codename, metadata, channel, patch))
    if not candidates:
        raise ValueError("Upstream has no Pixel Beta profiles")
    newest_patch = max(entry[3] for entry in candidates)
    current = [(code, meta, channel) for code, meta, channel, patch in candidates
               if (newest_patch - patch).days <= MAX_PATCH_GAP_DAYS]
    if len(current) < 20 or DEFAULT_DEVICE not in {entry[0] for entry in current}:
        raise ValueError("Incomplete upstream beta cohort; refusing to overwrite")

    def retrieve(entry):
        code, meta, channel = entry
        return parse_device(code, meta, channel, fetch(f"{RAW}/{sha}/{channel['latest']}", 262144))

    with ThreadPoolExecutor(max_workers=6) as pool:
        profiles = list(pool.map(retrieve, current))
    return sha, {profile["DEVICE"]: profile for profile in profiles}


def revision(profile):
    match = FINGERPRINT_RE.fullmatch(profile["FINGERPRINT"])
    if not match:
        raise ValueError("Invalid existing PIF fingerprint")
    return int(match.group(3)), int(match.group(5))


def make_catalog(profiles, existing):
    old = existing.get("devices")
    if not isinstance(old, list):
        raise ValueError("Invalid existing PIF catalog")
    old_by_code = {item["DEVICE"]: item for item in old}
    if len(old_by_code) != len(old):
        raise ValueError("Duplicate device in existing PIF catalog")
    if not old_by_code.keys() <= profiles.keys():
        raise ValueError("Upstream is missing existing devices; refusing to delete them")
    outdated = [code for code, profile in old_by_code.items()
                if revision(profiles[code]) < revision(profile)]
    if outdated:
        print(f"Upstream beta is older for {', '.join(outdated)}; keeping current catalog")
        return existing
    order = [item["DEVICE"] for item in old]
    order.extend(sorted(profiles.keys() - old_by_code.keys()))
    return {"devices": [profiles[code] for code in order]}


def publish(data, dry_run=False):
    files = [(CATALOG, data), (DEFAULT, next(
        item for item in data["devices"] if item["DEVICE"] == DEFAULT_DEVICE))]
    staged = []
    try:
        for path, value in files:
            contents = (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            if path.read_bytes() == contents:
                continue
            if dry_run:
                print(f"Would update {path.relative_to(ROOT)}")
                continue
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".pif-", delete=False) as output:
                tmp = Path(output.name)
                staged.append((tmp, path))
                output.write(contents)
                output.flush()
                os.fsync(output.fileno())
                tmp.chmod(stat.S_IMODE(path.stat().st_mode))
        for tmp, path in staged:
            os.replace(tmp, path)
    finally:
        for tmp, _ in staged:
            tmp.unlink(missing_ok=True)
    return len(staged)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Validate without changing JSON files")
    args = parser.parse_args()
    sha, profiles = get_snapshot()
    old_catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    catalog = make_catalog(profiles, old_catalog)
    changed = publish(catalog, dry_run=args.dry_run)
    print(f"Pixel Beta snapshot {sha[:12]}: {len(catalog['devices'])} devices; "
          f"{changed} file(s) updated; default={DEFAULT_DEVICE}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, UnicodeError, KeyError, TypeError, StopIteration, OSError,
            urllib.error.URLError) as error:
        print(f"PIF update failed: {error}", file=sys.stderr)
        sys.exit(1)
