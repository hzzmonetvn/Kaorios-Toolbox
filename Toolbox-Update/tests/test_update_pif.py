#!/usr/bin/env python3
"""Offline regression tests for the official-Google PIF builder."""

import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "Toolbox-Update/scripts/update_pif.py"
SPEC = importlib.util.spec_from_file_location("kaorios_update_pif", MODULE_PATH)
pif = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pif)


class PixelOtaTests(unittest.TestCase):
    FILENAME = "grizzly_beta-ota-dp11.261109.008.a1-66b75907.zip"
    DOWNLOAD_URL = "https://dl.google.com/developers/android/cinnamonbun/images/ota/" + FILENAME
    FINGERPRINT = (
        "google/grizzly_beta/grizzly:17/DP11.261109.008.A1/"
        "17161117:user/release-keys"
    )

    def metadata(self):
        return {
            "ota-type": "AB",
            "post-build": self.FINGERPRINT,
            "post-build-incremental": "17161117",
            "post-sdk-level": "37",
            "post-security-patch-level": "2026-11-05",
            "pre-device": "grizzly",
        }

    def test_metadata_downloads_only_zip_ranges(self):
        data = io.BytesIO()
        text = "\n".join(f"{k}={v}" for k, v in self.metadata().items()).encode()
        with zipfile.ZipFile(data, "w", allowZip64=True) as z:
            z.writestr("payload.bin", b"x" * 524288, compress_type=zipfile.ZIP_STORED)
            z.writestr(pif.META_PATH, text, compress_type=zipfile.ZIP_DEFLATED)
        archive = data.getvalue()
        transferred = 0

        def fake_request(url, *, byte_range=None, max_bytes=pif.MAX_HTML):
            nonlocal transferred
            self.assertEqual(url, self.DOWNLOAD_URL)
            self.assertIsNotNone(byte_range)
            start, end = byte_range
            body = archive[start:end + 1]
            self.assertLessEqual(len(body), max_bytes)
            transferred += len(body)
            return body, f"bytes {start}-{end}/{len(archive)}"

        with patch.object(pif, "request", side_effect=fake_request):
            fields = pif.read_ota_metadata(self.DOWNLOAD_URL)
        self.assertEqual(fields, self.metadata())
        self.assertLess(transferred, len(archive) * 0.75)

    def test_profile_matches_google_metadata(self):
        old = {
            "name": "Pixel 11 Pro (grizzly)", "MODEL": "Pixel 11 Pro",
            "DEVICE": "grizzly", "DEVICE_INITIAL_SDK_INT": "37",
        }
        result = pif.make_profile("grizzly", old, self.FILENAME, self.metadata())
        self.assertEqual(result["FINGERPRINT"], self.FINGERPRINT)
        self.assertEqual(result["DEVICE_INITIAL_SDK_INT"], "37")

    def test_rejects_mismatched_build(self):
        old = {"name": "Pixel 11 Pro (grizzly)", "MODEL": "Pixel 11 Pro",
               "DEVICE": "grizzly", "DEVICE_INITIAL_SDK_INT": "37"}
        bad = self.metadata()
        bad["post-build-incremental"] = "99999999"
        with self.assertRaisesRegex(ValueError, "Incremental mismatch"):
            pif.make_profile("grizzly", old, self.FILENAME, bad)

    def test_rejects_device_mismatch(self):
        old = {"name": "Pixel 11 Pro (grizzly)", "MODEL": "Pixel 11 Pro",
               "DEVICE": "grizzly", "DEVICE_INITIAL_SDK_INT": "37"}
        bad = self.metadata()
        bad["pre-device"] = "panther"
        with self.assertRaisesRegex(ValueError, "Device mismatch"):
            pif.make_profile("grizzly", old, self.FILENAME, bad)

    def test_discover_all_23_models(self):
        devices = json.loads(pif.CATALOG.read_text())["devices"]
        self.assertEqual(len(devices), 23)
        names = "\n".join(
            f'<a href="https://dl.google.com/developers/android/cinnamonbun/images/ota/'
            f'{item["DEVICE"]}_beta-ota-dp11.261109.008.a1-12345678.zip">Download</a>'
            for item in devices
        )
        with patch.object(pif, "request", return_value=(names.encode(), None)):
            found = pif.official_images()
        self.assertEqual(set(found), {item["DEVICE"] for item in devices})
        self.assertIn("grizzly", found)
        self.assertEqual(found["grizzly"].split("/")[-1],
                         "grizzly_beta-ota-dp11.261109.008.a1-12345678.zip")

    def test_catalog_refuses_older_google_build(self):
        original = json.loads(pif.CATALOG.read_text())
        model = self.metadata()

        def fake_meta(filename):
            code = filename.split("_beta")[0]
            model_copy = dict(model)
            model_copy["post-build"] = (
                f"google/{code}_beta/{code}:17/DP11.261109.008.A1/"
                "10000000:user/release-keys"
            )
            model_copy["post-build-incremental"] = "10000000"
            model_copy["pre-device"] = code
            return model_copy

        found = {
            item["DEVICE"]: f"{item['DEVICE']}_beta-ota-dp11.261109.008.a1-12345678.zip"
            for item in original["devices"]
        }
        with patch.object(pif, "official_images", return_value=found), \
             patch.object(pif, "read_ota_metadata", side_effect=fake_meta):
            with self.assertRaisesRegex(ValueError, "downgrade"):
                pif.build_catalog()


if __name__ == "__main__":
    unittest.main()
