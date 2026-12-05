"""Mark verified straight ink runs or the positions of measured regular divisions."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


COLORS = ["#006ab4", "#ad3388", "#008367", "#cc5411", "#7c55b0", "#1c838e"]
MARGIN = 32


def supported_segments(rgb):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    h, w = gray.shape
    if min(w, h) < 20:
        return []
    dark = (gray < 170) & (np.ptp(rgb, axis=2) < 65)
    lines = cv2.createLineSegmentDetector().detect(gray)[0]
    accepted = []
    if lines is None:
        return accepted
    candidates = sorted(lines.reshape(-1,4), key=lambda line: -float(np.linalg.norm(line[2:] - line[:2])))
    for source in candidates:
        p, q = source[:2], source[2:]
        length = np.linalg.norm(q-p)
        if length < max(22, max(w,h)*.07):
            break
        normal = np.array([p[1]-q[1],q[0]-p[0]]) / length
        points = np.linspace(p,q,round(length)+1)

        def sample(points):
            xs, ys = np.rint(points).astype(int).T
            return dark[np.clip(ys,0,h-1),np.clip(xs,0,w-1)]

        # Detect the centre of the stroke, not just either edge of a filled area.
        offsets = [0,1,-1,2,-2,3,-3]
        offset = max(offsets, key=lambda d: sample(points+d*normal).mean())
        points += offset*normal
        hits = sample(points)
        missing = np.flatnonzero(~hits)
        if hits.mean() < .96 or any(len(group) > 2 for group in np.split(missing, np.where(np.diff(missing)>1)[0]+1)):
            continue
        if np.mean(~sample(points-5*normal) & ~sample(points+5*normal)) < .73:
            continue
        ends = points[[0,-1]]
        if any(min(np.linalg.norm(old-ends,axis=1).max(),np.linalg.norm(old[::-1]-ends,axis=1).max()) < max(7,.06*length) for old in accepted):
            continue
        accepted.append(ends)
        if len(accepted)==12:
            break
    return [np.rint(x).astype(int).tolist() for x in accepted]


def make_pair(source, measurement=None):
    original_size = source.size
    scale = 800 / max(original_size)
    size = tuple(max(1,round(v*scale)) for v in original_size)
    source = source.convert("RGB").resize(size, Image.Resampling.LANCZOS)
    w,h = size
    base = Image.new("RGB",(max(150,w+2*MARGIN),max(150,h+2*MARGIN)),"white")
    base.paste(source,(MARGIN,MARGIN))
    marked = base.copy()
    draw = ImageDraw.Draw(marked)
    meta = {"segments":[], "ruler":[]}
    # Give a single detected axis/grid room for unambiguous ordinal guides.
    if measurement and len(measurement["measurements"])==1:
        rec = measurement["measurements"][0]
        sx,sy = np.array(size)/measurement["size"]
        font = ImageFont.load_default(size=13)
        def ordinal(x,y,label):
            draw.text((x+MARGIN,y+MARGIN),str(label),fill=COLORS[0],font=font,anchor="mm")
            meta["ruler"].append([round(x,1),round(y,1),label])
        if rec["kind"]=="grid":
            for axis, positions, factor in [("x",rec["x"],sx),("y",rec["y"],sy)]:
                for i,(lo,hi) in enumerate(zip(positions,positions[1:]),1):
                    mid=(lo+hi)*factor/2
                    if axis=="x":
                        ordinal(mid,-15,i)
                    else:
                        ordinal(-15,mid,i)
        else:
            horizontal=rec["kind"]=="horizontal_ticks"
            for i, v in enumerate(rec["ticks"]):
                if horizontal:
                    ordinal(v*sx,-15,i)
                else:
                    ordinal(-15,v*sy,i)
    if not meta["ruler"]:
        for i, segment in enumerate(supported_segments(np.array(source))):
            pts=[(MARGIN+x,MARGIN+y) for x,y in segment]
            draw.line(pts,fill=COLORS[i%len(COLORS)],width=2)
            for x,y in pts:
                draw.ellipse((x-2,y-2,x+2,y+2),fill=COLORS[i%len(COLORS)])
            meta["segments"].append(segment)
    return base, marked, meta


def prepare_one(args):
    run,item,measure=args
    with Image.open(run/item["images"][0]) as src:
        base,marked,meta=make_pair(src,measure)
    assert base.size==marked.size
    changed=base.tobytes()!=marked.tobytes()
    assert changed==bool(meta["ruler"] or meta["segments"])
    for arm,img in [("plain",base),("trace",marked)]:
        if arm=="plain" or changed:
            img.save(run/"guides"/f"{item['id']}-{arm}.png")
    return item["id"],meta


def prepare(run):
    inputs=json.loads((run/"inputs.json").read_text())
    measurements=json.loads((run/"measurements.json").read_text())
    cv2.setNumThreads(1)
    with ProcessPoolExecutor(max_workers=8) as pool:
        results=dict(pool.map(prepare_one,((run,i,measurements.get(i["id"])) for i in inputs),chunksize=8))
    assert len(results)==len(inputs)==3040
    (run/"features.json").write_text(json.dumps(results))
    sample=sorted(results,key=lambda k:sha256(f"guide-smoke|{k}".encode()).digest())
    # Exercise both guide types plus the identical-input branch if available.
    groups=[[k for k in sample if results[k][field]] for field in ("segments","ruler")]
    blank=[k for k in sample if not any(results[k].values())]
    smoke=list(dict.fromkeys([*(g[0] for g in groups if g),*blank[:1],*sample[:16]]))[:16]
    (run/"smoke_ids.json").write_text(json.dumps(smoke))
    print("items, line, ordinal, identity",len(results),*(len(g) for g in groups),len(blank))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    prepare(p.parse_args().run)
