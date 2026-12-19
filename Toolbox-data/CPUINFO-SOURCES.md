# CPU information: sources, validation and coverage

Updated: 2026-12-19

## Meaning of this catalog
- `cpuinfo` contains captured **device-specific** `/proc/cpuinfo` text. It is a reference from that handset/board and kernel, not a universally accurate /proc/cpuinfo profile for all devices with the same SoC.
- `cpuinfo: null` means no trustworthy full capture has been collected. The app must not apply the record as a profile.
- `cpuinfo_status: "third_party_device_dump"` means imported real-world data. The `source` URL and `device_reference` field provide per-profile provenance.
- CPU core indexing is checked for uniqueness and contiguous 0..N-1 enumeration. Captures with clearly incomplete core listings are rejected.
- Any original `Serial` field is stripped to avoid publishing unique hardware identifiers. The OS/kernel-dependent fields must be verified for a target build.
- GPU renderers are independent of CPU dumps; do not infer `GL_RENDERER` from SoC names or synthesize unverified strings.

## Sources
1. [pytorch/cpuinfo](https://github.com/pytorch/cpuinfo/tree/main/test/cpuinfo) — captured test devices. The source repository contains a BSD-2-Clause LICENSE. Original wording is reproduced at `CPUINFO-THIRD-PARTY-LICENSE.txt`.
2. [hrw/arm-socs-table](https://github.com/hrw/arm-socs-table/tree/main/cpuinfo-data) — contributor-submitted SoC `/proc/cpuinfo` captures for phones, SBCs and other ARM systems. The repository's LICENSE states GPLv2 for scripts and MIT for its `data/` directory, but does not explicitly name the `cpuinfo-data/` directory. For reuse of those submissions, consult the source and individual contributors; this file does not assert that the MIT license covers `cpuinfo-data/`.

All external captures have an individual source URL in their JSON entry; no generated or guessed per-core MIDR/features are used to fill missing records.

## Status
- 404 SoC entries in `cpu.json`.
- 107 entries contain `cpuinfo`: 11 pre-existing entries plus 31 imported from pytorch/cpuinfo and 65 imported from hrw/arm-socs-table.
- 297 remain metadata-only. They should appear in any SoC inventory, but not as selectable ready-to-apply CPUinfo presets.
- `gpu.json` is unmodified by this CPU capture expansion.
