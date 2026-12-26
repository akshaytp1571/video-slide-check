import importlib.util
import os
import sys
import tempfile

from PIL import Image

spec = importlib.util.spec_from_file_location(
    "slide_check",
    os.path.join(os.path.dirname(__file__), "..", "slide-check.py"),
)
slide_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(slide_check)


def _save(im):
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    im.save(path)
    return path


def test_uniform_frame_scores_high():
    path = _save(Image.new("RGB", (320, 180), (20, 20, 40)))
    assert slide_check.near_modal_fraction(path) > 0.95


def test_busy_frame_scores_low():
    im = Image.new("RGB", (320, 180))
    px = im.load()
    for x in range(320):
        for y in range(180):
            px[x, y] = ((x * 7) % 256, (y * 11) % 256, ((x + y) * 13) % 256)
    path = _save(im)
    assert slide_check.near_modal_fraction(path) < 0.5


if __name__ == "__main__":
    test_uniform_frame_scores_high()
    test_busy_frame_scores_low()
    print("ok")
