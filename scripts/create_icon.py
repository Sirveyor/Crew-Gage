"""Generate assets/crewgage.ico — a 32x32 bar-chart icon using only stdlib."""

from __future__ import annotations
import os
import struct

# ── Colours (BGRA byte order for BMP) ────────────────────────────────────────
NAVY = (0x4A, 0x23, 0x0E, 0xFF)  # dark navy background
BAR1 = (0x50, 0xAF, 0x4C, 0xFF)  # short bar  – muted green
BAR2 = (0x68, 0xC9, 0x76, 0xFF)  # medium bar – mid green
BAR3 = (0x00, 0xE6, 0xA8, 0xFF)  # tall bar   – bright teal
LINE = (0xFF, 0xFF, 0xFF, 0xFF)  # baseline   – white


def _pixel(x: int, y: int) -> tuple[int, int, int, int]:
    """Return BGRA colour for screen pixel (0,0) = top-left."""
    if 3 <= x <= 28 and y == 28:  # baseline
        return LINE
    if 4 <= x <= 9 and 19 <= y <= 27:  # bar 1  (short)
        return BAR1
    if 13 <= x <= 18 and 13 <= y <= 27:  # bar 2  (medium)
        return BAR2
    if 22 <= x <= 27 and 6 <= y <= 27:  # bar 3  (tall)
        return BAR3
    return NAVY


def create_ico(dest: str) -> None:
    W = H = 32

    # Pixel data — BMP stores rows bottom-to-top
    pixels = bytearray()
    for y in range(H - 1, -1, -1):
        for x in range(W):
            pixels.extend(_pixel(x, y))

    # AND mask (all zeros → fully opaque)
    and_mask = b"\x00" * (W // 8 * H)

    # BITMAPINFOHEADER (height doubled to include AND mask)
    bmp_header = struct.pack(
        "<IiiHHIIiiII",
        40,
        W,
        H * 2,
        1,
        32,
        0,
        0,
        0,
        0,
        0,
        0,
    )

    bmp_data = bmp_header + bytes(pixels) + and_mask

    # ICONDIR
    ico_dir = struct.pack("<HHH", 0, 1, 1)

    # ICONDIRENTRY
    offset = 6 + 16
    ico_entry = struct.pack("<BBBBHHII", W, H, 0, 0, 1, 32, len(bmp_data), offset)

    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(ico_dir + ico_entry + bmp_data)
    print(f"Icon written → {dest}")


if __name__ == "__main__":
    import pathlib

    root = pathlib.Path(__file__).parent.parent
    create_ico(str(root / "assets" / "crewgage.ico"))
