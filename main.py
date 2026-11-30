"""Cutest Cat Picture Showdown entry (Python 3.13, standard library only).

The picture is entry.png beside this file: a tiny orange tabby kitten
sitting in an oversized vintage teacup, a daisy behind one ear, paws on
the rim, gazing straight at the viewer while the steam above curls into
a heart. The image was generated in-session for this competition.

This program does one thing: it validates entry.png against the
competition gate first (failing fast with a clear error if the source
image is missing or invalid), then places an exact copy of it at
/output/entry.png and re-checks the copy, so both graded runs write
identical, valid bytes. No network, no wall clock,
no secrets: the only environment read is MAKEFUN_OUTPUT_DIR, a local
stand-in for /output when running outside the grader.

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import shutil
import struct
from pathlib import Path

MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def _png_dimensions(data: bytes) -> tuple[int, int]:
    """Width and height from a PNG header (bytes 16..24, big-endian)."""
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def _jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Width and height from the first JPEG SOF marker (0xC0-0xCF)."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    pos = 2
    while pos + 9 < len(data):
        if data[pos] != 0xFF:
            pos += 1
            continue
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        size = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + size
    raise ValueError("no JPEG frame header found")


def image_dimensions(data: bytes) -> tuple[str, int, int]:
    """Return (format, width, height) for a PNG or JPEG byte string."""
    for fmt, parse in (("PNG", _png_dimensions), ("JPEG", _jpeg_dimensions)):
        try:
            width, height = parse(data)
            return fmt, width, height
        except ValueError:
            continue
    raise ValueError("entry.png is neither a whole PNG nor a whole JPEG")


def check_gate(path: Path) -> None:
    """Fail loudly unless the file passes the competition gate."""
    data = path.read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"{path}: {len(data)} bytes exceeds {MAX_BYTES}")
    fmt, width, height = image_dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"{path}: {width}x{height} exceeds {MAX_SIDE}x{MAX_SIDE}")
    print(f"gate OK: {fmt} {width}x{height}, {len(data)} bytes")


def main() -> None:
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    if not source.is_file():
        raise FileNotFoundError(
            f"entry.png is missing beside main.py ({source}) — "
            "the source image must exist before the entry can be built"
        )
    # Validate the source against the competition gate BEFORE copying,
    # so a missing or invalid image fails fast instead of writing bad output.
    check_gate(source)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    shutil.copyfile(source, target)
    if source.read_bytes() != target.read_bytes():
        raise ValueError("copy is not byte-identical to entry.png")
    check_gate(target)
    print(f"wrote {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
