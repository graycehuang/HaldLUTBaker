**English** · [中文](README.zh-CN.md)

# Hald LUT Baker

Turn Lightroom Classic develop presets into `.cube` 3D LUTs — in bulk, unattended.

Point it at a catalog, and for every develop preset Lightroom knows about it produces
one `.cube` file you can load into DaVinci Resolve, Premiere, Final Cut, OBS, RapidRAW,
darktable, or anything else that eats 3D LUTs.

| Lightroom Classic — built-in preset `LN06` | Photomator — the same preset, converted to `LN06.cube` |
|---|---|
| ![Lightroom Classic with preset LN06 applied](images/lr-LN06.jpg) | ![Photomator with the converted LN06 LUT applied](images/photomator-LN06.jpg) |

**A comparable look.** The LUT carries the preset into software
that has never heard of Lightroom presets — but each app develops the raw file its own way
*before* the LUT is applied, so expect a close match rather than an exact one. See
[What it cannot do](#what-it-cannot-do).

> No updates planned — fork it freely.

---

## Why it works this way

A preset is a list of slider values, not a colour transform, and Adobe's pipeline is
closed — so there's no formula that turns one into LUT data. This tool makes Lightroom do
the work instead:

1. Start from an *identity Hald CLUT* — an image whose pixels are every colour in a
   64×64×64 grid, in a known order.
2. Apply the preset to it in Lightroom, and export.
3. Read the pixels back. Each one now holds what the preset did to that colour. That's a
   3D LUT.

Because Lightroom does the rendering, the result follows Lightroom closely — within the
limits below.

---

## What it cannot do

A 3D LUT maps colour to colour. It knows nothing about *where* a pixel is or what's in the
picture, so anything position- or content-dependent can't be baked:

| Preset feature | Result |
|---|---|
| Grain | **Ruins the LUT** — randomises grid cells. Delete these. |
| Vignette | Not baked — position-dependent. |
| Clarity, Dehaze, Texture, Sharpening, Noise Reduction | Not baked — radius-based. |
| Masks, gradients, radial filters, AI selections | Not baked — local. |
| Auto Tone, Auto WB, Adaptive/AI presets | **Garbage, and they stall the batch** — they analyse the image, and a colour grid is not a photo. Skipped by default; see Troubleshooting. |
| Lens/geometry corrections | Not baked. |

Everything else bakes faithfully: exposure, contrast, tone curve, white balance, HSL,
colour grading, split toning, B&W mixes, calibration.

One more limit: the LUT reproduces the preset *as applied to a rendered sRGB image*, not
to a raw file — Lightroom's raw pipeline tone-maps in a different order, so the same
preset on a RAF/CR3 will be close but not identical. For video or already-developed
JPEG/TIFF stills, this is what you want.

---

## Requirements

| | |
|---|---|
| **Lightroom Classic** | Any version with the Lua SDK (6 and up). The cloud "Lightroom" app will **not** work — it has no plugin SDK. |
| **Python 3** | 3.7+. macOS ships one at `/usr/bin/python3`. |
| **numpy** | `python3 -m pip install --user numpy` |
| **ffmpeg** | Used for 16-bit TIFF I/O. macOS: `brew install ffmpeg`. Found automatically on `PATH`; otherwise pass `--ffmpeg /path/to/ffmpeg` or set `HALD_FFMPEG`. |

No other Python packages. Pillow is deliberately *not* used — it cannot handle 16-bit RGB.

---

## Where the files go

Everything lives in one working folder, `~/Downloads/HaldBake/` by default. That path is
relative to your home directory, so it resolves correctly for every user on macOS and
Windows without editing anything.

To put it somewhere else — an external drive, a scratch disk — change it in **two**
places, and keep them identical:

1. `WORK_DIR` at the top of `HaldBake.lrplugin/HaldBake.lua`
2. The Python scripts: either set `HALD_DIR`, or pass paths explicitly

```bash
export HALD_DIR=/Volumes/Scratch/HaldBake
python3 make_hald.py
python3 hald2cube.py
```

Both scripts also honour `-i` / `-o`, which override everything else.

The plugin reads `HALD_DIR` too, but don't rely on it: on macOS a Lightroom launched from
the Dock or Finder never sees variables set in your shell. Editing `WORK_DIR` in the Lua
is the reliable way.

---

## Install

**1. The scripts** — put `make_hald.py` and `hald2cube.py` anywhere. This guide assumes
`~/Documents/LR-PresetToCube/`.

**2. The plugin** — copy the whole `HaldBake.lrplugin` folder into Lightroom's auto-load
directory:

- **macOS** — `~/Library/Application Support/Adobe/Lightroom/Modules/`
- **Windows** — `%APPDATA%\Adobe\Lightroom\Modules\`

Create `Modules` if it isn't there. Then **restart Lightroom Classic** — plugins are only
scanned at launch.

Check File → Plug-in Manager: "Hald LUT Baker" should be listed and green. If you'd
rather not use the Modules folder, click **Add** there and select the
`HaldBake.lrplugin` folder directly.

---

## Use

### Step 1 — get your presets into Lightroom Classic

Develop presets live outside the catalog, in:

- **macOS** — `~/Library/Application Support/Adobe/CameraRaw/Settings/`
- **Windows** — `%APPDATA%\Adobe\CameraRaw\Settings\`

One subfolder per preset group. Drop `.xmp` presets in there (or import them through
Lightroom's Presets panel), then restart. Confirm they appear in Develop → Presets.

### Step 2 — put the identity Hald in place

A prebuilt one is included. Copy it to where the plugin looks for it:

```bash
mkdir -p ~/Downloads/HaldBake
cp identity.tif ~/Downloads/HaldBake/
```

On Windows, copy `identity.tif` into `%USERPROFILE%\Downloads\HaldBake\`.

That file is 512×512, 16-bit, a 64³ grid — the right choice unless you have a specific
reason to want otherwise. To build a different grid size instead:

```bash
python3 make_hald.py -n 36
```

which writes straight to `~/Downloads/HaldBake/identity.tif`. See the grid size table
below. `-o` changes the output path, but the plugin expects the default.

### Step 3 — make a throwaway catalog

File → New Catalog, name it something like `HaldBake`.

**Do not skip this.** The plugin imports one photo per preset and the Lightroom SDK has
no remove-from-catalog call, so a real catalog would end up with hundreds of junk photos.
More importantly, **re-running in a catalog that already holds the imported Halds causes
presets to stack on top of each other** and silently corrupts the LUTs. One fresh catalog
per run.

### Step 4 — bake

File → Plug-in Extras → **Bake develop presets to Hald images**
(also under Library → Plug-in Extras when you're in the Library module).

It reports how many presets are selected and how many are skipped, then offers:

- **First 3 only** — smoke test. Always do this first.
- **Convert all** — the real run.

Output lands in `~/Downloads/HaldBake/out/`, one subfolder per preset group, mirroring
what you see in Lightroom's Presets panel:

```
out/
    #WL - 1 - Landscape/
        Aerial 1 - Skies Above.tif
        Landscape 5 - Kodak.tif
    VSCO/
        S - Kodak Portra 400.tif
```

Figure a few seconds per preset.

### Choosing which groups to convert

**Expect far more presets than you installed.** Lightroom lists its own stock groups
alongside yours — `Portraits:`, `Style:`, `Subject:`, `Seasons:`, `Auto+`, `Video:` and the
legacy ones, well over 300 presets. The unconvertible ones (adaptive/AI, grain, sharpening,
vignetting, optics) are filtered out by default; the rest convert fine and are left in.

To pick exactly what you want — no code editing:

1. Run the plugin and hit **Cancel**. It has already written
   `~/Downloads/HaldBake/groups.txt`.
2. Open that file. Every group is one line: marker, preset count, name.
   ```
   bake   72  VSCO
   skip    9  Adaptive: Sky
   bake   13  Creative
   ```
3. Change `bake` to `skip` on anything you don't want. Save.
4. Run the plugin again. The dialog will confirm it's reading your choices from
   `groups.txt`.

Delete `groups.txt` to go back to the plugin's defaults. Any group that shows up later and
isn't listed in the file falls back to those defaults too.

### Step 5 — convert to .cube

```bash
python3 hald2cube.py
```

Reads `~/Downloads/HaldBake/out/`, writes `~/Downloads/HaldBake/cube/`. The group
subfolders are mirrored, so you get `cube/<group>/<preset>.cube`. It recurses, so a flat
folder of TIFFs works too. Override the paths with `-i` and `-o`.

### Step 6 — clean up

Delete `~/Downloads/HaldBake/in/` (one Hald copy per preset — it adds up) and the
throwaway catalog.

---

## Check that it actually worked

Two tests, both worth doing once.

**Identity round-trip** — proves the tooling is sane, no Lightroom involved:

```bash
mkdir -p /tmp/haldcheck/in
cp ~/Downloads/HaldBake/identity.tif "/tmp/haldcheck/in/IDENTITY.tif"
python3 hald2cube.py -i /tmp/haldcheck/in -o /tmp/haldcheck/out
```

The first data row of `/tmp/haldcheck/out/IDENTITY.cube` must be `0.000000 0.000000
0.000000`, and the row count must equal grid³ (262,144 for 64³).

**Neutral-preset control** — proves *Lightroom's* side is neutral. If your preset packs
include a "Clear All" / "Reset" preset that applies nothing, its baked LUT should come
out as a near-identity. If it doesn't, Lightroom is adding a baseline render of its own
(usually a colour-space mismatch on import) and every LUT carries that shift.

Then the real test: apply one `.cube` to a photo in your grading tool and compare against
the same photo with that preset in Lightroom. Expect a close match — not pixel equality,
since the two apps render the raw file differently before the LUT even comes in.

---

## Grid size

Hald images must be square, so the grid must be a perfect square: 25, 36, 49, 64, 81 …

| Grid | Hald image | Rows per `.cube` | Size per LUT |
|---|---|---|---|
| 25³ | 125×125 | 15,625 | ~0.4 MB |
| 36³ | 216×216 | 46,656 | ~1.2 MB |
| **64³ (default)** | 512×512 | 262,144 | ~6.7 MB |
| 144³ | 1728×1728 | 2,985,984 | ~80 MB |

**64 is the practical maximum.** Above it you start meeting software that rejects or
chokes on the LUT — 33 and 65 are the sizes most grading tools are actually tested
against. Below it you trade away accuracy on presets with sharp hue transitions
(orange-and-teal looks, film emulations). The difference between 36³ and 64³ is invisible
on smooth tonal looks.

---

## Troubleshooting

**The batch stops on an "AI Updates Recommended" dialog.**
Lightroom lists your installed presets *and its own built-in groups*, including the
adaptive/AI ones (`Adaptive: Subject`, `Adaptive: Sky`, `Adaptive: Portrait`). When one of
those is applied, Lightroom wants to update its AI model version before exporting — and
it asks once per photo, so a long run turns into a wall of dialogs right at the end.

These presets are unbakeable regardless: they analyse image content, and a colour grid has
no subject or sky. **`HaldBake.lua` skips them by default** via `SKIP_GROUPS`.

If a dialog appears anyway, click **Cancel** (not Export — with "Update affected photos"
ticked it runs AI subject detection on a colour grid, slowly, for nothing), then stop the
run with the **X** on the progress bar in the top-left identity plate. Anything already in
`out/` is finished and fine.

To control exactly what gets converted, edit the `bake`/`skip` markers in
`~/Downloads/HaldBake/groups.txt` — see "Choosing which groups to convert" above.

**Plugin is green in Plug-in Manager but the menu item is missing.**
Look under **File → Plug-in Extras**, not Library. The `Library` menu only exists while
you're in the Library module — in Develop the menu bar shows `Develop` instead. The
plugin registers in both places for this reason.

**"Baked 0 of 3".**
The export ran but no rendition came back. In `HaldBake.lua`, swap
`session:doExportOnCurrentTask()` for `session:doExportOnNewTask()`.

**"Missing identity Hald".**
Run `make_hald.py` first. The plugin looks for exactly
`~/Downloads/HaldBake/identity.tif`.

**"No develop presets found in this catalog."**
Presets aren't installed where Lightroom looks — see Step 1 — or Lightroom wasn't
restarted after you added them.

**Every LUT looks the same, or looks like several presets at once.**
Preset stacking: you re-ran in a catalog that already had the Hald photos. New catalog,
and delete `~/Downloads/HaldBake/in/` first.

**LUTs show banding.**
The export went out at 8-bit. The plugin requests 16-bit explicitly, so this means a
`LR_export_bitDepth` mismatch with your Lightroom version — check the export settings
block in `HaldBake.lua`.

**`ffmpeg not found`.**
`brew install ffmpeg`, or pass `--ffmpeg /path/to/ffmpeg`, or export `HALD_FFMPEG`.

---

## Files

```
identity.tif                 prebuilt 64^3 identity Hald, ready to use
make_hald.py                 build an identity Hald at another grid size
hald2cube.py                 baked Hald images -> .cube LUTs
HaldBake.lrplugin/
    Info.lua                 plugin manifest, menu registration
    HaldBake.lua             enumerate presets, import, apply, export
```

Working directory, all under `~/Downloads/HaldBake/`:

```
identity.tif                 the identity Hald (copied or generated)
groups.txt                   editable bake/skip list of every preset group found
in/                          one copy per preset, imported into Lightroom
out/                         baked TIFFs, one subfolder per preset group
cube/                        final .cube LUTs, same subfolders
```

---

## License

MIT — see [LICENSE](LICENSE). Do what you like with it.
