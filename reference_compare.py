#!/usr/bin/env python3
"""Compare actual GLB renders with reference silhouette masks.

This is deliberately a silhouette-only metric. It height-aligns the rendered
model to the reference's bottom anchor and reports raw scale ratios separately.
It does not claim that surface details or materials have passed.
"""
import argparse, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

VIEWS = {
    "front": "01_front.png",
    "back": "02_back.png",
    "left": "03_left.png",
    "right": "04_right.png",
}

def decode_mask(rows, size):
    im = Image.new("L", (size, size), 0)
    px = im.load()
    for y, runs in enumerate(rows):
        for start, length in runs:
            for x in range(start, start + length):
                px[x, y] = 255
    return im

def foreground(im, threshold=22):
    im = im.convert("RGB")
    w, h = im.size
    bg = im.getpixel((2, 2))
    src = im.load()
    mask = Image.new("L", (w, h), 0)
    dst = mask.load()
    t2 = threshold * threshold
    for y in range(h):
        for x in range(w):
            p = src[x, y]
            d2 = sum((p[k] - bg[k]) ** 2 for k in range(3))
            if d2 > t2:
                dst[x, y] = 255
    # Ignore isolated antialias specks at the image border.
    return mask

def bbox(mask):
    b = mask.getbbox()
    if not b:
        raise RuntimeError("No foreground found in render")
    return b

def align_to_reference(mask, model_box, ref_box, size):
    mx0, my0, mx1, my1 = model_box
    rx0, ry0, rx1, ry1 = ref_box
    model_h = my1 - my0
    ref_h = ry1 - ry0
    scale = ref_h / max(1.0, model_h)
    mcx = (mx0 + mx1) * 0.5
    rcx = (rx0 + rx1) * 0.5
    mbot = my1
    rbot = ry1
    # PIL affine transform maps output pixels back into source pixels.
    coeff = (1.0 / scale, 0.0, mcx - rcx / scale,
             0.0, 1.0 / scale, mbot - rbot / scale)
    return mask.transform((size, size), Image.Transform.AFFINE, coeff,
                          resample=Image.Resampling.NEAREST), scale

def metrics(ref_mask, model_mask):
    a = ref_mask.convert("1")
    b = model_mask.convert("1")
    ap = list(a.getdata())
    bp = list(b.getdata())
    inter = sum(1 for x, y in zip(ap, bp) if x and y)
    ar = sum(1 for x in ap if x)
    br = sum(1 for x in bp if x)
    union = ar + br - inter
    return {
        "iou": inter / max(1, union),
        "precision": inter / max(1, br),
        "recall": inter / max(1, ar),
        "reference_pixels": ar,
        "model_pixels": br,
        "intersection_pixels": inter,
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", required=True, help="Human_Peasant_review directory")
    p.add_argument("--reference", required=True, help="reference_silhouettes_96.json")
    p.add_argument("--out", required=True, help="output file prefix")
    a = p.parse_args()
    root = Path(a.root)
    ref = json.loads(Path(a.reference).read_text(encoding="utf-8"))
    size = int(ref["mask_resolution"][0])
    report = {
        "status": "REVIEW_REQUIRED",
        "metric_scope": "silhouette only; not facial, clothing, texture or artistic acceptance",
        "reference_source": ref["source"],
        "views": {},
    }
    panels = []
    for view, filename in VIEWS.items():
        model_path = root / filename
        if not model_path.is_file():
            raise FileNotFoundError(model_path)
        im = Image.open(model_path).convert("RGB")
        model_mask = foreground(im)
        mb = bbox(model_mask)
        rdata = ref["views"][view]
        rb = rdata["bbox"]
        ref_mask = decode_mask(rdata["rows"], size)
        aligned, scale = align_to_reference(model_mask, mb, rb, im.width)
        aligned_small = aligned.resize((size, size), Image.Resampling.NEAREST)
        result = metrics(ref_mask, aligned_small)
        mw = mb[2] - mb[0]; mh = mb[3] - mb[1]
        rw = rb[2] - rb[0]; rh = rb[3] - rb[1]
        result.update({
            "render": filename,
            "raw_model_bbox": list(mb),
            "reference_bbox": list(rb),
            "raw_width_ratio": mw / max(1, rw),
            "raw_height_ratio": mh / max(1, rh),
            "height_alignment_scale": scale,
            "status": "CLOSE_SILHOUETTE" if result["iou"] >= .90 else
                      "PARTIAL_MATCH" if result["iou"] >= .75 else "MAJOR_MISMATCH",
        })
        report["views"][view] = result
        # Red = reference only; green = model only; gold = overlap.
        ov = Image.new("RGB", (size, size), (38, 42, 48))
        rp = ref_mask.load(); mp = aligned_small.load(); op = ov.load()
        for y in range(size):
            for x in range(size):
                r = rp[x, y] > 0
                m = mp[x, y] > 0
                op[x, y] = (242, 78, 78) if r and not m else (
                    (72, 205, 132) if m and not r else (
                        (238, 206, 92) if r and m else (38, 42, 48)))
        panels.append((view, ov, result["iou"]))
    report["mean_iou"] = sum(v["iou"] for v in report["views"].values()) / len(report["views"])
    report["note"] = "IoU is computed after height/bottom alignment; raw ratios expose camera scale and width mismatch."
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    tile = 384
    sheet = Image.new("RGB", (tile * 2, (tile + 34) * 2), (232, 235, 239))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for i, (name, ov, score) in enumerate(panels):
        x = (i % 2) * tile
        y = (i // 2) * (tile + 34)
        sheet.paste(ov.resize((tile, tile), Image.Resampling.NEAREST), (x, y + 34))
        draw.text((x + 8, y + 7), f"{name.title()} silhouette | IoU {score:.3f}", fill=(24, 34, 46), font=font)
    sheet.save(out.with_name("reference_silhouette_overlay.jpg"), quality=94)
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
