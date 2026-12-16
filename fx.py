"""இலவச 2.5D அனிமேஷன் எஞ்சின் (CPU மட்டும்): நகரும் பொருட்கள் (sprites), மின்னும் விளக்குகள், பனி, மின்னல்,
கேமரா நகர்வு/குலுக்கல். ஒவ்வொரு காட்சியின் 'fx' விவரத்தை LLM தரும்; இங்கே பிரேம் பிரேமா வரையப்படும்."""
import math, random, subprocess
import cv2
import numpy as np


def _ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _hex(h):
    try:
        h = h.lstrip("#")
        return (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))  # BGR
    except Exception:
        return (176, 243, 255)


def _num(d, k, default, lo=-10, hi=10):
    try:
        return min(max(float(d.get(k, default)), lo), hi)
    except Exception:
        return default


_GLOW = {}


def _glow(sz):
    sz = max(8, int(sz))
    if sz not in _GLOW:
        y, x = np.mgrid[-1:1:complex(sz), -1:1:complex(sz)]
        d = np.sqrt(x * x + y * y)
        _GLOW[sz] = (np.clip(1 - d, 0, 1) ** 2).astype(np.float32)
    return _GLOW[sz]


def _add_glow(frame, cx, cy, radius, color, inten):
    if inten <= 0.01 or radius < 4:
        return
    H, W = frame.shape[:2]
    sz = int(radius * 2)
    x0, y0 = int(cx - radius), int(cy - radius)
    x1, y1 = x0 + sz, y0 + sz
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1c <= x0c or y1c <= y0c:
        return
    g = _glow(sz)[sy0:sy0 + (y1c - y0c), sx0:sx0 + (x1c - x0c)]
    roi = frame[y0c:y1c, x0c:x1c].astype(np.float32)
    roi += g[..., None] * np.array(color, np.float32) * (inten * 0.85)
    frame[y0c:y1c, x0c:x1c] = np.clip(roi, 0, 255).astype(np.uint8)


def _shadow(frame, cx, cy, w, h):
    H, W = frame.shape[:2]
    x0, x1 = max(0, int(cx - w * 0.6)), min(W, int(cx + w * 0.6))
    y0, y1 = max(0, int(cy + h * 0.5 - h * 0.14)), min(H, int(cy + h * 0.5 + h * 0.12))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    m = np.zeros((y1 - y0, x1 - x0), np.float32)
    cv2.ellipse(m, (int(cx) - x0, int(cy + h * 0.5 - 0.01 * h) - y0), (max(2, int(w * 0.40)), max(3, int(h * 0.05))), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), max(2.0, w * 0.03))[..., None] * 0.55
    roi = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (roi * (1 - m)).astype(np.uint8)


