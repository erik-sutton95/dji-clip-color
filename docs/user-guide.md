# DJI Clip Color — user guide

DaVinci Resolve does not show whether a DJI take is Rec.709, D-Log, or D-Log2.
The camera writes Rec.709 into the standard color box even when you shot log.
The real profile lives in a DJI Keys field Resolve never maps.

This script reads that field and stamps it onto the clips you select. It also
imports the source camera model into **Camera Type** when present.

## Install

### Mac

**Double-click:** download the repo ZIP (GitHub → Code → Download ZIP), unzip,
then double-click `install.command`. macOS may ask you to allow it: right-click
the file → Open → Open.

**Terminal, no download:**

```bash
curl -fsSL https://raw.githubusercontent.com/erik-sutton95/dji-clip-color/main/install.sh | bash
```

The installer copies `DJI Clip Color.py` into Resolve’s Utility scripts folder
and reveals it in Finder.

### Windows

**Double-click:** unzip the repo and double-click `install.bat`. If SmartScreen
warns, choose More info → Run anyway.

**PowerShell, no download:**

```powershell
irm https://raw.githubusercontent.com/erik-sutton95/dji-clip-color/main/install.ps1 | iex
```

The installer copies the script into:

`%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\`

and opens that folder in Explorer.

Restart Resolve if it was already running. The menu item only appears after a
restart.

Windows also needs a **64-bit Python 3** install or Resolve will not list `.py`
scripts at all. See [Troubleshooting](#troubleshooting).

## First run

1. Import the **original** camera files (`.MP4` / `.MOV` from `DCIM`).
   Do not use the phone proxy (`.LRF` / `.XRF` / `.LRV`) — those are Rec.709
   even when the original is log.
2. In the **Media Pool**, select the clips.
3. **Workspace → Scripts → DJI Clip Color**.

   ![Workspace Scripts menu](screenshots/02-scripts.png)
4. Show the **D-Log / D-Log2** text next to clip colors (see below).

A short report lists how many clips were D-Log2, D-Log, HLG, or Rec.709, and
any skips.

**Osmo Pocket 3** originals do not include the Keys field this script reads.
Color tagging skips with `no ColorGammaSxS` even when you shot D-Log M, Rec.709,
or HLG. Camera metadata can still be imported when present. Pocket 4 / 4P originals do write it. Rec.709 never gets a clip color
(notes only), so a successful Rec.709 stamp can still look like nothing if
Color Space Notes is hidden.

**Osmo Nano, Osmo 360 and Osmo Action 6** originals do not include it either.
For them the script falls back to `ColorMode` in the DJI metadata track
(`djmd`), so D-Log M and Rec.709 are still stamped. Resolve cannot import
Osmo 360 `.OSV` files: probe those from a terminal instead.

## Show D-Log / D-Log2 in the Media Pool list

Clip color (orange / navy) is enough to spot log at a glance. For the actual
words **D-Log** and **D-Log2** in a column, use a **built-in** field. There is
no **DJI Color** entry in Customize Columns — searching `dji` will stay empty.

The script writes the label to **Color Space Notes** and **Keywords**.

1. In the Media Pool, switch to **list view** (the list icon, not thumbnails).
2. Open **Customize Columns**:
   - click the column-layout control above the list, or
   - right-click any column header (Clip Name, File Path, …).
3. In the search box at the top, type **`notes`** or **`keyword`** — not `dji`.
4. From **Column Fields**, add:
   - **Color Space Notes** (best: it is only this label), or
   - **Keywords** (same text, appended to any keywords you already had).
5. Click **Save**.

   ![Customize Columns](screenshots/03-columns.png)

Run the script **before** you expect text in the column. Empty cells mean those
clips have not been stamped yet. Select them and run **Workspace → Scripts →
DJI Clip Color** again.

You can also add **Input Color Space** and **Input Gamma** the same way
(search `input`) if you want the RCM fields in the list.

## Show the source camera

In Media Pool list view, open **Customize Columns**, search `camera`, add
**Camera Type**, and Save. Run the script on the selected original clips.
The model can help you choose the correct camera-specific D-Log M IDT; the
script does not select or apply a DCTL.

The script reads DJI `©mdl` UserData and `com.apple.quicktime.model` Keys
metadata from the last 2 MiB of the source file without external tools. It
copies the model as recorded, without guessing a marketing name. Present
metadata replaces Camera Type; missing or empty metadata leaves it unchanged.
Models stored elsewhere in a file are not currently supported.

Camera import works even when ColorGammaSxS is missing or unrecognized. Those
clips are reported as **camera metadata only**, with no color or input-transform
changes. The report lists imported models and any refused metadata writes.

## Clip colors

![Clip color legend](clip-colors.svg)

![Bin and timeline clip colors](screenshots/06-colors.png)

| Shot color | Clip color | Why |
| --- | --- | --- |
| D-Log2 | **Orange** | Warm tag — easy to spot in a mixed bin |
| D-Log | **Navy** | Cool tag, opposite of orange |
| D-Log M | **Pink** | Action / Nano family |
| Rec.2100 HLG | **Teal** | HDR |
| Rec.709 | none | Tagged in **DJI Color** only, so a color you already set is left alone |

Orange vs navy is deliberate. Yellow next to orange was too close to read at
thumbnail size.

## If a clip is skipped

| Message | What to do |
| --- | --- |
| proxy sidecar | Import the original `.MP4` / `.MOV`, not the LRF/XRF |
| file not found | Relink the media; the script reads the file on disk |
| no ColorGammaSxS, no djmd ColorMode | The file has no `com.dji.camera.ColorGammaSxS` Keys field and no ColorMode the script can read in a `djmd` track. Use the camera original, not a Mimo “share” export. **Osmo Pocket 3** originals never write this field (D-Log M / Rec.709 / HLG included) — Pocket 4 / 4P do. Probe with `python3 dji_clip_color.py clip.MP4`. |
| Select clips… | Highlight clips in the Media Pool, then run the script again |

## Input Color Space / Gamma

The script sets each clip’s Input Color Space and Input Gamma (same as
right-click → Input Color Space in the Media Pool). That is for **Resolve
Color Managed** projects.

A **node-based** color-management workflow (CST on the first node of every
clip) does not need those clip tags. You can still run the script for clip
color and Color Space Notes.

Resolve only accepts clip Input Color Space writes while Color Science is
Color Managed. The script may briefly switch to Color Managed and turn on
**Use separate color space and gamma** (needed so D-Log gamma sticks), then
**restores project Color Management** — Color Science, the separate checkbox,
timeline/output color space, and Automatic color management. Clip labels stay.

| Shot color | Input Color Space | Input Gamma |
| --- | --- | --- |
| D-Log | DJI D-Gamut | DJI D-Log |
| Rec.2100 HLG | Rec.2020 | Rec.2100 HLG |
| Rec.709 | Rec.709 | Rec.709 |
| D-Log M | Rec.709 | Rec.709 |
| D-Log2 (Resolve **21.1+**) | DJI D-Gamut2 | DJI D-Log2 |
| D-Log2 (Resolve 21.0 and older) | Same as Timeline | — |

**D-Log2:** Resolve **21.1** added official **DJI D-Gamut2** / **DJI D-Log2**.
The script tags those from 21.1 on. Older Resolve has no D-Log2 CST — D-Log2
is **Same as Timeline**, not DJI D-Log and not DJI D-Gamut (that IDT still
prints as `DJI D-Gamut/D-Log`). Re-run the script after upgrading to 21.1 so
older D-Log2 clips pick up the new IDT.

**D-Log M** still has no official profile (DJI has not published a white
paper). It is tagged Rec.709. Use a LUT or a CST on the first node.

On Resolve 18 and older there is no custom-column API, so the DJI Color value
is written to **Keywords** instead.

## Troubleshooting

### Workspace → Scripts does not show DJI Clip Color (Windows)

The file can be in the right folder and still not appear. Resolve **hides `.py`
scripts** unless it can start Python 3.

1. **Workspace → Console**, then click **Py3** at the top.
2. If it says Python is not installed / not found, install **64-bit Python 3.10
   or 3.12** from [python.org](https://www.python.org/downloads/) — not the
   Microsoft Store. Tick **Add python.exe to PATH**.
3. Fully quit Resolve (system tray too) and reopen.
4. Confirm the file is named exactly `DJI Clip Color.py` in:

   `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\`

   Not `DJI Clip Color.py.txt` (Notepad does that if extensions are hidden).
5. It should be **Workspace → Scripts → DJI Clip Color** (sometimes under a
   Utility submenu). You do **not** need Studio or “External scripting = Local”
   for this — that setting is only for scripts run from outside Resolve.
6. Still missing? Copy the same file to the all-users folder and restart:

   `%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Fusion\Scripts\Utility\`

A Windows username **with spaces** can also stop Fusion from scanning Scripts.

### Script does nothing / no ColorGammaSxS

The popup should say **Skipped** and why.

**Osmo Pocket 3** (and some share exports) never write
`com.dji.camera.ColorGammaSxS`. The script cannot invent D-Log M / HLG / Rec.709
from those files. Pocket 4 / 4P camera originals do write the field.

Confirm with:

```bash
python3 dji_clip_color.py clip.MP4
```

`no ColorGammaSxS` means the tag is not in the file. Rec.709 that *does* stamp
still has no clip color — turn on **Color Space Notes**.

### No Color Space Notes column

There is no **DJI Color** field in Customize Columns. Search **`color space`**
or **`notes`**, enable **Color Space Notes**. See
[Show D-Log / D-Log2 in the Media Pool list](#show-d-log--d-log2-in-the-media-pool-list).

### Project Color Management looks different after the script

The script restores project Color Management after tagging clips. If a setting
still looks off, open **File → Project Settings → Color Management** and put
it back. Clip colors, Color Space Notes, and grades stay.

### Input Gamma stays Rec.709 on D-Log

Re-run the script on those clips. Resolve only accepts D-Log gamma if the script
writes `DJI D-Gamut/D-Log` then turns on separate color space and gamma.

### Resolve uses a huge amount of RAM when the script runs

The script is tiny. It briefly switches the project to Color Managed so Input
Color Space writes stick, which can make Resolve rebuild color for the whole
timeline. Save first. If macOS pauses Resolve, force-quit and reopen.

## Uninstall

Mac / Linux: `./uninstall.sh`

Windows: double-click `uninstall.bat`

## Probe a file without Resolve

```bash
python3 dji_clip_color.py "/path/to/clip.MP4"
```

```
clip.MP4    D-Log2    Osmo Pocket 4    ColorGammaSxS
DJI_0003_D.MP4    D-Log M    DJI Osmo Nano    djmd ColorMode 19
```

The second column is the same tag ExifTool prints as
`Keys:DjiCameraColorGammaSxS`, or the profile read from the `djmd` track. The
third is the camera model, or `no camera model` when unavailable. The fourth
says where the profile came from.

---

If this saved you a bin-sort, [buy me a coffee](https://buymeacoffee.com/eriksutton) — optional, helps keep the lights on.
