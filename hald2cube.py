#!/usr/bin/env python3
# Author:  Xiaojing Huang
# Date:    2026-08-05
# Version: 1.0 - 2026-08-05 - Initial release
"""Convert the Hald images baked by HaldBake.lrplugin into .cube 3D LUTs.

Reads 16-bit pixels through ffmpeg, because Pillow cannot handle 16-bit RGB.
A Hald image raster-scans the LUT in the same order .cube expects (red fastest),
so no reordering is needed.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

import numpy as np

CANDIDATES = (
    "/opt/homebrew/bin/ffmpeg",              # macOS, Apple silicon Homebrew
    "/usr/local/bin/ffmpeg",                 # macOS, Intel Homebrew
    "/usr/local/LRTimelapse/ffmpeg",         # bundled with LRTimelapse
    r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
)


def work_dir():
    """Working folder: $HALD_DIR, else ~/Downloads/HaldBake.

    Must match WORK_DIR at the top of HaldBake.lua.
    """
    return os.environ.get("HALD_DIR") or os.path.expanduser("~/Downloads/HaldBake")


def find_ffmpeg(explicit=None):
    """Locate an ffmpeg binary: --ffmpeg, then $HALD_FFMPEG, then PATH, then guesses."""
    for cand in (explicit, os.environ.get("HALD_FFMPEG")):
        if cand:
            if os.path.exists(cand):
                return cand
            sys.exit(f"ffmpeg not found at {cand}")
    found = shutil.which("ffmpeg")
    if found:
        return found
    for cand in CANDIDATES:
        if os.path.exists(cand):
            return cand
    sys.exit("ffmpeg not found. Install it (macOS: brew install ffmpeg) "
             "or point at it with --ffmpeg /path/to/ffmpeg")


def read_rgb48(path, ffmpeg):
    """Return a flat uint16 array of the image's RGB samples."""
    p = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", path,
         "-f", "rawvideo", "-pix_fmt", "rgb48le", "pipe:1"],
        capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype="<u2")


def to_cube(src, in_dir, out_dir, ffmpeg):
    flat = read_rgb48(src, ffmpeg)
    total = flat.size // 3
    n = int(round(total ** (1 / 3)))
    if n ** 3 != total:
        raise ValueError(f"{total} pixels is not a perfect cube -- is this a Hald image?")

    data = flat.reshape(total, 3).astype(np.float64) / 65535.0
    # Mirror the input's folder structure (out/<group>/<preset>.tif) into the output.
    rel = os.path.splitext(os.path.relpath(src, in_dir))[0]
    dst = os.path.join(out_dir, rel + ".cube")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf-8") as f:
        f.write(f'TITLE "{os.path.basename(rel)}"\n')
        f.write(f"LUT_3D_SIZE {n}\n")
        f.write("DOMAIN_MIN 0.0 0.0 0.0\nDOMAIN_MAX 1.0 1.0 1.0\n\n")
        np.savetxt(f, data, fmt="%.6f")
    return dst, n


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-i", "--in-dir", default=None,
                    help="folder of baked Hald TIFFs (default: <HALD_DIR>/out)")
    ap.add_argument("-o", "--out-dir", default=None,
                    help="where to write .cube files (default: <HALD_DIR>/cube)")
    ap.add_argument("--ffmpeg", help="path to the ffmpeg binary")
    a = ap.parse_args()

    in_dir = a.in_dir or os.path.join(work_dir(), "out")
    out_dir = a.out_dir or os.path.join(work_dir(), "cube")

    ffmpeg = find_ffmpeg(a.ffmpeg)
    # Recursive, so it handles both out/<group>/<preset>.tif and a flat folder.
    srcs = sorted(glob.glob(os.path.join(in_dir, "**", "*.tif"), recursive=True))
    if not srcs:
        sys.exit(f"no .tif files in {in_dir}")
    os.makedirs(out_dir, exist_ok=True)

    ok, bad = 0, []
    for src in srcs:
        try:
            dst, n = to_cube(src, in_dir, out_dir, ffmpeg)
            ok += 1
            print(f"[{ok}/{len(srcs)}] {os.path.relpath(dst, out_dir)}  size {n}")
        except Exception as e:
            bad.append(f"{os.path.relpath(src, in_dir)}: {e}")

    print(f"\n{ok} LUTs written to {out_dir}")
    for b in bad:
        print("FAILED", b)


if __name__ == "__main__":
    main()
