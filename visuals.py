"""படங்கள்: பின்னணி + நகரும் பொருட்கள் (sprites).
AI: Pollinations (இலவசம்; POLLINATIONS_KEY இருந்தா பயன்படுத்தும்). தோல்வி/இணையம் இல்லன்னா procedural ஓவியம்."""
import hashlib, os, random, time, urllib.parse
import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280   # render.py இதை config-லிருந்து மாற்றும்
STYLE = {
    "kids": "cute colorful 2D cartoon illustration, children's storybook art, soft lighting, bright cheerful colors, no text",
    "general": "dark cinematic eerie digital illustration, moody fog, dramatic shadows, atmospheric horror, no gore, no text",
}
COMPOSE = " Vertical 9:16 composition, main focal point near the center, open empty space in the lower middle of the scene."
_last_call = [0.0]


def _get(url, timeout=120):
    # இலவச anonymous அடுக்கு ~15 வினாடிக்கு 1 கோரிக்கை; key இருந்தா வேகம் அதிகம்
    gap = 1.5 if os.environ.get("POLLINATIONS_KEY") else 16
    wait = gap - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    hdr = {"Authorization": f"Bearer {os.environ['POLLINATIONS_KEY']}"} if os.environ.get("POLLINATIONS_KEY") else {}
    try:
        return requests.get(url, headers=hdr, timeout=timeout)
    finally:
        _last_call[0] = time.time()


def _download(prompt, w, h, seed, path):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) +
           f"?width={w}&height={h}&seed={seed}&nologo=true&model=flux")
    for _ in range(2):
        try:
            r = _get(url)
            if r.ok and r.headers.get("content-type", "").startswith("image") and len(r.content) > 6000:
                open(path, "wb").write(r.content)
                return True
        except Exception:
            pass
    return False


def _gradient(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    a, b = np.array(top, float), np.array(bottom, float)
    return np.broadcast_to(a * (1 - t) + b * t, (H, W, 3)).astype("uint8").copy()


def _procedural_bg(kind, seed, path):
    rnd = random.Random(seed)
    k = W / 1080.0
    if kind == "kids":
        pal = rnd.choice([((120, 200, 255), (255, 235, 170)), ((255, 190, 140), (255, 240, 200)), ((150, 220, 200), (230, 250, 210))])
        hills = [(90, 190, 110), (60, 160, 90), (40, 130, 80)]
    else:
        pal = rnd.choice([((8, 8, 25), (40, 30, 70)), ((5, 15, 20), (30, 50, 60)), ((20, 5, 15), (70, 25, 45))])
        hills = [(18, 18, 30), (10, 10, 20), (4, 4, 10)]
    img = Image.fromarray(_gradient(*pal))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, r = int(rnd.randint(250, 830) * k), int(rnd.randint(250, 550) * k), int(rnd.randint(110, 160) * k)
    glow = (255, 245, 200) if kind != "kids" else (255, 220, 90)
    for q in range(6, 0, -1):
        d.ellipse([cx - r - q * 25 * k, cy - r - q * 25 * k, cx + r + q * 25 * k, cy + r + q * 25 * k], fill=glow + (12,))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=glow + (255,))
    for i, col in enumerate(hills):
        base = int((1150 + i * 220) * k * 1.0)
        pts = [(0, H)] + [(x, base + int(60 * k * np.sin(x / (170 * k) + rnd.random() * 6))) for x in range(0, W + 60, 60)] + [(W, H)]
        d.polygon(pts, fill=col + (255,))
        for _ in range(7 - i):
            tx = rnd.randint(0, W)
            ty = base + int(30 * k) + i * 10
            th = int((rnd.randint(180, 340) - i * 30) * k)
            d.rectangle([tx - 8 * k, ty - th, tx + 8 * k, ty], fill=col + (255,))
            d.ellipse([tx - 70 * k, ty - th - 90 * k, tx + 70 * k, ty - th + 60 * k], fill=col + (255,))
    # சாலை (புள்ளி நோக்கி)
    road = (45, 45, 55, 255) if kind != "kids" else (200, 180, 140, 255)
    d.polygon([(W * 0.47, H * 0.5), (W * 0.53, H * 0.5), (W * 0.95, H), (W * 0.05, H)], fill=road)
    img.save(path, quality=92)


def make_background(cfg, kind, character_sheet, scene_prompt, seed, path):
    if cfg["image"]["provider"] == "pollinations":
        full = f"{scene_prompt}. {character_sheet}. {STYLE[kind]}.{COMPOSE}"
        if _download(full, W, H, seed, path):
            Image.open(path).convert("RGB").resize((W, H)).save(path, quality=92)
            return path
        print("  AI பின்னணி கிடைக்கல -> procedural")
    _procedural_bg(kind, seed, path)
    return path


# ---------------- sprites ----------------
def _key_green(im):
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = g - np.maximum(r, b)
    alpha = np.clip((70 - green) / 50.0, 0, 1)
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), 1.0)
    g2 = np.minimum(g, np.maximum(r, b) + 10)  # பச்சை ஒளிவீச்சு நீக்கு
    rgb = np.stack([r, g2, b], -1).clip(0, 255).astype(np.uint8)
    out = np.dstack([rgb, (alpha * 255).astype(np.uint8)])
    return out


def _crop(rgba):
    ys, xs = np.where(rgba[..., 3] > 40)
    if len(xs) < 50:
        return None
    return rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _proc_sprite(kind, prompt, kidstyle):
    import sprites
    return sprites.draw(kind, prompt, kidstyle)


def make_sprite(cfg, kind, prompt, kidstyle, seed, path):
    """RGBA numpy (RGBA வரிசை) திருப்பும்."""
    if cfg["image"]["provider"] == "pollinations":
        extra = {"bus": "three-quarter front view, detailed, volumetric", "ghost": "translucent glowing white ghost",
                 "doll": "creepy porcelain doll" if not kidstyle else "cute toy doll"}.get(kind, "")
        full = (f"{prompt}, {extra}, single object, centered, full view, isolated on a plain flat pure bright green (#00FF00) "
                f"background, no ground, no shadow, no text, " +
                ("cute 3D rendered cartoon character, Pixar style, soft shading" if kidstyle else "dark moody 3D render, cinematic lighting"))
        if _download(full, 512, 512, seed, path):
            rgba = _crop(_key_green(Image.open(path)))
            if rgba is not None and (rgba[..., 3] > 200).mean() < 0.85:
                return rgba
        print("  AI sprite கிடைக்கல -> procedural")
    return np.asarray(_proc_sprite(kind, prompt, kidstyle).convert("RGBA")).copy()
