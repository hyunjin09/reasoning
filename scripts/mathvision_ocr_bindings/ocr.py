"""Extract stable OCR tokens and bind their boxes to source grid or tick coordinates."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess

from PIL import Image, ImageOps


TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9./°:+-]{0,11}")
CONFIDENCE = 52


def tesseract(run, image):
    root = run / "ocr_runtime/root/usr"
    data = root / "share/tesseract-ocr/4.00/tessdata"
    command = [str(root / "bin/tesseract"), "stdin", "stdout", "--tessdata-dir", str(data), "--psm", "11", "--oem", "1", "-l", "eng", "tsv"]
    env = dict(os.environ, LD_LIBRARY_PATH=str(root / "lib/x86_64-linux-gnu"), OMP_THREAD_LIMIT="1")
    buf = io.BytesIO()
    image.save(buf, format="PNG", dpi=(300,300))
    completed = subprocess.run(command, input=buf.getvalue(), capture_output=True, check=True, env=env, timeout=30)
    out = []
    for row in csv.DictReader(io.StringIO(completed.stdout.decode()), delimiter="\t"):
        if row["level"] != "5" or not row.get("text"):
            continue
        text = row["text"].strip("()[]{}?,;")
        conf = float(row["conf"])
        if not TOKEN.fullmatch(text) or conf < CONFIDENCE:
            continue
        x, y, w, h = [int(row[k]) for k in ("left","top","width","height")]
        out.append({"text":text,"x":(x+w/2)/image.width,"y":(y+h/2)/image.height,"confidence":conf})
    return out


def stable_words(first, second):
    used = set()
    matched = []
    for a in first:
        matches = [(abs(a["x"]-b["x"]) + abs(a["y"]-b["y"]), i) for i,b in enumerate(second)
                   if i not in used and a["text"]==b["text"] and abs(a["x"]-b["x"])<=.018 and abs(a["y"]-b["y"])<=.018]
        if not matches:
            continue
        _, i = min(matches)
        used.add(i)
        b = second[i]
        matched.append({"text":a["text"],"x":(a["x"]+b["x"])/2,"y":(a["y"]+b["y"])/2,"confidence":min(a["confidence"],b["confidence"])})
    ranked = sorted(matched,key=lambda r:(not(any(c.isdigit() for c in r["text"]) or len(r["text"])==1),-r["confidence"]))[:36]
    return sorted(ranked, key=lambda r:(r["text"],r["x"],r["y"]))


def cell_index(positions, value):
    for i,(a,b) in enumerate(zip(positions,positions[1:]),1):
        padding=.08*(b-a)
        if a+padding <= value <= b-padding:
            return i
    return None


def position(word, geometry):
    x, y = word["x"], word["y"]
    normalized = f"at ({round(100*x)},{round(100*y)})"
    if geometry is None:
        return normalized
    w,h = geometry["size"]
    px,py = x*w,y*h
    mapped = []
    for i,r in enumerate(geometry["measurements"],1):
        if r["kind"] == "grid":
            col,row = cell_index(r["x"],px),cell_index(r["y"],py)
            if row is not None and col is not None:
                mapped.append(f"grid {i}, row {row}, column {col}")
        else:
            along, across = (px,py) if r["kind"] == "horizontal_ticks" else (py,px)
            ticks = r["ticks"]
            gap = (ticks[-1]-ticks[0])/(len(ticks)-1)
            index = min(range(len(ticks)), key=lambda j:abs(ticks[j]-along))
            if abs(ticks[index]-along) <= .34*gap and abs(r["axis"]-across) <= 1.1*gap:
                mapped.append(f"mark run {i}, near mark {index} from first (zero-based)")
    return normalized + (f" [{'; '.join(mapped)}]" if mapped else "")


def scan(payload):
    run, item, geometry = payload
    with Image.open(run / item["images"][0]) as source:
        base = source.convert("L")
    views = []
    for limit, contrast in ((1350,False),(1750,True)):
        w,h = base.size
        scale = min(3.5 if contrast else 3, limit/max(w,h))
        im = base.resize((max(1,round(scale*w)),max(1,round(scale*h))),Image.Resampling.LANCZOS)
        views.append(tesseract(run, ImageOps.autocontrast(im,cutoff=.2) if contrast else im))
    words = stable_words(*views)
    anchors = sum(len(r["text"])==1 or any(c.isdigit() for c in r["text"]) for r in words)
    if len(words) < 3 or anchors < 2:
        return item["id"], None
    flat = "\n".join(f"- {r['text']}" for r in words)
    bound = "\n".join(f"- {r['text']} {position(r,geometry)}" for r in words)
    return item["id"],{"words":words,"flat":flat,"bound":bound,"geometry":geometry}


def main(run, reference):
    geometry = json.loads((reference/"measurements.json").read_text())
    inputs = json.loads((run/"inputs.json").read_text())
    with ThreadPoolExecutor(max_workers=12) as ex:
        data = dict(ex.map(scan,((run,x,geometry.get(x["id"])) for x in inputs)))
    if len(data) != 3040:
        raise ValueError("Incomplete OCR traversal")
    eligible = {key:value for key,value in data.items() if value is not None}
    (run/"ocr.json").write_text(json.dumps(eligible,indent=2,ensure_ascii=False)+"\n")
    print(f"OCR gate accepted {len(eligible)} of {len(data)} images, {sum(v['geometry'] is not None for v in eligible.values())} also have measured layouts.",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("reference",type=Path)
    a = parser.parse_args()
    main(a.run,a.reference)
