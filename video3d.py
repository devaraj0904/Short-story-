"""ஒரு காட்சியின் 3D விவரம் (scene3d dict) -> பிரேம்கள் -> ffmpeg.
விவரம்:
 env: road_night | village_day | forest_day | bedroom_night | haunted_house
 camera: {move: push|pull|pan_left|pan_right|orbit|none, amount: மீட்டர்/டிகிரி, height, fov, shake, follow: actor_index}
 actors: [{kind: bus|child|adult|teddy|doll|ghost|animal|eyes, species, from:{x,depth,scale}, to:{...}, start, end,
           motion: walk|hop|float|wave|none, facing: toward|away|left|right, color: '#rrggbb'}]
 lamps: [{slot: 0-5, mode: on|off|flicker|dies|wakes, at: 0-1}]
 lightning: [t...], darkness_flicker: bool"""
import math, random, subprocess
import cv2
import numpy as np

import scene3d as S


def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)


def depth_z(d): return 3.0 + (min(max(d, 0), 1.2) ** 1.4) * 55.0


def hexcol(h, default):
    try:
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except Exception:
        return default


def lamp_level(spec, slot, t, tsec):
    mode, at = "on", 0.5
    for l in spec.get("lamps") or []:
        if int(l.get("slot", -1)) == slot:
            mode, at = l.get("mode", "on"), float(l.get("at", 0.5))
    fl = 0.12 if math.sin(tsec * 47.0 + slot * 3.1) * math.sin(tsec * 23.0 + slot) > -0.1 else 1.0
    if mode == "off": return 0.0
    if mode == "flicker": return 1.0 if (int(tsec * 9 + slot) % 3) else 0.1
    if mode == "dies":
        if t < at - 0.2: return 1.0
        if t < at: return 1.0 if (int(tsec * 11) % 2) else 0.15
        return 0.0
    if mode == "wakes":
        if t < at: return 0.0
        if t < at + 0.2: return 1.0 if (int(tsec * 11) % 2) else 0.15
        return 1.0
    return 1.0


def actor_state(a, t):
    fr, to = a.get("from") or {}, a.get("to") or a.get("from") or {}
    s0, s1 = float(a.get("start", 0.0)), float(a.get("end", 1.0))
    k = ease((t - s0) / max(1e-3, s1 - s0))
    def g(d, key, dflt):
        try: return float(d.get(key, dflt))
        except Exception: return dflt
    dep = g(fr, "depth", 0.3) * (1 - k) + g(to, "depth", g(fr, "depth", 0.3)) * k
    z = depth_z(dep)
    x = (g(fr, "x", 0.0) * (1 - k) + g(to, "x", g(fr, "x", 0.0)) * k) * 0.325 * z
    sc = g(fr, "scale", 1.0) * (1 - k) + g(to, "scale", g(fr, "scale", 1.0)) * k
    return x, z, sc, k


def yaw_for(kind, facing):
    base = math.pi if kind == "bus" else 0.0
    add = {"toward": 0.0, "away": math.pi, "left": math.pi / 2, "right": -math.pi / 2}.get(facing, 0.0)
    return base + add


