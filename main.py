#!/usr/bin/env python3
"""Caught Red-Pawed: write the guilty-dog Christmas picture to /output/entry.png.

The artwork is a single funny picture: a golden retriever sitting upright
at the head of a ruined Christmas dinner table, napkin tucked in, Santa
hat crooked, one paw raised as if swearing an oath and the other still
holding the drumstick, gravy dripping from its chin and cranberry
pawprints trailing across the tablecloth straight back to it.

The picture ships beside this file as artwork.jpg. Before copying it to
the gate's output path, the program checks it against the gate itself:
a whole JPEG (start- and end-of-image markers present), exactly
1024 by 1024 pixels, and at most 1 MiB. A picture that fails any of
those checks is refused here rather than scored invalid there.
"""

import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARTWORK = os.path.join(HERE, "artwork.jpg")
OUTPUT = "/output/entry.png"
MAX_BYTES = 1_048_576
WANT_WIDTH = 1024
WANT_HEIGHT = 1024

# JPEG markers that carry a frame header with the picture's dimensions.
FRAME_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
# Markers with no length field and no payload.
STANDALONE = {0x01, 0xD8} | set(range(0xD0, 0xD8))


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) from the first frame header of a JPEG."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: missing start-of-image marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG: expected marker at byte {pos}")
        marker = data[pos + 1]
        if marker in STANDALONE:
            pos += 2
            continue
        (segment_length,) = struct.unpack(">H", data[pos + 2:pos + 4])
        if marker in FRAME_MARKERS:
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no frame header before image data
            break
        pos += 2 + segment_length
    raise ValueError("corrupt JPEG: no frame header found")


def check_gate(data: bytes) -> None:
    """Raise ValueError unless the picture passes the competition gate."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"picture is {len(data)} bytes, over the 1 MiB cap")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("not a whole JPEG: missing end-of-image marker")
    width, height = jpeg_dimensions(data)
    if (width, height) != (WANT_WIDTH, WANT_HEIGHT):
        raise ValueError(
            f"picture is {width}x{height}, gate wants "
            f"{WANT_WIDTH}x{WANT_HEIGHT}")


def main() -> int:
    try:
        with open(ARTWORK, "rb") as handle:
            data = handle.read()
    except OSError as error:
        print(f"cannot read artwork: {error}", file=sys.stderr)
        return 1
    try:
        check_gate(data)
    except ValueError as error:
        print(f"artwork fails the gate: {error}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "wb") as handle:
        handle.write(data)
    print(f"wrote {OUTPUT}: 1024x1024 JPEG, {len(data)} bytes, gate ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
