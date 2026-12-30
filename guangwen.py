"""Read a Guangwen picture back into text.

    pip install pillow
    python guangwen.py picture.png [more.png ...]

A small reference reader for FORMAT.md. It knows nothing but the geometry:
no metadata, no network, no machine learning. Screenshots with cropped or extra
edges are read too, as long as the outermost ring is complete.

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


LOST = "no Guangwen found (the outermost ring has to be complete, and the picture sharp and upright)"


def read_whole(image):
    """A picture holds one disc, or several stacked from top to bottom."""
    width, height = image.size
    discs = max(1, round(height / width))
    side = height / discs
    units = []
    for i in range(discs):
        part = image.crop((0, round(i * side), width, round((i + 1) * side)))
        found = read_disc(part)
        # in a cropped picture a few stray lights may pass for a short text, so make sure there is a disc
        if not is_disc(evidence(part, found)):
            raise ValueError(LOST)
        units += found
    return units


# ---------------------------------------------------------------------------
# Reading a screenshot: cropped, with something around it, off centre, shrunk.
# The same steps as in index.html.
#
# 1. Every stroke is an arc around one point, so the edges can vote for that point.
# 2. From there sixteen rays look for the white dots: how many rings, and how large?
# 3. The disc is squared up and handed to read_disc.
# 4. The answer counts only if every stroke can prove itself. Better no answer than a wrong one.
# ---------------------------------------------------------------------------

RAYS = [(math.cos(i * math.tau / 48), math.sin(i * math.tau / 48)) for i in range(48)]


def heart_of(rings):
    """Radius of the figure in the middle."""
    outer, step = geometry(rings)
    return 58 * min(2.1, (outer - step * (rings - 1)) / 123.5)


def quantile(values, q):
    return sorted(values)[min(len(values) - 1, int(q * len(values)))]


class Grey:
    """A grey copy of part of a picture, its shorter side at most `size` pixels, to look around in."""

    def __init__(self, image, left, top, w, h, size):
        self.left, self.top, self.scale = left, top, min(1, size / min(w, h))
        self.width, self.height = max(8, round(w * self.scale)), max(8, round(h * self.scale))
        self.grey = image.resize((self.width, self.height), Image.LANCZOS, (left, top, left + w, top + h)).convert("L").tobytes()


def climb(point, step, least, score):
    """Walk uphill: change one number at a time, by smaller and smaller steps."""
    best = score(point)
    while step >= least:
        for _ in range(12):
            moved = False
            for axis in range(len(point)):
                for way in (-step, step):
                    after = point[:axis] + (point[axis] + way,) + point[axis + 1:]
                    value = score(after)
                    if value > best:
                        best, point, moved = value, after, True
                        break
            if not moved:
                break
        step /= 2
    return point


def likely_centres(view):
    """Lines square to the edges of all strokes cross in the centre: the best crossings, best first."""
    width, height, grey = view.width, view.height, view.grey
    edges = []
    for y in range(1, height - 1):
        up, here, down = (grey[(y + j) * width:(y + j + 1) * width] for j in (-1, 0, 1))
        for x in range(1, width - 1):
            a, b = down[x + 1] - up[x - 1], up[x + 1] - down[x - 1]
            dx, dy = 2 * (here[x + 1] - here[x - 1]) + a + b, 2 * (down[x] - up[x]) + a - b
            square = dx * dx + dy * dy
            if square > 25600:
                length = math.sqrt(square)
                edges.append((x, y, dx / length, dy / length))
    if len(edges) > 9000:                                   # enough of them, evenly taken
        edges = [edges[i * len(edges) // 9000] for i in range(9000)]

    votes = [0] * (width * height)
    far = max(width, height) // 2
    for x, y, dx, dy in edges:
        for dx, dy in ((-dx, -dy), (dx, dy)):
            px, py = x + 0.5 + 5 * dx, y + 0.5 + 5 * dy
            for _ in range(5, far):
                if not (0 <= px < width and 0 <= py < height):
                    break
                votes[int(py) * width + int(px)] += 1
                px += dx
                py += dy
    rows = [0] * len(votes)
    for p in range(2, len(votes) - 2):
        rows[p] = votes[p - 2] + votes[p - 1] + votes[p] + votes[p + 1] + votes[p + 2]
    sums = [0] * len(votes)
    for y in range(2, height - 2):
        for p in range(y * width + 2, (y + 1) * width - 2):
            sums[p] = rows[p - 2 * width] + rows[p - width] + rows[p] + rows[p + width] + rows[p + 2 * width]

    seen = []
    for _ in range(6):
        most = max(sums)
        if not most:
            return
        y, x = divmod(sums.index(most), width)
        for j in range(max(0, y - 8), min(height, y + 9)):
            for i in range(max(0, x - 8), min(width, x + 9)):
                sums[j * width + i] = 0
        centre = sharpen_centre(edges, x, y)
        if all(math.dist(centre, other) >= 1.5 for other in seen):
            seen.append(centre)
            yield centre


def sharpen_centre(edges, x, y):
    """Seen from the true centre, edges pile up at a few distances: outer edges on one pile, inner on another."""
    near = []
    for ex, ey, dx, dy in edges:
        far = math.hypot(ex - x, ey - y)
        off = abs(dx * (ey - y) - dy * (ex - x))            # how far its line misses the centre
        if far > 5 and off < 3 + far * 0.15:
            near.append((ex, ey, 0 if dx * (ex - x) + dy * (ey - y) > 0 else 1400))

    def score(point):
        cx, cy = point
        piles = [0.0] * 2800
        for ex, ey, pile in near:
            far = math.hypot(ex - cx, ey - cy)
            bin = int(far)
            far -= bin
            piles[pile + bin] += 1 - far
            piles[pile + bin + 1] += far
        return sum(v * v for v in piles)

    # close rings make many small hills: try every pixel first
    best = max(((x + i, y + j) for j in range(-5, 6) for i in range(-5, 6)), key=score)
    return climb(best, 0.5, 0.1, score)


def fitting_rings(view, cx, cy):
    """Which numbers of rings have all their white dots in place, and at what size? Most rings first."""
    width, height, grey = view.width, view.height, view.grey
    far = int(min(cx, cy, width - 1 - cx, height - 1 - cy)) * 2             # counted in half pixels
    if far < 80:
        return []

    def light(x, y):
        x, y = int(x + 0.5), int(y + 0.5)
        return grey[y * width + x] if 0 <= x < width and 0 <= y < height else 0

    rays = []
    for k in range(SLOTS):
        dx, dy = math.sin(k * math.tau / SLOTS), -math.cos(k * math.tau / SLOTS)
        rays.append([max(light(cx + dx * j / 2 - dy * side, cy + dy * j / 2 + dx * side) for side in (-1.5, -0.75, 0, 0.75, 1.5))
                     for j in range(far + 1)])
    # The figure in the middle is bright with a dim ring around it, and that already tells the size.
    quarter, tenth = [], []                                 # a quarter of the circle is at least this bright
    for j in range(int(far * 0.6) + 1):
        circle = sorted((light(cx + c * j / 2, cy + s * j / 2) for c, s in RAYS), reverse=True)
        quarter.append(circle[12])
        tenth.append(circle[4])

    fits = []
    for rings in range(MOST, 0, -1):
        outer, step = geometry(rings)
        room, heart = step or 95, heart_of(rings)
        good = []
        for size in range(80, far + 1):
            k = size / outer                                # half pixels per unit of the format
            if room * k < 4:
                continue
            inside = min(quarter[int(heart * k * f + 0.5)] for f in (0.55, 0.7, 0.85))
            if max(tenth[int(heart * k * f + 0.5)] for f in (1.15, 1.3)) > inside * 0.82:
                continue
            gap = max(2, int(min(room / 2, 24) * k + 0.5))
            total = 0
            for i in range(rings):
                ray = rays[i % SLOTS]
                j = int((outer - i * step) * k + 0.5)
                dot = max(ray[j - 1:j + 2])
                if dot < inside * 0.55 or not dot:
                    break
                total += 1 - (ray[j - gap] + ray[min(far, j + gap)]) / 2 / dot
            else:
                if total / rings > 0.25:
                    good.append((total / rings, size / 2))
        kept = []
        for _, size in sorted(good, key=lambda fit: -fit[0]):
            if len(kept) < 2 and all(abs(other - size) > 6 for other in kept):
                kept.append(size)
        fits += [(rings, size) for size in kept]
    return fits


def settle(view, cx, cy, rings, size):
    """Slide and stretch until the rings lie exactly on the light."""
    width, height, grey = view.width, view.height, view.grey
    outer, step = geometry(rings)

    def light(x, y):
        px, py = int(x), int(y)
        if x < 0 or y < 0 or px >= width - 1 or py >= height - 1:
            return 0
        p, fx, fy = py * width + px, x - px, y - py
        return (grey[p] * (1 - fx) + grey[p + 1] * fx) * (1 - fy) + (grey[p + width] * (1 - fx) + grey[p + width + 1] * fx) * fy

    gap = min((step or 95) / 2, 20)
    spots = []
    for i in range(rings):
        r = outer - i * step
        marks = [(i, 4)] + [(k + f, 1) for k in range(SLOTS) for f in (0.35, 0.5, 0.65)]     # the white dot weighs most
        for turn, weight in marks:
            c, s = math.sin(turn * math.tau / SLOTS) / outer, -math.cos(turn * math.tau / SLOTS) / outer
            spots += [(c * r, s * r, weight), (c * (r - gap), s * (r - gap), -weight / 2), (c * (r + gap), s * (r + gap), -weight / 2)]

    def score(point):
        x, y, s = point
        return sum(light(x + dx * s, y + dy * s) * weight for dx, dy, weight in spots)

    x, y, s = climb((cx, cy, size), 1, 0.1, score)
    faintest = 255                                          # of the white dots
    for i in range(rings):
        r, angle = (outer - i * step) * s / outer, i * math.tau / SLOTS
        faintest = min(faintest, max(light(x + math.sin(angle) * r + a, y - math.cos(angle) * r + b)
                                     for a in (-0.7, 0, 0.7) for b in (-0.7, 0, 0.7)))
    return x, y, SIZE * s / outer, faintest


def upright(rim):
    """Is the taiji in the middle the right way up? 1 yes, -1 no, 0 it is some other figure.

    `rim` holds the brightness of 32 points close to its rim, clockwise from the top."""
    if quantile(rim, 0.25) > quantile(rim, 0.75) * 0.5:
        return 0
    return 1 if max(rim[4:19]) < min(rim[21:] + rim[:2]) else -1


def evidence(image, units):
    """What speaks for the units that read_disc has just read from this picture?"""
    pixels = image.convert("L").resize((SIZE, SIZE), Image.LANCZOS).load()

    def light(turn, radius):
        angle = turn * math.tau
        return pixels[int(CENTRE + math.sin(angle) * radius + 0.5), int(CENTRE - math.cos(angle) * radius + 0.5)]

    def around(turn, radius, d):
        return max(light(turn + a / radius / math.tau, radius + b) for a in range(-d, d + 1, 2) for b in range(-d, d + 1, 2))

    def speck(turn, r):
        """A small dot is brighter than the ground next to it."""
        aside = 9 / r / math.tau
        return around(turn, r, 2) - sum(light(turn + a, r + d) for a in (-aside, aside) for d in (-7, 7)) / 4

    rings = len(units)
    outer, step = geometry(rings)
    room = step or 95
    inner = outer - step * (rings - 1)
    reach = int(min(6, room * 0.12))
    beside, gap = min(room / 2, 14), min(room / 2, 24)
    dots, lit, dark, faint, between = [], [], [], [], []
    stand = edge = 255                                      # how far white dots stand out, how sharply strokes end sideways
    for i, unit in enumerate(units):
        r = outer - i * step
        dot = around(i / SLOTS, r, 4)
        dots.append(dot)
        stand = min(stand, dot - around(i / SLOTS, r - gap, 1), dot - around(i / SLOTS, r + gap, 1))
        for k in range(SLOTS):
            turns = [(i + k + f) / SLOTS for f in (0.3, 0.38, 0.62, 0.7)]
            looks = [max(light(turn, r + d) for d in range(-reach, reach + 1)) for turn in turns]
            if unit >> (SLOTS - 1 - k) & 1:
                lit.append(min(looks))
                edge = min(edge, quantile([look - max(light(turn, r - beside), light(turn, r + beside)) for look, turn in zip(looks, turns)], 0.25))
            else:
                dark.append(max(looks))
                faint.append(speck((i + k + 0.5) / SLOTS, r))
            if k and i < rings - 1:
                between += [light((i + k + f) / SLOTS, r - room / 2) for f in (0.2, 0.5, 0.8)]

    heart = heart_of(rings)

    def circle(f):
        return [light((k + 0.5) / 32, heart * f) for k in range(32)]

    # Signs of another ring, further in or further out, that the text says nothing about.
    stray, r = 0, heart * 1.25
    while r < 890:
        if not inner - room * 0.4 < r < outer + room * 0.4:
            turns = [(k + 0.5) / SLOTS for k in range(SLOTS)]
            stray = max(stray, sum(speck(t, r) > 25 or light(t, r) - max(light(t, r - 22), light(t, r + 22)) > 60 for t in turns))
        r += 3
    # Something bright right outside the outermost ring may be lying on top of it.
    rim = sum(any(light(k / 96, outer + d) > quantile(dots, 0.5) * 0.7 for d in (14, 16, 18, 20, 22)) for k in range(96))
    return {
        "white": quantile(dots, 0.5), "stand": stand, "edge": edge, "faint": min(faint, default=0), "usual": quantile(faint or [0], 0.5), "stray": stray, "rim": rim,
        "gap": min(lit) - max(dark) if lit and dark else -255,
        "between": quantile(between, 0.98) if between else 0,
        "inside": min(quantile(circle(f), 0.75) for f in (0.6, 0.8, 0.85, 0.92)),
        "outside": max(quantile(circle(f), 0.9) for f in (1.1, 1.18, 1.3)),
        "way": upright(circle(0.85)),
    }


def is_disc(e):
    """Is there a disc of that many rings at all, with its middle in the middle?"""
    white = e["white"]
    return (e["stand"] > white * 0.3 and e["inside"] > white * 0.6 and e["outside"] < white * 0.7
            and e["outside"] < e["inside"] * 0.82 and e["between"] < white * 0.5
            and e["stray"] < 11 and e["way"] >= 0 and e["gap"] > 0)


def is_certain(e, rings):
    """And is every stroke beyond doubt? A light one shines all along and ends sideways, a dark one shows its
    faint dot, and nothing touches the outermost ring. One or two white dots do not say which way is up, so then
    the taiji has to."""
    return (is_disc(e) and e["gap"] > 10 and e["edge"] > 20 and e["faint"] > max(10, e["usual"] * 0.35)
            and e["rim"] < 3 and (e["way"] > 0 or rings > 2))


def cut_out(image, x, y, side):
    """The square around (x, y), 2000 x 2000, black where the picture ends."""
    left, top = math.floor(x - side / 2), math.floor(y - side / 2)
    whole = math.ceil(side) + 1
    box = (x - side / 2 - left, y - side / 2 - top)
    return image.crop((left, top, left + whole, top + whole)).resize((SIZE, SIZE), Image.LANCZOS, (*box, box[0] + side, box[1] + side))


def read_around(image, view, cx, cy):
    """Read the disc around one point of a grey copy: (x, y, side, units), or None."""
    for rings, size in fitting_rings(view, cx, cy)[:4]:
        x, y, side, faintest = settle(view, cx, cy, rings, size)
        x, y, side = view.left + (x + 0.5) / view.scale, view.top + (y + 0.5) / view.scale, side / view.scale
        gain = min(2, max(1, 250 / max(1, faintest)))       # as bright as it was drawn
        square = cut_out(image, x, y, side).point(lambda v: min(255, round(v * gain)))
        try:
            units = read_disc(square)
        except ValueError:
            continue
        if len(units) == rings and is_certain(evidence(square, units), rings):
            return x, y, side, units
    return None


def looks_like_disc(view, cx, cy, side):
    """A disc that could not be read still shows a bright middle in an even glow."""
    def circle(r):
        spots = [(int(cx + c * r + 0.5), int(cy + s * r + 0.5)) for c, s in RAYS]
        return [view.grey[y * view.width + x] if 0 <= x < view.width and 0 <= y < view.height else 0 for x, y in spots]

    for heart in (58, 68, 79, 89, 99, 110, 122):
        heart *= side / SIZE * view.scale
        glow = circle(heart * 1.4)
        if (quantile(circle(heart * 0.7), 0.75) > 130 and quantile(glow, 0.9) - quantile(glow, 0.1) < 40
                and 40 < quantile(glow, 0.5) < 130):
            return True
    return False


def find_letter(image):
    """Units of all discs in a screenshot, from top to bottom."""
    width, height = image.size
    w, h = min(width, height * 2.2), min(height, width * 2.2)               # one disc is enough to begin with
    rough, fine = (Grey(image, (width - w) / 2, 0, w, h, size) for size in (440, 1000))
    zoom = fine.width / rough.width
    for x, y in likely_centres(rough):
        first = read_around(image, fine, (x + 0.5) * zoom - 0.5, (y + 0.5) * zoom - 0.5)
        if first:
            break
    else:
        raise ValueError(LOST)

    # A long letter has more discs of the same size above and below.
    discs = [first]
    for way in (-1, 1):
        while True:
            x, y, side, _ = discs[0 if way < 0 else -1]
            y += way * side
            if not side * 0.1 <= y <= height - side * 0.1:
                break
            left, top = max(0, x - side / 2), max(0, y - side / 2)
            view = Grey(image, left, top, min(width, x + side / 2) - left, min(height, y + side / 2) - top, 1000)
            cx, cy = (x - left) * view.scale - 0.5, (y - top) * view.scale - 0.5
            disc = read_around(image, view, cx, cy)
            if not disc:
                if looks_like_disc(view, cx, cy, side):
                    raise ValueError("only part of a letter is in the picture")
                break
            discs.insert(0 if way < 0 else len(discs), disc)
    if any(len(units) < MOST for *_, units in discs[:-1]):
        raise ValueError(LOST)
    units = [u for disc in discs for u in disc[3]]
    if any(u < 32 and u not in (9, 10, 13) or 127 <= u < 160 or u >= 0xFFFE for u in units):
        raise ValueError(LOST)
    return units


def read(path):
    """The text in a picture: the plain way if the picture is whole, else by looking for the disc."""
    image = Image.open(path)
    try:
        units = read_whole(image)
    except ValueError:
        units = find_letter(image.convert("RGB"))
    return b"".join(u.to_bytes(2, "big") for u in units).decode("utf-16-be")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print("".join(read(p) for p in sys.argv[1:]))