def _blend_sprite(frame, spr, cx, cy, width_px, opacity, angle=0.0, shadow=False):
    if opacity <= 0.01 or width_px < 3:
        return None
    h0, w0 = spr.shape[:2]
    w = int(width_px)
    h = max(2, int(w * h0 / w0))
    s = cv2.resize(spr, (w, h), interpolation=cv2.INTER_AREA if w < w0 else cv2.INTER_LINEAR)
    if shadow:
        _shadow(frame, cx, cy, w, h)
    ow, oh = w, h
    if abs(angle) > 0.05:
        d = int(math.hypot(w, h)) + 2
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        M[0, 2] += d / 2 - w / 2
        M[1, 2] += d / 2 - h / 2
        s = cv2.warpAffine(s, M, (d, d), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        w = h = d
    H, W = frame.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    x1, y1 = x0 + w, y0 + h
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1c <= x0c or y1c <= y0c:
        return (cx, cy, ow, oh)
    part = s[sy0:sy0 + (y1c - y0c), sx0:sx0 + (x1c - x0c)]
    a = (part[..., 3:4].astype(np.float32) / 255.0) * opacity
    roi = frame[y0c:y1c, x0c:x1c].astype(np.float32)
    frame[y0c:y1c, x0c:x1c] = (roi * (1 - a) + part[..., :3].astype(np.float32) * a).astype(np.uint8)
    return (cx, cy, ow, oh)


_FG = {}


def _fg_layer(W, H, horror, seed):
    """முன்புற நிழல் மரக்கிளைகள்/புதர்கள் — கேமராவை விட வேகமா நகர்ந்து ஆழம் தரும்"""
    key = (W, H, horror, seed % 4)
    if key in _FG:
        return _FG[key]
    from PIL import Image, ImageDraw, ImageFilter
    rnd = random.Random(seed % 4 + 7)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (5, 6, 10, 255) if horror else (28, 105, 55, 255)
    col2 = (10, 12, 18, 255) if horror else (40, 135, 70, 255)
    for side in (0, 1):
        sx = (lambda x: x) if side == 0 else (lambda x: W - x)
        tw = int(W * rnd.uniform(0.05, 0.09))
        if horror:   # வளைந்த மரத்தண்டு + கிளைகள்
            d.polygon([(sx(0), 0), (sx(tw), 0), (sx(tw * 0.7), H * 0.62), (sx(0), H * 0.7)], fill=col)
            for k in range(4):
                y = H * (0.08 + 0.13 * k + rnd.random() * 0.05)
                ln = W * rnd.uniform(0.18, 0.34)
                d.line([(sx(tw * 0.8), y), (sx(tw + ln * 0.5), y - H * 0.03), (sx(tw + ln), y - H * 0.07 - rnd.random() * H * 0.03)],
                       fill=col2, width=int(W * 0.012))
        else:        # இலைக்கொத்துகள்
            for k in range(7):
                cx = sx(rnd.randint(0, int(W * 0.1)))
                cy = H * (0.04 + 0.1 * k) + rnd.randint(-20, 20)
                r = W * rnd.uniform(0.07, 0.13)
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col if k % 2 else col2)
    im = im.filter(ImageFilter.GaussianBlur(2.2 if horror else 1.2))
    arr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGBA2BGRA)
    _FG[key] = arr
    return arr


