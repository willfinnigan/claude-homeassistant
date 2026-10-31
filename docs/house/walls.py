# Trace axis-aligned walls (thick dark bands) from a floor plan image.
import sys, json
import numpy as np
from PIL import Image, ImageDraw

def runs(row, minlen):
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
    s, e = np.where(d == 1)[0], np.where(d == -1)[0]
    return [(a, b) for a, b in zip(s, e) if b - a >= minlen]

def bands(mask, minlen=30, tol=3, minh=5, maxh=30):
    """Rectangles of rows sharing (almost) the same dark run: horizontal walls."""
    open_, done = [], []
    for y in range(mask.shape[0]):
        nxt = []
        for a, b in runs(mask[y], minlen):
            for r in open_:
                if abs(r['a'] - a) <= tol and abs(r['b'] - b) <= tol:
                    r['y1'] = y; r['a'] = min(r['a'], a); r['b'] = max(r['b'], b)
                    nxt.append(r); open_.remove(r); break
            else:
                nxt.append({'a': a, 'b': b, 'y0': y, 'y1': y})
        done += open_; open_ = nxt
    done += open_
    out = []
    for r in done:
        h = r['y1'] - r['y0'] + 1
        if minh <= h <= maxh:
            out.append((r['a'], r['b'], (r['y0'] + r['y1'] + 1) / 2, h))
    return out

def merge(bs):
    """Join parallel bands of one thick wall that were split by uneven ends."""
    bs = [list(b) for b in bs]
    changed = True
    while changed:
        changed = False
        for i in range(len(bs)):
            for j in range(i + 1, len(bs)):
                a1, b1, c1, t1 = bs[i]; a2, b2, c2, t2 = bs[j]
                if abs(c1 - c2) <= (t1 + t2) / 2 + 1 and min(b1, b2) - max(a1, a2) > 10:
                    lo = min(c1 - t1 / 2, c2 - t2 / 2); hi = max(c1 + t1 / 2, c2 + t2 / 2)
                    bs[i] = [min(a1, a2), max(b1, b2), (lo + hi) / 2, hi - lo]
                    del bs[j]; changed = True; break
            if changed: break
    return [tuple(b) for b in bs]

def trace(path):
    g = np.asarray(Image.open(path).convert('L'))
    m = g < 70
    hz = [('h', a, b, c, t) for a, b, c, t in merge(bands(m))]
    vt = [('v', a, b, c, t) for a, b, c, t in merge(bands(m.T))]
    walls = []
    # Snap each end to the centreline of a perpendicular wall it runs into
    def snap(end, along, others, sign):
        for _, a, b, c, t in others:
            if a - 2 <= along <= b + 2 and abs(c - end) <= t / 2 + 3:
                return c
        return end
    for _, a, b, c, t in hz:
        x1 = snap(a, c, vt, 1); x2 = snap(b, c, vt, -1)
        walls.append((x1, c, x2, c, t))
    for _, a, b, c, t in vt:
        y1 = snap(a, c, hz, 1); y2 = snap(b, c, hz, -1)
        walls.append((c, y1, c, y2, t))
    return walls

if __name__ == '__main__':
    src, out_png, out_json = sys.argv[1:4]
    w = trace(src)
    im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im)
    for x1, y1, x2, y2, t in w:
        d.line([(x1, y1), (x2, y2)], fill=(255, 0, 0), width=4)
    im.save(out_png)
    json.dump([dict(x1=round(x1), y1=round(y1), x2=round(x2), y2=round(y2), t=int(t)) for x1, y1, x2, y2, t in w], open(out_json, 'w'))
    print(len(w), 'walls')
