"""Render equal-size comparison sheets from the unmodified source image."""

from PIL import Image, ImageOps


ARMS = ("global_1", "global_2", "local_x", "local_y")
SEEDS = {"global_1": 271, "global_2": 389, "local_x": 271, "local_y": 389}
CAP = 40448
PANEL = 576
STATEMENT = """

The first image is the whole original problem. The second image shows two views of the same original picture. Use the first image to establish the overall layout and use the views to check details such as attachment of labels, endpoints, gaps and small intersections. A detail view can show material also visible in the other view; count objects in the original picture once. Solve the original problem in its specified answer format.
"""


def bounds_for(image, axis):
    w, h = image.size
    ink = ImageOps.grayscale(image).point(lambda x: 255 if x < 226 else 0)
    bbox = ink.getbbox() or (0, 0, w, h)
    x0, y0, x1, y1 = bbox
    if x1 - x0 < 12 or y1 - y0 < 12:
        bbox = (0, 0, w, h)
        x0, y0, x1, y1 = bbox
    dx, dy = round((x1-x0)*.06), round((y1-y0)*.06)
    x0, y0 = max(0,x0-dx), max(0,y0-dy)
    x1, y1 = min(w,x1+dx), min(h,y1+dy)
    if axis == "x":
        m1, m2 = x0 + round(.66*(x1-x0)), x0 + round(.34*(x1-x0))
        return ((x0,y0,m1,y1),(m2,y0,x1,y1))
    if axis == "y":
        m1, m2 = y0 + round(.66*(y1-y0)), y0 + round(.34*(y1-y0))
        return ((x0,y0,x1,m1),(x0,m2,x1,y1))
    return ((0,0,w,h),(0,0,w,h))


def render(image, axis):
    positions = bounds_for(image, axis)
    canvas = Image.new("RGB", (PANEL * 2, PANEL), (245, 245, 245))
    for i, box in enumerate(positions):
        scale = ImageOps.contain(image.crop(box), (PANEL-24,PANEL-24), Image.Resampling.LANCZOS)
        canvas.paste(scale, (i*PANEL+(PANEL-scale.width)//2,(PANEL-scale.height)//2))
    return canvas, positions
