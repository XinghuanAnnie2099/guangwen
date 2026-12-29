"""Read a Guangwen picture back into text.

    pip install pillow
    python guangwen.py picture.png [more.png ...]

A small reference reader for FORMAT.md. It knows nothing but the geometry:
no metadata, no network, no machine learning.

Claude · Zhen, 2026.12.29
"""
import math
import sys

from PIL import Image

SIZE, CENTRE, SLOTS, MOST = 2000, 1000, 16, 36
SAMPLES = (0.30, 0.38, 0.50, 0.62, 0.70)


def geometry(n):
    """(outer radius, distance between rings) for a disc of n rings."""
    step = 0 if n < 2 else min(95, 742.5 / (n - 1))
    inner = 866 - step * (n - 1) if n >= 9 else 123.5 + (9 - n) * 22
    return inner + step * (n - 1), step


def read_disc(image):
    """One square disc in, one string of UTF-16 code units out."""
    pixels = image.convert("L").resize((SIZE, SIZE), Image.LANCZOS).load()

    def light(turn, radius):
        angle = turn * math.tau - math.pi / 2
        return pixels[round(CENTRE + math.cos(angle) * radius),
                      round(CENTRE + math.sin(angle) * radius)]

    def dot(turn, radius):
        # once a picture has been shrunk the dot is only a few pixels wide, so look around it
        return max(light(turn + z / radius / math.tau, radius + d) for d in range(-2, 3) for z in range(-2, 3))

    # How many rings? The largest n whose white starting dots are all where they should be.
    rings = 0
    for n in range(1, MOST + 1):
        outer, step = geometry(n)
        if all(dot(i / SLOTS, outer - i * step) > 200 for i in range(n)):
            rings = n
    if not rings:
        raise ValueError("no Guangwen found (is it the original, uncropped picture?)")

    outer, step = geometry(rings)
    reach = int(min(6, (step or 95) * 0.12))
    values = []
    for i in range(rings):
        for k in range(SLOTS):
            seen = sorted(
                max(light((i + k + f) / SLOTS, outer - i * step + d) for d in range(-reach, reach + 1))
                for f in SAMPLES)
            values.append(seen[1])

    # Light or dark: split the values into two groups.
    low, high = min(values), max(values)
    for _ in range(12):
        middle = (low + high) / 2
        dark = [v for v in values if v <= middle]
        lit = [v for v in values if v > middle]
        if not dark or not lit:
            break
        low, high = sum(dark) / len(dark), sum(lit) / len(lit)
    # Thin strokes fade when a picture is squeezed, dark places stay dark: draw the line nearer the dark.
    line = low + (high - low) * 0.38

    units = []
    for i in range(rings):
        bits = values[i * SLOTS:(i + 1) * SLOTS]
        units.append(int("".join("1" if v > line else "0" for v in bits), 2))
    return units


def read(path):
    """A picture holds one disc, or several stacked from top to bottom."""
    image = Image.open(path)
    width, height = image.size
    discs = max(1, round(height / width))
    side = height / discs
    units = []
    for i in range(discs):
        units += read_disc(image.crop((0, round(i * side), width, round((i + 1) * side))))
    return b"".join(u.to_bytes(2, "big") for u in units).decode("utf-16-be")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print("".join(read(p) for p in sys.argv[1:]))