def add_actor(sc, a, t, tsec, kid, idx, seed):
    kind = a.get("kind", "child")
    x, z, scale, k = actor_state(a, t)
    motion = a.get("motion", "none")
    facing = a.get("facing", "toward")
    if a.get("facing") is None and kind in ("child", "girl", "adult", "woman", "grandma", "grandpa", "animal") and motion in ("walk", "hop", "run") or (a.get("facing") is None and a.get("pose") in ("walk", "run")):
        fr, to = a.get("from") or {}, a.get("to") or {}
        dx = float(to.get("x", fr.get("x", 0))) - float(fr.get("x", 0))
        dd = float(to.get("depth", fr.get("depth", 0))) - float(fr.get("depth", 0))
        if abs(dx) > abs(dd) * 2.0 and abs(dx) > 0.05: facing = "right" if dx > 0 else "left"
        elif dd > 0.03: facing = "away"
    yaw = yaw_for(kind, facing)
    pos = (x, 0.0, z)
    rnd = random.Random(seed * 31 + idx)
    shirt = hexcol(a.get("color"), rnd.choice([(0.8, 0.15, 0.12), (0.15, 0.4, 0.85), (0.2, 0.6, 0.25), (0.9, 0.45, 0.7), (0.9, 0.7, 0.1)]))
    if kind == "bus":
        col = hexcol(a.get("color"), (0.95, 0.68, 0.05) if kid else (0.27, 0.32, 0.22))
        S.bus(sc, pos, yaw, tsec, color=col, lit=True, headlight=float(a.get("headlight", 1.0)), scale=scale, wobble=1.0 if k < 1 else 0.3)
    elif kind in ("child", "kid", "boy", "girl", "adult", "person", "man", "woman", "grandma", "grandpa"):
        pose = a.get("pose") or {"walk": "walk", "run": "run", "wave": "wave", "hop": "cheer", "cheer": "cheer", "scared": "scared", "point": "point"}.get(motion, "idle")
        if k >= 1 and pose in ("walk", "run") and not a.get("pose") and a.get("to"): pose = "idle"
        talk = bool(a.get("talk"))
        isad = kind in ("adult", "person", "man", "woman", "grandma", "grandpa")
        fem = kind in ("girl", "woman", "grandma") or bool(a.get("female"))
        skin = rnd.choice([(0.9, 0.62, 0.45), (0.78, 0.52, 0.36), (0.65, 0.42, 0.28)])
        hair = (0.8, 0.8, 0.82) if kind in ("grandma", "grandpa") else (0.04, 0.03, 0.02)
        if isad and not kid and not a.get("color"):
            S.person_dark(sc, pos, yaw, scale, tsec, pose=pose, talk=talk, mood=a.get("mood", "scared" if pose == "scared" else "neutral"))
        else:
            S.human(sc, pos, yaw, scale, tsec, "adult" if isad else "child", pose, talk, shirt=shirt,
                    pants=(0.25, 0.2, 0.35) if fem else (0.12, 0.15, 0.4), skin=skin, hair=hair, skirt=fem and (isad or kind == "girl"),
                    mood=a.get("mood", "scared" if pose == "scared" else "happy"), long_hair=fem)
    elif kind == "teddy":
        S.teddy(sc, pos, yaw, scale, tsec, pose=a.get("pose") or ("wave" if motion == "wave" else "walk" if motion == "walk" and k < 1 else "cheer" if motion in ("hop", "cheer") else "idle"), talk=bool(a.get("talk")))
    elif kind == "doll":
        S.doll(sc, pos, yaw, scale, tsec, tilt=-0.3 * ease(t) if motion != "none" else 0.0, creepy=not kid)
    elif kind == "ghost":
        S.ghost(sc, pos, tsec, yaw, scale, kid=kid or bool(a.get("friendly")), alpha=float(a.get("alpha", 0.62)))
    elif kind == "animal":
        S.animal(sc, pos, a.get("species", "rabbit"), yaw, scale, tsec, hop=1.0 if motion in ("hop", "walk") and k < 1 else 0.0)
    elif kind == "eyes":
        S.eyes_pair(sc, (x, 1.3, z), scale)
    return (x, z)


