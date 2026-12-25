# Kaorios Toolbox

Starting with **version 2.0.4+**, Kousei is no longer involved in the development or decision-making of Kaorios Toolbox.

📢 [**Original announcement**](https://t.me/KariosToolboxDiscussion/124662)

### Previous Versions

For **version 2.0.4.0 and below**, see the legacy repository:
[Wuang26/Kaorios-Toolbox](https://github.com/Wuang26/Kaorios-Toolbox)

---

## ✨ Features (2.0.6.4)

- ✅ **Play Integrity Fix:** BASIC / DEVICE / STRONG verdict support with PIF fingerprint management, Keybox status/sync, RKP Keybox generation (Android 15+), and Direct Play Integrity API checks.
- 🧩 **Per-App Device & Hardware Spoofing:** Device / Model / CPU-GPU / Hardware spoofing presets (including Google Photos unlimited backup) scoped per app.
- 🙈 **Hide App List (HMA) & Package Visibility:** Per-caller package visibility filtering across `ComputerEngine` and `AppsFilterBase`.
- 🛠️ **Hide Developer Options, ADB & Accessibility:** Surgical `Settings$NameValueCache`, `ContentProvider$Transport`, and `AccessibilityManagerService` hooks.
- 📦 **Installer Source Spoofing & Optional `FLAG_SECURE` Disable:** Clean installer spoofing and opt-in screenshot/screen-recording unlock.
- 🔓 **Standalone FakeGApps (microG) & OTA Payload Dumper:** Opt-in FakeGApps patch option (never run automatically) and built-in `payload.bin` partition extractor.
- 🎨 **Dual UI Builds:** **Standard** (Material / OxygenOS style) and **MIUIX** (HyperOS glass UI).
- 🧱 **4-ABI Native Support:** `libkaoripif.so` built for `arm64-v8a`, `armeabi-v7a`, `x86_64`, and `x86`, backed by the Rust/Blood native core.

---

## 🖼️ Screenshots

### Standard UI (`beta` — `2.0.6.4-g5c025f4`)

<p align="center">
  <a href="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Home.png">
    <img src="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Home.png" alt="Home Screen" width="19%" />
  </a>
  <a href="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Tools.png">
    <img src="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Tools.png" alt="Spoof Screen" width="19%" />
  </a>
  <a href="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/IntegrityFix.png">
    <img src="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/IntegrityFix.png" alt="Integrity Fix Screen" width="19%" />
  </a>
  <a href="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Tweak.png">
    <img src="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Tweak.png" alt="Tweak Screen" width="19%" />
  </a>
  <a href="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Settings.png">
    <img src="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Settings.png" alt="Settings Screen" width="19%" />
  </a>
</p>

### MIUIX UI (`miuix` — `2.0.6.4-g862cb98`)

<p align="center">
  <a href="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Home_MIUIX.png">
    <img src="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Home_MIUIX.png" alt="MIUIX Home Screen" width="32%" />
  </a>
  <a href="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Tools_MIUIX.png">
    <img src="https://raw.githubusercontent.com/hzzmonetvn/Kaorios-Toolbox/main/Toolbox-screenshots/Tools_MIUIX.png" alt="MIUIX Spoof Screen" width="32%" />
  </a>
</p>

<p align="center">
  <a href="https://github.com/hzzmonetvn/Kaorios-Toolbox/tree/main/Toolbox-screenshots">🔍 Browse all screenshots →</a>
</p>

---

## ⬇️ Downloads (`2.0.6.4`)

Download the latest release assets from [**Releases → `2.0.6.4`**](https://github.com/hzzmonetvn/Kaorios-Toolbox/releases/tag/2.0.6.4):

- `classes.dex` — Framework payload DEX (`5c025f4`)
- `KaoriosToolbox-2.0.6.4-g5c025f4.apk` — Standard UI APK (`beta`)
- `KaoriosToolbox-2.0.6.4-miuix-g862cb98.apk` — MIUIX UI APK (`miuix`)
- `libkaoripif-2.0.6.4-all-abis.zip` — Native `libkaoripif.so` for all 4 ABIs (`arm64-v8a`, `armeabi-v7a`, `x86_64`, `x86`)
- `SHA256SUMS.txt` — SHA-256 checksums for all release assets

---

## 🚀 Patching

- **Automated Patcher (Android App & single-binary CLI):** [`hzzmonetvn/Kaorios-Patcher`](https://github.com/hzzmonetvn/Kaorios-Patcher)
- **Manual Smali Patch Guide (2.0.6.4+):** [`docs/guide/manual.md`](docs/guide/manual.md)

---

## 👉 Community & Discussion

- **Channel:** [KaoriosToolbox-Channel](https://t.me/KaoriosToolbox)
- **Discussion Group:** [KaoriosToolbox-Discussion](https://t.me/KariosToolboxDiscussion)

---

## 🙏 Credits

- **Payload Dumper** — [rcmiku](https://github.com/rcmiku/Payload-Dumper-Compose)
- **AOSP Framework** — Android Open Source Project
- **TrickyStore** — Target attestation research
- **resetprop-rs (`kaorihelper`)** — [Enginex0](https://github.com/Enginex0/resetprop-rs)

---

## 📄 License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)** — see the [LICENSE](LICENSE) file for details.