def _fog_texture(W, H, seed):
    rng = np.random.RandomState(seed)
    n = rng.rand(max(2, H // 24), max(2, (W * 2) // 24)).astype(np.float32)
    n = cv2.resize(n, (W * 2, H), interpolation=cv2.INTER_CUBIC)
    n = cv2.GaussianBlur(n, (0, 0), 28)
    n = (n - n.min()) / (n.max() - n.min() + 1e-6)
    vert = np.clip(1.3 - np.abs(np.linspace(0, 1, H) - 0.72) * 2.2, 0, 1)[:, None].astype(np.float32)
    return n * vert


def _light_series(mode, n, fps, rng):
    t = np.arange(n) / fps
    if mode == "flicker":
        v = np.empty(n, np.float32)
        i = 0
        while i < n:
            run = rng.randint(1, 5)
            val = 0.08 if rng.random() < 0.22 else rng.uniform(0.65, 1.0)
            v[i:i + run] = val
            i += run
        return v
    if mode == "pulse":
        return (0.55 + 0.45 * np.sin(2 * np.pi * 1.1 * t)).astype(np.float32)
    if mode == "grow":
        return np.array([_ease(x / max(1, n - 1)) for x in range(n)], np.float32)
    return np.ones(n, np.float32)


def render_scene(bg_bgr, sprites_rgba, fx, dur, fps, caption_rgba, out_path, mp3, kind, seed=0, preview_frames=None):
    """bg_bgr: HxWx3 uint8. sprites_rgba: list[np.uint8 HxWx4 (RGBA)] — fx['sprites'][i] உடன் ஒத்தது.
    ffmpeg-க்கு நேரடியாக பிரேம்களை அனுப்பி out_path (mp4) உருவாக்கும். preview_frames=[இடைவெளி] இருந்தா பிரேம்களை திருப்பும்."""
    H, W = bg_bgr.shape[:2]
    n = max(2, int(dur * fps))
    rng = random.Random(seed)
    horror = kind != "kids"

    cam = fx.get("camera") or {}
    move = cam.get("move", "push")
    focus = cam.get("focus", [0.5, 0.55])
    try:
        fxp, fyp = float(focus[0]) * W, float(focus[1]) * H
    except Exception:
        fxp, fyp = W * 0.5, H * 0.55
    amt = _num(cam, "amount", 0.16, 0.0, 0.5)
    base = 1.07

    sprites = fx.get("sprites") or []
    lights = fx.get("lights") or []
    light_series = [_light_series(l.get("mode", "steady"), n, fps, rng) for l in lights]
    fog_on = bool(fx.get("fog", horror))
    fog_tex = _fog_texture(W, H, seed) if fog_on else None
    fog_col = np.array([200, 205, 215] if horror else [255, 255, 255], np.float32)
    flashes = [float(x) for x in (fx.get("lightning") or [])] if isinstance(fx.get("lightning"), list) else (
        [0.5] if fx.get("lightning") else [])
    dark_flick = bool(fx.get("darkness_flicker", False))
    dark_series = _light_series("flicker", n, fps, rng) if dark_flick else None

    vig = None
    if horror:
        yy, xx = np.mgrid[-1:1:complex(H), -1:1:complex(W)]
        vig = np.clip(1.0 - 0.55 * (xx ** 2 * 0.9 + yy ** 2 * 0.7), 0.25, 1.0).astype(np.float32)[..., None]

    cap = cv2.cvtColor(caption_rgba, cv2.COLOR_RGBA2BGRA)
    cap_a = cap[..., 3:4].astype(np.float32) / 255.0
    cap_pre = (cap[..., :3].astype(np.float32) * cap_a).astype(np.uint8)
    inv_a = np.repeat(((1 - cap_a) * 255).astype(np.uint8), 3, axis=2)

    if preview_frames is None:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pixel_format", "bgr24",
               "-video_size", f"{W}x{H}", "-framerate", str(fps), "-i", "pipe:0", "-i", mp3,
               "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{dur:.2f}",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-ar", "44100", "-ac", "2", out_path]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    else:
        proc, previews = None, []

    for fi in range(n):
        t = fi / max(1, n - 1)
        world = bg_bgr.copy()
        centers = []
        # --- பொருட்கள் (sprites) ---
        for si, sp in enumerate(sprites):
            if si >= len(sprites_rgba):
                centers.append(None)
                continue
            fr, to = sp.get("from") or {}, sp.get("to") or sp.get("from") or {}
            s0, s1 = _num(sp, "start", 0.0, 0, 1), _num(sp, "end", 1.0, 0, 1)
            k = _ease((t - s0) / max(1e-3, s1 - s0))
            x = (_num(fr, "x", 0.5, -0.5, 1.5) * (1 - k) + _num(to, "x", 0.5, -0.5, 1.5) * k) * W
            y = (_num(fr, "y", 0.7, -0.5, 1.5) * (1 - k) + _num(to, "y", 0.7, -0.5, 1.5) * k) * H
            sc = (_num(fr, "scale", 0.2, 0.01, 2) * (1 - k) + _num(to, "scale", 0.2, 0.01, 2) * k) * W
            kindname = sp.get("kind", "generic")
            motion = sp.get("motion") or {"ghost": "float", "doll": "tilt", "bus": "drive"}.get(kindname, "none")
            tt = t * dur
            ang = 0.0
            shim = 1.0
            if motion == "hop":
                y -= abs(math.sin(tt * 5.0)) * 0.035 * H * (0.4 + sc / W)
                ang = math.sin(tt * 5.0) * 3
            elif motion == "bob":
                y -= math.sin(tt * 6.0) * 0.008 * H
            elif motion == "run":
                y -= abs(math.sin(tt * 7.5)) * 0.014 * H
                ang = math.sin(tt * 7.5) * 3
            elif motion == "float":
                y -= (math.sin(tt * 2.2) * 0.018 + 0.015) * H
                x += math.sin(tt * 1.3) * 0.012 * W
                ang = math.sin(tt * 1.6) * 4
                shim = 0.8 + 0.2 * math.sin(tt * 3.1 + 1)
            elif motion == "sway":
                ang = math.sin(tt * 3.0) * 5
            elif motion == "drive":
                y += math.sin(tt * 38) * 0.0025 * H
                ang = math.sin(tt * 9) * 0.7
            elif motion == "wobble":
                sc *= 1 + 0.04 * math.sin(tt * 6)
                ang = math.sin(tt * 5) * 3
            elif motion == "tilt":
                ang = -14 * _ease(t) + math.sin(tt * 2) * 1.5
            fade = sp.get("fade") or [1, 1]
            try:
                op = float(fade[0]) * (1 - t) + float(fade[1]) * t
            except Exception:
                op = 1.0
            op *= shim
            op = min(op, min(1.0, t * 8 + 0.15)) if sp.get("fade_in", False) else op
            shadow = bool(sp.get("shadow", kindname not in ("ghost", "eyes")))
            centers.append(_blend_sprite(world, sprites_rgba[si], x, y, sc, op, ang, shadow))
        # --- விளக்குகள் ---
        for li, l in enumerate(lights):
            inten = float(light_series[li][fi]) * _num(l, "intensity", 1.0, 0, 2)
            col = _hex(l.get("color", "#fff3b0"))
            size = _num(l, "size", 0.12, 0.01, 1.0)
            att = l.get("attach")
            if att is not None and isinstance(att, int) and 0 <= att < len(centers) and centers[att]:
                cx, cy, w, h = centers[att]
                off = l.get("offset") or [0, 0]
                px, py = cx + float(off[0]) * w, cy + float(off[1]) * h
                rad = size * w * 2.0
            else:
                px, py = _num(l, "x", 0.5, -0.5, 1.5) * W, _num(l, "y", 0.5, -0.5, 1.5) * H
                rad = size * W * 2.0
            if l.get("mode") == "grow":
                rad *= 0.35 + 0.65 * _ease(t)
            _add_glow(world, px, py, rad, col, inten)
        # --- கேமரா ---
        e = _ease(t)
        s = base
        tx = ty = 0.0
        if move == "push":
            s += amt * e
        elif move == "pull":
            s += amt * (1 - e)
        elif move == "pan_left":
            s += 0.06
            tx = -amt * W * 0.4 * (e - 0.5)
        elif move == "pan_right":
            s += 0.06
            tx = amt * W * 0.4 * (e - 0.5)
        shake = _num(cam, "shake", 0.0, 0, 1) if move != "shake" else max(0.5, _num(cam, "shake", 0.6, 0, 1))
        if shake:
            tx += rng.uniform(-1, 1) * shake * 0.012 * W
            ty += rng.uniform(-1, 1) * shake * 0.012 * H
            s += 0.03 * shake
        M = np.float32([[s, 0, (1 - s) * fxp + tx], [0, s, (1 - s) * fyp + ty]])
        frame = cv2.warpAffine(world, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # --- முன்புற parallax ---
        if fx.get("foreground", True):
            fg = _fg_layer(W, H, horror, seed)
            sf = 1 + (s - 1) * 2.6 + 0.04
            Mf = np.float32([[sf, 0, (1 - sf) * W * 0.5 + tx * 1.8], [0, sf, (1 - sf) * H * 0.5 + ty * 1.8]])
            fgw = cv2.warpAffine(fg, Mf, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
            fa = fgw[..., 3:4].astype(np.float32) / 255.0
            frame = (frame.astype(np.float32) * (1 - fa) + fgw[..., :3].astype(np.float32) * fa).astype(np.uint8)
        # --- பனி ---
        if fog_tex is not None:
            off = int((t * 0.3 + seed * 0.01) * W) % W
            a = (fog_tex[:, off:off + W] * (0.42 if horror else 0.25))[..., None]
            frame = (frame.astype(np.float32) * (1 - a) + fog_col * a).astype(np.uint8)
        # --- bloom (ஒளிரும் இடங்கள்) ---
        small = cv2.resize(frame, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        br = cv2.GaussianBlur(cv2.subtract(small, 190), (0, 0), 7)
        frame = cv2.add(frame, cv2.resize(br, (W, H), interpolation=cv2.INTER_LINEAR))
        # --- இருட்டு மினுக்கல், வினெட், மின்னல் ---
        if dark_series is not None:
            frame = cv2.convertScaleAbs(frame, alpha=0.45 + 0.55 * float(dark_series[fi]))
        if vig is not None:
            frame = (frame.astype(np.float32) * vig).astype(np.uint8)
        for ft in flashes:
            d = t - ft
            if 0 <= d < 0.09:
                lvl = 1.0 if d < 0.03 else (0.15 if d < 0.05 else 0.7) * (1 - d / 0.09)
                frame = cv2.add(frame, np.full_like(frame, int(150 * lvl)))
        # --- கேப்ஷன் ---
        frame = cv2.add(cv2.multiply(frame, inv_a, scale=1 / 255.0), cap_pre)
        if proc is not None:
            proc.stdin.write(frame.tobytes())
        elif fi in preview_frames:
            previews.append(frame)
    if proc is not None:
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg தோல்வி (fx)")
        return None
    return previews