def render_scene3d(cfg, kind, spec, dur, fps, caption_rgba, out_path, mp3, seed=0, preview=None):
    v = cfg["video"]
    W, H = v["width"], v["height"]
    rW = int(v.get("render_width", 360)); rH = int(round(rW * 16 / 9 / 2) * 2)
    kid = kind == "kids"
    n = max(2, int(dur * fps))
    env_name = spec.get("env", "village_day" if kid else "road_night")
    cam_spec = spec.get("camera") or {}
    actors = spec.get("actors") or []
    flashes = [float(x) for x in (spec.get("lightning") or [])]
    dark = bool(spec.get("darkness_flicker", False))
    rng = random.Random(seed)

    cap = cv2.cvtColor(caption_rgba, cv2.COLOR_RGBA2BGRA)
    cap_a = cap[..., 3:4].astype(np.float32) / 255.0
    cap_pre = (cap[..., :3].astype(np.float32) * cap_a).astype(np.uint8)
    inv_a = np.repeat(((1 - cap_a) * 255).astype(np.uint8), 3, axis=2)
    yy, xx = np.mgrid[-1:1:complex(H), -1:1:complex(W)]
    vig = np.clip(1.0 - (0.45 if not kid else 0.2) * (xx ** 2 * 0.9 + yy ** 2 * 0.7), 0.3, 1.0).astype(np.float32)[..., None]
    gr = np.random.RandomState(seed)

    if preview is None:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pixel_format", "bgr24", "-video_size", f"{W}x{H}",
               "-framerate", str(fps), "-i", "pipe:0", "-i", mp3, "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{dur:.2f}",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-ac", "2", out_path]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    else:
        proc, previews = None, []

    step = int(v.get("render_step", 1))
    last_img, skipped = None, 0
    for fi in range(n):
        if step > 1 and fi % step != 0 and fi != n - 1:
            skipped += 1
            continue
        t = fi / max(1, n - 1)
        tsec = fi / fps
        sc = S.Scene()
        lamp_on = [lamp_level(spec, i, t, tsec) for i in range(6)]
        S.build_env(sc, env_name, seed, lamp_on)
        poses = []
        for i, a in enumerate(actors[:8]):
            try:
                poses.append(add_actor(sc, a, t, tsec, kid, i, seed))
            except Exception as e:  # noqa — ஒரு actor தோற்றாலும் காட்சி தொடரும்
                poses.append((0, 20))
        flash = 0.0
        for ft in flashes:
            d = t - ft
            if 0 <= d < 0.08: flash = 1.0 if d < 0.03 else (0.2 if d < 0.05 else 0.7)
        sc.lights.append(S.moon_light(env_name, flash))
        sc.lights.append(S.fill_light(env_name))
        for l in spec.get("lights") or []:
            sc.lights.append([0, float(l.get("x", 0)) * 0.325 * depth_z(float(l.get("depth", 0.3))), float(l.get("y", 2)), depth_z(float(l.get("depth", 0.3))), 0, 0, 0,
                              *[c * float(l.get("intensity", 1)) for c in hexcol(l.get("color"), (1, 0.8, 0.5))], 3.0, 0, 0, 0, 0, 0])
        env = S.make_env_array(env_name, tsec)
        if flash: env[6:9] *= (1 + flash * 10)
        # கேமரா
        h = float(cam_spec.get("height", 1.0 if kid and env_name == "bedroom_night" else (1.15 if kid else 1.45)))
        mv, amt = cam_spec.get("move", "push"), float(cam_spec.get("amount", 2.0))
        fol = cam_spec.get("follow")
        if fol is not None and 0 <= int(fol) < len(poses):
            fx_, fz_ = poses[int(fol)]
            tgt = (fx_ * 0.8, h * 0.85, fz_)
        else:
            f = cam_spec.get("focus") or {}
            fz_ = depth_z(float(f.get("depth", 0.35)))
            tgt = (float(f.get("x", 0.0)) * 0.325 * fz_, h * 0.9, fz_)
        e = ease(t)
        cx, cz = 0.0, 0.0
        if mv == "push": cz = amt * e
        elif mv == "pull": cz = amt * (1 - e)
        elif mv == "orbit": cx = amt * (e - 0.5) * 2
        elif mv == "pan_left": tgt = (tgt[0] - amt * 0.35 * (e - 0.5) * 2 * tgt[2] / 10, tgt[1], tgt[2])
        elif mv == "pan_right": tgt = (tgt[0] + amt * 0.35 * (e - 0.5) * 2 * tgt[2] / 10, tgt[1], tgt[2])
        sh = float(cam_spec.get("shake", 0.0))
        if sh:
            cx += rng.uniform(-1, 1) * 0.05 * sh; h_ = h + rng.uniform(-1, 1) * 0.04 * sh
        else:
            h_ = h
        fov = float(cam_spec.get("fov", 52.0))
        if fol is not None and 0 <= int(fol) < len(poses) and "move" not in ("none",):
            # நடிகரை நெருங்கிய க்ளோஸ்-அப்: முகம் தெளிவாக
            cz = min(max(cz, (fz_ - 3.3) * min(1.0, e * 1.6 + 0.2)), max(0.0, min([p[1] for j, p in enumerate(poses) if j != int(fol)] + [fz_]) - 2.6, 0.0) if False else max(0.0, min(fz_ - 3.0, min([p[1] for j, p in enumerate(poses) if j != int(fol)] + [99.0]) - 2.6))); fov = float(cam_spec.get("fov", 40.0))
        cam = S.camera_arrays((cx, h_, cz), tgt, math.tan(math.radians(fov / 2)), roll=(rng.uniform(-1, 1) * 0.01 * sh if sh else 0))
        hdr = S.call_render(sc, env, cam, rW, rH)
        img = S.tonemap(hdr, env[34], con=env[35])
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
        blur = cv2.GaussianBlur(img, (0, 0), 1.2)
        img = cv2.addWeighted(img, 1.5, blur, -0.5, 0)                       # லேசான கூர்மை
        f32 = img.astype(np.float32) * vig
        f32 += gr.normal(0, 2.2, f32.shape[:2])[..., None]                  # film grain
        if dark and (int(tsec * 12) % 4 == 0): f32 *= 0.4
        img = np.clip(f32, 0, 255).astype(np.uint8)
        img = cv2.add(cv2.multiply(img, inv_a, scale=1 / 255.0), cap_pre)
        if proc is not None:
            if last_img is not None and skipped:
                for k_ in range(1, skipped + 1):
                    w_ = k_ / (skipped + 1)
                    proc.stdin.write(cv2.addWeighted(last_img, 1 - w_, img, w_, 0).tobytes())
            proc.stdin.write(img.tobytes())
            last_img, skipped = img, 0
        elif fi in preview:
            previews.append(img)
    if proc is not None:
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg தோல்வி (3d)")
        return None
    return previews
