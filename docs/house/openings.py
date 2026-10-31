# Find windows: white gaps between collinear outside walls.
import sys, json
import numpy as np
from PIL import Image, ImageDraw
src, wj, out_png, out_json = sys.argv[1:5]
g = np.asarray(Image.open(src).convert('L')).astype(int)
W = json.load(open(wj))
wins = []
for o in ('h', 'v'):
    ws = [w for w in W if (w['y1'] == w['y2']) == (o == 'h') and w['t'] >= 12]
    for a in ws:
        for b in ws:
            ca, cb = (a['y1'], b['y1']) if o == 'h' else (a['x1'], b['x1'])
            ea = max(a['x1'], a['x2']) if o == 'h' else max(a['y1'], a['y2'])
            sb = min(b['x1'], b['x2']) if o == 'h' else min(b['y1'], b['y2'])
            gap = sb - ea
            if abs(ca - cb) > 6 or not 25 <= gap <= 260: continue
            # nothing else of this wall line in between
            c = (ca + cb) / 2; t = min(a['t'], b['t'])
            lo, hi = int(c - t / 2 + 2), int(c + t / 2 - 2)
            reg = g[lo:hi, ea + 3:sb - 3] if o == 'h' else g[ea + 3:sb - 3, lo:hi]
            if reg.size == 0: continue
            white = (reg > 245).mean(); dark = (reg < 70).mean()
            if white > 0.55 and dark < 0.05:
                mid = (ea + sb) / 2
                x, y = (mid, c) if o == 'h' else (c, mid)
                wins.append(dict(x=round(x), y=round(y), length=int(gap), angle=0 if o == 'h' else 90))
# de-duplicate
seen, out = set(), []
for w in wins:
    k = (w['x'] // 5, w['y'] // 5)
    if k not in seen: seen.add(k); out.append(w)
im = Image.open(out_png).convert('RGB'); d = ImageDraw.Draw(im)
for w in out:
    l = w['length'] / 2
    pts = [(w['x'] - l, w['y']), (w['x'] + l, w['y'])] if w['angle'] == 0 else [(w['x'], w['y'] - l), (w['x'], w['y'] + l)]
    d.line(pts, fill=(0, 120, 255), width=8)
im.save(out_png)
json.dump(out, open(out_json, 'w'))
print(len(out), 'windows')
