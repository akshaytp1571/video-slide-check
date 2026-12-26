#!/usr/bin/env python3
"""slide-check.py — fast automated text-slide detector for finished videos.

A text slide (PPT-style card: dark uniform background + white/orange text)
is near-uniform in colour; an illustrated scene or real footage is not.
The script samples the video every N seconds, measures what fraction of
each frame sits close to that frame's most common colour, and flags any
frame at or above the threshold. Flagged frames are tiled into a contact
sheet for a human to read — the scan takes ~1 minute for a 10-minute
video, versus a full manual frame-by-frame watch.

Usage:
    slide-check.py <video.mp4> [--every 2.0] [--threshold 0.80] [--out DIR]

Output: TSV lines "time  near_modal_frac  FLAG?" on stdout, plus
flagged.png (contact sheet of flagged frames) in --out.

Known exceptions to whitelist by timestamp (not defects):
- a data chart (bars on a dark background can trip the threshold)
- the end card / subscribe card
Everything else flagged is a text slide and fails the review.
"""
import argparse
import math
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw


def extract_frames(video, every, tmpdir):
    os.makedirs(tmpdir, exist_ok=True)
    cmd = [
        "ffmpeg", "-v", "error", "-i", video,
        "-vf", f"fps=1/{every},scale=320:-1",
        os.path.join(tmpdir, "f%04d.png"),
    ]
    subprocess.run(cmd, check=True)
    return sorted(
        os.path.join(tmpdir, f)
        for f in os.listdir(tmpdir)
        if f.endswith(".png")
    )


def near_modal_fraction(path):
    """Fraction of pixels within RGB distance 18 of the frame's modal colour."""
    im = Image.open(path).convert("RGB").resize((160, 90))
    px = list(im.getdata())
    counts = {}
    for p in px:
        # quantise to 16-step buckets so near-identical background shades group
        key = (p[0] // 16, p[1] // 16, p[2] // 16)
        counts[key] = counts.get(key, 0) + 1
    modal_bucket = max(counts, key=counts.get)
    modal = (
        modal_bucket[0] * 16 + 8,
        modal_bucket[1] * 16 + 8,
        modal_bucket[2] * 16 + 8,
    )
    near = 0
    for p in px:
        d = math.sqrt(
            (p[0] - modal[0]) ** 2
            + (p[1] - modal[1]) ** 2
            + (p[2] - modal[2]) ** 2
        )
        if d <= 18:
            near += 1
    return near / len(px)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--every", type=float, default=2.0)
    ap.add_argument("--threshold", type=float, default=0.80)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    outdir = args.out or tempfile.mkdtemp(prefix="slidecheck-")
    os.makedirs(outdir, exist_ok=True)
    frames_dir = os.path.join(outdir, "frames")
    frames = extract_frames(args.video, args.every, frames_dir)

    flagged = []  # (time, frac, path)
    print("time\tnear_modal\tflag")
    for i, path in enumerate(frames):
        t = i * args.every
        frac = near_modal_fraction(path)
        is_flag = frac >= args.threshold
        print(f"{t:7.1f}\t{frac:.2f}\t{'SLIDE' if is_flag else ''}")
        if is_flag:
            flagged.append((t, frac, path))

    print(f"\n{len(flagged)} slide-like frames out of {len(frames)} sampled "
          f"(every {args.every}s, threshold {args.threshold})")
    if flagged:
        # contact sheet: 4 columns, labelled with timestamps
        cols = 4
        thumb_w, thumb_h = 320, 180
        label_h = 22
        rows = math.ceil(len(flagged) / cols)
        sheet = Image.new(
            "RGB",
            (cols * thumb_w, rows * (thumb_h + label_h)),
            (255, 255, 255),
        )
        draw = ImageDraw.Draw(sheet)
        for idx, (t, frac, path) in enumerate(flagged):
            im = Image.open(path).convert("RGB").resize((thumb_w, thumb_h))
            x = (idx % cols) * thumb_w
            y = (idx // cols) * (thumb_h + label_h)
            sheet.paste(im, (x, y))
            draw.text((x + 4, y + thumb_h + 4),
                      f"t={t:.0f}s frac={frac:.2f}", fill=(0, 0, 0))
        sheet_path = os.path.join(outdir, "flagged.png")
        sheet.save(sheet_path)
        print(f"contact sheet: {sheet_path}")
        # contiguous ranges
        ranges = []
        start = prev = flagged[0][0]
        for t, _, _ in flagged[1:]:
            if t - prev > args.every * 1.5:
                ranges.append((start, prev))
                start = t
            prev = t
        ranges.append((start, prev))
        print("slide ranges (s): " + ", ".join(
            f"{a:.0f}-{b:.0f}" for a, b in ranges))
    return 0


if __name__ == "__main__":
    sys.exit(main())
