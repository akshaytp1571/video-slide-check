# video-slide-check

Fast automated detector for text-slide (PPT-style) frames in finished videos.

AI-generated and edited videos often contain "slideshow" sections — dark uniform
backgrounds with text — that kill retention. Watching a whole video frame by
frame to find them is slow. This tool samples the video, measures what fraction
of each frame sits close to that frame's most common colour, and flags frames
above a threshold. A text slide is near-uniform in colour; an illustrated
scene or real footage is not.

A 10-minute video scans in about a minute. Flagged frames are tiled into a
contact sheet so a human can verify in seconds.

## Usage

Requires `ffmpeg` on PATH and Python 3 with Pillow.

```bash
pip install Pillow
python3 slide-check.py <video.mp4> [--every 2.0] [--threshold 0.80] [--out DIR]
```

Output: TSV lines `time  near_modal_frac  flag` on stdout, a summary count,
contiguous slide ranges, and `flagged.png` (contact sheet of flagged frames)
in `--out`.

## Known exceptions

Whitelist by timestamp — these can trip the threshold without being defects:

- data charts (bars on a dark background)
- end cards / subscribe cards

Everything else flagged is a text slide.

## How it works

1. ffmpeg extracts frames every N seconds, scaled to 320px wide.
2. Each frame is resized to 160x90 and colours are quantised into 16-step
   buckets; the modal bucket is the background colour.
3. The fraction of pixels within RGB distance 18 of the modal colour is the
   score. At or above the threshold (default 0.80), the frame is flagged.

## Tests

```bash
python3 -m pytest tests/ -q   # or: python3 tests/test_slide_check.py
```

## Licence

MIT
