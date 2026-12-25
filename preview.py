"""stills: python preview.py making:chocolate:5:0.5 story:kids:1:0.4 ... -> outputs/preview/sheet.jpg (புதிய தோற்றத்தை சீக்கிரம் பார்க்க)"""
import os, sys, time, traceback
import cv2, numpy as np
from bl import core
from products import PRODUCTS

out = "outputs/preview"; os.makedirs(out, exist_ok=True); T = []
W, H, S = int(os.environ.get("PW", 540)), int(os.environ.get("PH", 960)), int(os.environ.get("PS", 24))
for k, a in enumerate(sys.argv[1:]):
    kind, name, i, t = a.split(":"); i, t = int(i), float(t); f = f"{out}/{k:02d}_{kind}_{name}_{i}.jpg"; t0 = time.time()
    try:
        core.reset(W, H, S)
        if kind == "making":
            from bl import making
            sh, p, _ = PRODUCTS[name][2][i]; up = making.SHOTS[sh](p); label = f"{name} {i} {sh}"
        elif kind in ("evolve", "nature"):
            from bl import evolve
            import topics
            sh, p, _ = (topics.EVOLVE if kind == "evolve" else topics.NATURE)[name][2][i]; up = evolve.SHOTS[sh](p); label = f"{name} {i} {p.get('model', sh)}"
        else:
            from bl import story
            from demo_stories import DEMO
            up = story.build(DEMO[name]["scenes"][i]["scene3d"], name == "kids", 7, 7.0); label = f"{name} {i}"
        t1 = time.time(); up(t, t * 7.0); core.render(os.path.abspath(f)); t2 = time.time()
        im = cv2.imread(f); im = cv2.resize(im, (540, 960)); cv2.putText(im, f"{label} b{t1-t0:.0f}s r{t2-t1:.0f}s", (8, 24), 0, 0.6, (0, 255, 255), 2); T.append(im); print(label, f"build {t1-t0:.1f}s render {t2-t1:.1f}s", flush=True)
    except Exception:
        print("FAIL", a); traceback.print_exc()
if T:
    while len(T) % 4: T.append(np.zeros_like(T[0]))
    cv2.imwrite(f"{out}/sheet.jpg", np.vstack([np.hstack(T[j:j + 4]) for j in range(0, len(T), 4)]), [1, 88])
