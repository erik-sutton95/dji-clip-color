# DJI Clip Color

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![CI](https://github.com/erik-sutton95/dji-clip-color/actions/workflows/test.yml/badge.svg)](https://github.com/erik-sutton95/dji-clip-color/actions/workflows/test.yml)

![Before and after: D-Log2, D-Log, D-Log M, and HLG clip colors in the Media Pool](docs/screenshots/banner.png)

Banner by [u/NefariousnessJaded87](https://www.reddit.com/user/NefariousnessJaded87/).

**Show D-Log vs D-Log2 on DJI clips in DaVinci Resolve.**

Resolve reads DJI takes as Rec.709 even when you shot log. The camera hides the
real profile in a Keys field (`com.dji.camera.ColorGammaSxS` /
`DjiCameraColorGammaSxS`) that Resolve never maps.

Select clips → run the script → the Media Pool shows **D-Log2**, **D-Log**,
**D-Log M**, **HLG**, or **Rec.709**. Log clips also get a clip color. When the file includes a camera model, the
script imports it into Resolve’s **Camera Type** metadata field.

![Clip color legend](docs/clip-colors.svg)

| Shot color | Clip color |
| --- | --- |
| D-Log2 | Orange |
| D-Log | Navy |
| D-Log M | Pink |
| Rec.2100 HLG | Teal |
| Rec.709 | metadata only |

Orange vs navy so a mixed bin is obvious at thumbnail size.

![Media Pool list with Color Space Notes](docs/screenshots/04-pool.png)

## Install

**Mac** (double-click `install.command` after unzipping, or):

```bash
curl -fsSL https://raw.githubusercontent.com/erik-sutton95/dji-clip-color/main/install.sh | bash
```

**Windows** (double-click `install.bat` after unzipping, or PowerShell):

```powershell
irm https://raw.githubusercontent.com/erik-sutton95/dji-clip-color/main/install.ps1 | iex
```

Restart Resolve if it is already open.

**Windows:** Resolve will not list this script until **64-bit Python 3** is
installed (python.org, add to PATH). If **Workspace → Scripts** is empty after
a restart, see
[Troubleshooting](docs/user-guide.md#troubleshooting).

Step-by-step, skipped-clip table, and uninstall: **[user guide](docs/user-guide.md)**.

## Use

1. Import **original** MP4 / MOV takes (not `.LRF` / `.XRF` / `.LRV` proxies).
2. Select them in the Media Pool.
3. **Workspace → Scripts → DJI Clip Color**.
4. Show the **D-Log / D-Log2** text in the list: Media Pool **list view** →
   Customize Columns → search **`notes`** or **`keyword`** (not `dji`) → add
   **Color Space Notes** or **Keywords** → Save. There is no DJI Color column.
   Clip color (orange / navy) shows without this. Full clicks:
   [user guide](docs/user-guide.md#show-d-log--d-log2-in-the-media-pool-list).

To see the source camera beside the color profile, add **Camera Type** in
Customize Columns (search `camera`). This helps you choose a camera-specific
D-Log M IDT; the script does not choose or apply a DCTL.

**Osmo Pocket 3:** the camera does **not** write that Keys field, even on
original `.MP4` takes (D-Log M, Rec.709, HLG). Color tagging is skipped
(`no ColorGammaSxS`), but camera metadata is imported if present. Pocket 4 / 4P originals do write it. Rec.709 never
gets a clip color — only Color Space Notes — so a 4P Rec.709 stamp can
still look empty if that column is off.

**Osmo Nano, Osmo 360, Osmo Action 6:** these cameras do not write that Keys
field either, but they record the shot color as `ColorMode` in the stream
metadata of their DJI metadata track (`djmd`). When `ColorGammaSxS` is missing,
the script reads that instead (D-Log M = 19; Normal = the message without its
value, tagged Rec.709) and takes the camera model from the same track or the
`©too` encoder atom. Only the `dvtm_ow001` (Nano), `dvtm_oq101` (360) and
`dvtm_ac206` (Action 6) schemas are read; other models use that field for
something else. Resolve does not import Osmo 360 `.OSV` files, so for those the
probe below is the only way to read the profile.

## Input Color Space / Gamma

The script sets **Input Color Space** (and Input Gamma where Resolve has one)
on every selected clip to the matching DJI option. That is what Resolve Color
Managed needs. A **node-based** workflow (CST on the first node) does not need
those clip tags — you already define the space in the node tree.

Resolve only accepts those clip writes while Color Science is Color Managed, so
the script may briefly switch Color Science and **Use separate color space and
gamma**, then **restores your project Color Management**. Clip colors, Color
Space Notes, and grades stay. If a setting still looks off, put it back in
**File → Project Settings → Color Management**.

| Shot color | Input Color Space | Input Gamma |
| --- | --- | --- |
| D-Log | DJI D-Gamut | DJI D-Log |
| Rec.2100 HLG | Rec.2020 | Rec.2100 HLG |
| Rec.709 | Rec.709 | Rec.709 |
| D-Log M | Rec.709 | Rec.709 |
| D-Log2 (Resolve **21.1+**) | DJI D-Gamut2 | DJI D-Log2 |
| D-Log2 (Resolve 21.0 and older) | Same as Timeline | — |

**Resolve 21.1** added official **DJI D-Gamut2** / **DJI D-Log2** CSTs. The
script uses those from 21.1 on. Older Resolve has no D-Log2 profile — D-Log2
stays **Same as Timeline**, not DJI D-Log (tagging D-Gamut still shows as
D-Log). **D-Log M** still has no official profile (no white paper); it is
tagged Rec.709. Use a LUT or a CST for D-Log M.

## Probe a file

```bash
python3 dji_clip_color.py clip.MP4
```

The probe prints the color profile and camera model, or states which metadata
is missing, then where the profile came from (`ColorGammaSxS` or
`djmd ColorMode N`). Camera models are read directly from DJI `©mdl` UserData and
`com.dji.camera.CameraModel` / `com.apple.quicktime.model` Keys metadata in the file’s last 2 MiB. No
MediaInfo or ExifTool installation is required. Missing camera metadata leaves
any existing Camera Type unchanged; present metadata replaces it.

## Contributing

PRs welcome. Tests: `python3 -m unittest discover -s tests -v`. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

Copyright 2026 Erik Sutton. Licensed under the
[Apache License 2.0](LICENSE).

Parser ported from
[OpenPocketCine](https://github.com/erik-sutton95/OpenPocketCine) `ClipColorProfile`
(Apache-2.0).

If this saved you a bin-sort, [buy me a coffee](https://buymeacoffee.com/eriksutton) — optional, helps keep the lights on.
