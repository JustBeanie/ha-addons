#!/usr/bin/env python3
"""Cut the README banner into the layers the docs site scrolls at different speeds.

    python scripts/gen_banner.py

Reads assets/aurora.webp and writes to docs/images/: the four layers of the banner,
back to front (sky, range, forest and cabin), one close-up per app in three layers
that zoom at different speeds, and card.jpg, the picture that shows when somebody
shares a link to the site.

A layer keeps everything below its skyline, so a layer that sinks behind the next one
leaves nothing behind. Only the tower and the trees in front of the snow are cut out
closer, because the sky and the snow show between their branches and struts. The title
and the tower are painted out of the sky.

Needs Pillow and NumPy, which nothing else in this repository does.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"

# Traced on the 1945 x 809 banner: x and y of each corner.
RANGE = """0 543 25 535 54 527 80 537 115 552 155 543 190 557 208 562 250 549 290 537 330 537 372 517
    414 529 430 521 450 511 480 500 500 497 540 475 575 463 590 456 608 446 648 460 670 448 700 428 720 415
    760 399 780 402 800 407 855 380 905 355 950 376 1000 352 1050 325 1064 319 1090 315 1130 283 1162 266 1200 282
    1250 307 1268 309 1300 304 1332 291 1370 304 1632 311 1680 285 1700 287 1745 262 1795 237
    1845 257 1900 252 1932 230 1944 232"""
# Just above the trees. The skyline is the first dark pixel below this.
TREETOPS = """0 564 50 569 75 565 100 570 130 583 185 599 220 594 250 585 290 573 320 582 350 592 400 603
    430 588 470 572 500 558 550 543 590 532 605 516 620 513 640 496 680 495 700 508 750 498 800 488
    815 476 850 468 900 448 950 428 1000 416 1050 413 1100 422 1150 438 1165 438 1185 392 1195 388
    1215 380 1230 370 1245 383 1258 392 1268 388 1285 410 1300 430 1690 430 1698 380 1706 345 1713 335
    1724 345 1740 320 1751 291 1765 330 1775 355 1782 358 1790 345 1802 316 1815 328 1825 300 1840 230
    1855 190 1868 161 1880 178 1895 213 1905 240 1915 258 1925 238 1935 216 1944 222"""
SHORE = """0 648 125 647 185 635 222 646 250 646 300 632 345 626 365 628 400 640 430 637 470 615 500 603
    530 597 555 602 600 618 650 621 690 628 750 643 780 647 865 647 900 634 950 625 980 625 1015 630
    1020 625 1050 595 1100 583 1150 567 1200 569 1234 574 1235 536 1236 531 1256 496 1285 448
    1327 376 1348 340 1368 305 1384 280 1407 244 1422 220 1427 212 1433 207 1442 207 1500 243 1575 289
    1576 257 1610 253 1629 261 1630 327 1667 351 1715 413 1750 430 1775 446 1786 464 1787 529 1800 525
    1830 528 1845 537 1900 540 1944 557"""
TOWER = [(1057, 318), (1057, 238), (1066, 210), (1090, 210), (1099, 238), (1099, 318)]
TITLE = [(70, 125, 445, 214), (70, 216, 948, 320), (70, 320, 452, 468)]
# Trees with snow behind them: left, right, and the row from where they are solid.
WOODS = [(1166, 1310, 440), (1690, 1800, 396), (1800, 1945, 372)]
# The spot in the picture that stands for each app: left, top and width of an 8:5 crop.
CLOSE_UPS = {"tonewatch": (988, 206, 184), "hyperion-ng": (1668, 454, 160), "ha-docs": (1376, 474, 160),
             "bacnet-mqtt-gateway": (1540, 490, 160)}
# What stands in front in each 640 x 400 close-up. On hover a layer grows from the point that docs/apps.json
# gives it, so it always covers its own place in the layer behind.
BOOK = """433 118 446 118 450 135 473 165 485 190 494 206 522 240 508 294 500 303 316 303 308 292
    342 236 368 205 393 190 406 165 428 135"""
SCREEN = "114 98 334 143 324 311 113 301"
BOX = "378 56 386 50 498 50 503 56 503 192 497 198 480 198 480 214 420 214 420 198 384 196 378 190"
SNOW = {"ha-docs": "0 402 270 402 290 388 340 378 388 374 488 370 560 364 640 352",
        "hyperion-ng": "0 400 125 400 160 385 230 372 300 352 350 340 400 306 450 290 520 283 580 285 640 300",
        "tonewatch": "0 400 265 400 330 380 400 358 450 312 500 275 545 240 590 214 620 210 640 218",
        "bacnet-mqtt-gateway": "0 284 60 272 120 268 200 258 270 254 330 262 400 288 420 300 490 330 560 295 640 250"}
# Spare picture around each close-up, 7% a side, so its layers can drift as the page scrolls.
SPARE_X, SPARE_Y = 45, 28


def line(points, width, right=0, down=0):
    numbers = [int(n) for n in points.split()]
    return np.interp(np.arange(width) - right, numbers[::2], numbers[1::2]) + down


def blur(array, radius):
    """Blur a float array over its first two axes: three passes of a running mean, close to a Gaussian."""
    size = max(1, round(radius * 0.94))  # each side of the pixel
    if radius < 2:  # too small for running means
        side = np.exp(-0.5 * (1 / radius) ** 2)
        for axis in (0, 1):
            last = array.shape[axis] - 1
            near = [array.take(np.clip(np.arange(last + 1) + step, 0, last), axis) for step in (-1, 1)]
            array = (array + side * (near[0] + near[1])) / (1 + 2 * side)
        return array
    for axis in (0, 1, 0, 1, 0, 1):
        pad = [(0, 0)] * array.ndim
        pad[axis] = (size + 1, size)
        total = np.pad(array, pad, mode="edge").cumsum(axis)
        window = 2 * size + 1
        length = array.shape[axis]
        array = (total.take(np.arange(window, window + length), axis) - total.take(np.arange(length), axis)) / window
    return array


def snap(light, guess, reach=7):
    """Move a traced line onto the strongest dark-to-light edge near it, without jumps."""
    height, width = light.shape
    offsets = np.arange(-reach, reach + 1)
    ys = np.clip(np.rint(guess)[:, None].astype(int) + offsets, 3, height - 4)
    columns = np.arange(width)[:, None]
    gain = sum(light[ys + k, columns] - light[ys - 1 - k, columns] for k in range(3)) - abs(offsets) * 2.5
    score, back = gain.copy(), np.zeros_like(ys)
    for x in range(1, width):
        # Changing course costs a little, so the line follows the ridge and not the paper grain.
        options = score[x - 1][None, :] - 6 * abs(ys[x][:, None] - ys[x - 1][None, :])
        back[x] = options.argmax(1)
        score[x] += options.max(1)
    pick = [int(score[-1].argmax())]
    for x in range(width - 1, 0, -1):
        pick.append(int(back[x][pick[-1]]))
    return ys[np.arange(width), pick[::-1]].astype(float)


def first_dark(light, above, limit=24, depth=5):
    """The first row below the line where the picture turns dark and stays dark."""
    height, width = light.shape
    total = np.vstack([np.zeros(width), light.cumsum(0)])
    mean = (total[depth:] - total[:-depth]) / depth
    dark = (mean < limit) & (np.arange(len(mean))[:, None] >= above[None, :])
    found = dark.argmax(0).astype(float)
    return np.where(dark.any(0), np.minimum(found, above + 45), above)


def untitled(picture):
    """Paint the title out: the sky's own slow change of color, plus paper grain from an empty part of it."""
    light = picture.mean(-1)
    letters = np.zeros(light.shape, bool)
    for left, top, right, bottom in TITLE:
        letters[top:bottom, left:right] = light[top:bottom, left:right] > 45
    mask = np.asarray(Image.fromarray(letters).convert("L").filter(ImageFilter.MaxFilter(17))) > 0
    keep = (~mask).astype(float)
    # Only sky may bleed into the gaps, never the aurora or the hills.
    keep *= light < 40
    weight = blur(keep, 45)[..., None]
    base = blur(picture * keep[..., None], 45) / np.maximum(weight, 1e-4)
    empty = picture[8:122, 60:660]
    grain = empty - blur(empty, 12)
    grain = np.vstack([grain, grain[::-1]])
    grain = np.hstack([grain, grain[:, ::-1]])
    height, width = light.shape
    grain = np.tile(grain, (height // grain.shape[0] + 1, width // grain.shape[1] + 1, 1))[:height, :width]
    soft = np.clip(blur(mask.astype(float), 2) * 1.6, 0, 1)[..., None]
    return picture * (1 - soft) + (base + grain) * soft


def without_tower(picture):
    """Cover the tower with the aurora beside it, moved along the direction it streams in."""
    mask = Image.new("L", (picture.shape[1], picture.shape[0]))
    ImageDraw.Draw(mask).polygon(TOWER, fill=255)
    soft = np.asarray(mask.filter(ImageFilter.GaussianBlur(4))).astype(float)[..., None] / 255
    beside = np.roll(picture, (24, -48), (0, 1))
    # At the foot that reaches into the snow, so take the sky from higher up.
    foot = np.clip((np.arange(picture.shape[0]) - 285) / 15, 0, 1)[:, None, None]
    beside = beside * (1 - foot) + np.roll(picture, (56, -48), (0, 1)) * foot
    return picture * (1 - soft) + beside * soft


def below(picture, skyline):
    """The picture as a layer: clear above the skyline, solid below it."""
    rows = np.arange(picture.shape[0])[:, None]
    alpha = np.clip(rows - skyline[None, :] + 0.5, 0, 1)
    alpha = np.maximum(blur(alpha, 0.6) * (alpha > 0), alpha * (alpha >= 1))
    return np.dstack([picture, alpha * 255])


def image(array):
    return Image.fromarray(np.clip(np.rint(array), 0, 255).astype("uint8"))


def add_tower(layer, picture):
    """Put the tower back on the range, without the aurora between its struts."""
    height, width = picture.shape[:2]
    y, x = np.mgrid[0:height, 0:width]
    light = picture.mean(-1)
    off = abs(x - 1077.5)
    dark = np.clip((62 - light) / 26, 0, 1)
    lattice = dark * (off < 5 + np.clip(y - 256, 0, 62) * 0.17) * (y >= 256) * (y < 322)
    mast = (off < 3) * (y >= 232) * (y < 258) * np.clip((90 - light) / 30, 0, 1)
    arm = dark * (off < 15) * (y >= 245) * (y < 263)
    panel = ((off > 5) & (off < 15.5) & (y >= 244) & (y < 265)) * np.clip((picture.min(-1) - 105) / 40, 0, 1)
    lamp = np.clip((14 - np.hypot(x - 1078, y - 226)) / 8, 0, 1) * np.clip((picture[..., 0] - picture[..., 1:].max(-1) + 20) / 60, 0, 1)
    lamp = np.maximum(lamp, np.hypot(x - 1078, y - 226) < 5)
    shape = np.max([lattice, mast, arm, panel, lamp], 0) * 255
    out = layer.copy()
    # The range already has everything below its own skyline.
    out[..., 3] = np.maximum(out[..., 3], shape)
    return out


def thin_woods(layer):
    """Between the branches, let the range behind show instead of taking its snow along."""
    out = layer.copy()
    light = layer[..., :3].mean(-1)
    for left, right, solid in WOODS:
        rows = np.arange(solid)[:, None]
        dark = np.clip((46 - light[:solid, left:right]) / 16, 0, 1)
        dark = np.maximum(dark, np.clip((rows - solid + 14) / 14, 0, 1))
        out[:solid, left:right, 3] = np.minimum(layer[:solid, left:right, 3], dark * 255)
    return out


def hollow(layer, front):
    """Flatten what the layer in front always covers. Nobody sees it, and the file gets much smaller."""
    hidden = np.arange(layer.shape[0])[:, None] > front[None, :] + 16
    layer = layer.copy()
    layer[..., :3][hidden] = (3, 20, 34)
    return layer


def cut(picture, points):
    """The part of the picture inside a traced outline."""
    numbers = [int(n) for n in points.split()]
    corners = [((x + SPARE_X) * 4, (y + SPARE_Y) * 4) for x, y in zip(numbers[::2], numbers[1::2])]
    mask = Image.new("L", (picture.shape[1] * 4, picture.shape[0] * 4))
    ImageDraw.Draw(mask).polygon(corners, fill=255)
    mask = mask.resize((picture.shape[1], picture.shape[0]), Image.LANCZOS)
    return np.dstack([picture, blur(np.asarray(mask).astype(float), 1)])


def without(picture, mask):
    """Fill what a layer in front covers with the colors around it, so no copy peeks out when the layers move."""
    keep = 1 - (np.asarray(image(mask).filter(ImageFilter.MaxFilter(11))) > 20).astype(float)
    # The wide blur reaches the middle of a big gap, and the narrow one keeps its edges true.
    wide, near = (blur(picture * keep[..., None], r) / np.maximum(blur(keep, r)[..., None], 1e-3) for r in (60, 9))
    trust = np.clip(blur(keep, 9) * 8, 0, 1)[..., None]
    fill = wide * (1 - trust) + near * trust
    return picture * keep[..., None] + fill * (1 - keep[..., None])


def close_up(name, banner, clean):
    """An app's spot in the picture as three layers, back to front."""
    left, top, size = CLOSE_UPS[name]
    scale = size / 640
    frame = (left - SPARE_X * scale, top - SPARE_Y * scale, left + size + SPARE_X * scale, top + (400 + SPARE_Y) * scale)

    def crop(source):
        close = source.resize((640 + 2 * SPARE_X, 400 + 2 * SPARE_Y), Image.LANCZOS, box=frame)
        return np.asarray(close).astype(float)

    picture = crop(banner)
    skyline = np.pad(snap(blur(picture[..., 0], 1.5), line(SNOW[name], picture.shape[1], SPARE_X, SPARE_Y), 14) + 2, 25, mode="edge")
    # The middle of the values around each point leaves out short jumps to a window or a crack.
    ground = below(picture, np.median(np.lib.stride_tricks.sliding_window_view(skyline, 51), -1))
    if name == "tonewatch":
        tower = add_tower(np.dstack([clean, np.zeros(clean.shape[:2])]), clean)
        return crop(image(without_tower(clean))), crop(image(tower)), ground
    if name != "bacnet-mqtt-gateway":
        subject = cut(picture, BOOK if name == "ha-docs" else SCREEN)
        return without(picture, subject[..., 3]), subject, ground
    # The box and its two lines are nearest, so take the lines off the wall and the rocks.
    red, green, blue = picture[..., 0], picture[..., 1], picture[..., 2]
    mint = np.clip((green - red - 35) / 35, 0, 1) * np.clip((green - 90) / 40, 0, 1) * np.clip((green - blue - 15) / 20, 0, 1) * (np.arange(len(picture))[:, None] > 190 + SPARE_Y)
    box = cut(picture, BOX)
    box[..., 3] = np.maximum(box[..., 3], mint * 255)
    bare = without(picture, box[..., 3])
    ground[..., :3] = bare
    return bare, ground, box


def main():
    banner = Image.open(ROOT / "assets" / "aurora.webp").convert("RGB")
    picture = np.asarray(banner).astype(float)
    width = banner.width
    light = blur(picture.mean(-1), 0.8)
    clean = untitled(picture)

    x = np.arange(width)
    # Snow is red as well as bright, and the aurora is not, so red tells them apart.
    snow = np.where(x > 520, blur(picture[..., 0], 0.8), light)
    peaks = snap(snow, line(RANGE, width))
    trees = first_dark(light, line(TREETOPS, width))
    # This ridge is a dark blue, not black, so follow its edge instead.
    ridge = snap(-light, line(TREETOPS, width) + 6, 9)
    trees = np.where((x > 940) & (x < 1168), ridge, trees)
    shore = line(SHORE, width)
    cabin = (x > 1230) & (x < 1790)
    shore = np.where(cabin, shore, snap(light, shore, 5))

    behind = np.minimum(trees, shore)
    for left, right, solid in WOODS:
        behind[left:right] = np.minimum(np.maximum(behind[left:right], solid), shore[left:right])

    OUT.mkdir(parents=True, exist_ok=True)
    layers = {"sky": hollow(without_tower(clean), peaks),
              "range": hollow(add_tower(below(clean, peaks), clean), behind),
              "forest": hollow(thin_woods(below(clean, trees)), shore),
              "cabin": below(clean, shore)}
    for name, layer in layers.items():
        image(layer).save(OUT / f"{name}.webp", quality=84, method=6)
    for name in CLOSE_UPS:
        for part, layer in zip(("back", "mid", "front"), close_up(name, banner, clean)):
            image(layer).save(OUT / f"{name}-{part}.webp", quality=82, method=6)
    banner.resize((1200, 499), Image.LANCZOS).save(OUT / "card.jpg", quality=86)


if __name__ == "__main__":
    main()
