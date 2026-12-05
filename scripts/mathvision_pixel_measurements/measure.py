"""Conservative image-only measurements of axis-aligned grids and tick runs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def runs(active):
    ends = np.flatnonzero(np.diff(np.r_[False, active, False]))
    return [(int(x), int(y)) for x, y in zip(ends[::2], ends[1::2])]


def midpoints(bands):
    return [(a + b - 1) // 2 for a, b in bands]


def regular(positions, minimum_intervals, tolerance, minimum_gap):
    if not minimum_intervals < len(positions) <= 27:
        return False
    d = np.diff(positions)
    median = np.median(d)
    return min(d) >= minimum_gap and max(abs(d - median)) <= max(2, median * tolerance)


def line_filter(dark, width, height):
    return cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((height, width), np.uint8))


def blobs(mask):
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    return [tuple(int(i) for i in b[:4]) for b in stats[1:]]


def cell_shades(gray, xs, ys):
    table = []
    for r0, r1 in zip(ys, ys[1:]):
        row = []
        for c0, c1 in zip(xs, xs[1:]):
            dx, dy = (c1-c0)//4, (r1-r0)//4
            interior = gray[r0+dy:r1-dy, c0+dx:c1-dx]
            low, med, high = np.percentile(interior, (10, 50, 90))
            shade = "?" if high-low > 28 else "L" if med >= 213 else "D" if med < 65 else "M"
            row.append(shade)
        table.append("".join(row))
    flattened = "".join(table)
    return table if "L" in flattened and any(x in flattened for x in "MD") else None


def grids(gray, dark, horizontal, vertical):
    h, w = dark.shape
    result = []
    for x, y, width, height in blobs(horizontal | vertical):
        if width < max(34, w * .18) or height < max(34, h * .18):
            continue
        xx, yy = slice(x, x+width), slice(y, y+height)
        xs = [x+i for i in midpoints(runs(np.mean(vertical[yy,xx] > 0, axis=0) >= .66))]
        ys = [y+i for i in midpoints(runs(np.mean(horizontal[yy,xx] > 0, axis=1) >= .66))]
        if not regular(xs, 2, .12, 9) or not regular(ys, 2, .12, 9):
            continue
        if min(xs[0]-x, ys[0]-y, x+width-1-xs[-1], y+height-1-ys[-1]) < 0:
            raise ValueError("Line outside its connected component")
        # Require the first and last dividers to explain the extent of the component.
        if xs[-1]-xs[0] < .88*width or ys[-1]-ys[0] < .88*height:
            continue
        if not .45 <= np.median(np.diff(xs)) / np.median(np.diff(ys)) <= 2.2:
            continue
        crossing = [(dark[max(0,r-2):r+3,max(0,c-2):c+3] != 0).any() for r in ys for c in xs]
        if np.mean(crossing) < .93:
            continue
        result.append({"kind":"grid", "x":xs, "y":ys, "shades":cell_shades(gray,xs,ys)})
    return sorted(result, key=lambda x:(x["y"][0],x["x"][0]))


def ticks(dark, horizontal, direction):
    h, w = dark.shape
    out = []
    for x, y, width, height in blobs(horizontal):
        if width < max(75, .38*w) or height > max(5, .035*width):
            continue
        above = dark[max(0,y-5):y,x:x+width] != 0
        below = dark[y+height:y+height+5,x:x+width] != 0
        bars = runs((above.sum(axis=0) >= 2) & (below.sum(axis=0) >= 2))
        if any(b-a > max(6, .018*width) for a,b in bars):
            continue
        coordinates = [x+i for i in midpoints(bars)]
        if not regular(coordinates, 5, .14, 5) or coordinates[-1]-coordinates[0] < width*.78:
            continue
        out.append({"kind":direction, "ticks":coordinates, "axis":y+(height-1)//2})
    return out


def measure(image):
    img = image.convert("L")
    img.thumbnail((1024,1024), Image.Resampling.LANCZOS)
    gray = np.array(img)
    h, w = gray.shape
    _, dark = cv2.threshold(gray, 175, 255, cv2.THRESH_BINARY_INV)
    horizontal = line_filter(dark, max(13, round(w*.12)), 1)
    vertical = line_filter(dark, 1, max(13, round(h*.12)))
    found = grids(gray, dark, horizontal, vertical)
    if not found:
        found = ticks(dark, horizontal, "horizontal_ticks") + ticks(dark.T, vertical.T, "vertical_ticks")
    return {"size":[w,h], "measurements":found} if 1 <= len(found) <= 4 else None


def describe(result):
    w, h = result["size"]
    lines = ["Pixel coordinates below use the original view ratio and top-left origin, x to the right and y downward."]
    for rec in result["measurements"]:
        if rec["kind"] == "grid":
            xs, ys = rec["x"], rec["y"]
            lines.append(f"A measured {len(ys)-1}-row by {len(xs)-1}-column rectangular grid. Its vertical lines are at x={xs} of {w}; horizontal lines are at y={ys} of {h}.")
            if rec["shades"]:
                lines.append("Approximate central cell tones by row top to bottom (L light, M mid-gray, D dark, ? variable): " + "/".join(rec["shades"]) + ".")
        else:
            horizontal = rec["kind"] == "horizontal_ticks"
            coordinate, axis = ("x", "y") if horizontal else ("y", "x")
            length = w if horizontal else h
            other = h if horizontal else w
            positions = rec["ticks"]
            lines.append(f"A measured sequence of {len(positions)} visible aligned marks spanning {len(positions)-1} equal gaps, at {coordinate}={positions} of {length}, near {axis}={rec['axis']} of {other}. This list contains measured crossing strokes. Associate printed labels with them by checking the picture.")
    return "\n".join(lines)


def measure_one(payload):
    root, item = payload
    with Image.open(root / item["images"][0]) as image:
        return item["id"], measure(image)


def prepare(run):
    cv2.setNumThreads(1)
    inputs = json.loads((run / "inputs.json").read_text())
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = dict(pool.map(measure_one, ((run, x) for x in inputs), chunksize=20))
    if len(rows) != 3040:
        raise ValueError("Incomplete image measurement coverage")
    eligible = {k:{**v,"description":describe(v)} for k,v in rows.items() if v is not None}
    (run / "measurements.json").write_text(json.dumps(eligible, indent=2) + "\n")
    print(f"Measured {len(eligible)} of {len(rows)} images.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    prepare(args.run)
