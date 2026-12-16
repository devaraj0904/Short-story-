"""வீடியோ உருவாக்கம்: காட்சிகள் -> Ken Burns அசைவு + கேப்ஷன் + குரல் -> ஒரே MP4 (1080x1920)."""
import glob, os, subprocess
from PIL import Image, ImageDraw, ImageFont

import cv2
import numpy as np

import fx, video3d, voice, visuals

FONT_CANDIDATES = {
    "ta": ["/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf", "/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf",
           "/usr/share/fonts/opentype/noto/NotoSansTamil-Bold.ttf",
           "/System/Library/Fonts/Supplemental/Tamil Sangam MN.ttc", "C:/Windows/Fonts/Nirmala.ttf",
           "C:/Windows/Fonts/latha.ttf", "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
           "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"],
    "en": ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
           "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"],
}


def _font(lang, size):
    for p in FONT_CANDIDATES[lang] + glob.glob("/usr/share/fonts/**/NotoSansTamil*.ttf", recursive=True) * (lang == "ta"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _wrap(draw, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur] if cur else lines


def caption_png(lines_spec, badge, path, W=720, H=1280):
    """lines_spec = [(lang, text, size, color)] ; கீழ் மூன்றில் ஒரு பங்கில் வைக்கும்."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = W / 1080.0
    fit = 1.0
    while True:
        blocks, total = [], 0
        for lang, text, size, color in lines_spec:
            size = int(size * k * fit)
            f = _font(lang, size)
            ls = _wrap(d, text, f, W - int(180 * k))
            blocks.append((f, ls, color, int(size * 1.45)))
            total += len(ls) * int(size * 1.45) + 18
        if int(H * 0.71) + total + 30 <= H * 0.97 or fit < 0.55:
            break
        fit *= 0.92
    y0 = int(H * 0.71)
    d.rounded_rectangle([int(50 * k), y0 - 30, W - int(50 * k), y0 + total + 20], int(36 * k), fill=(0, 0, 0, 150))
    y = y0
    for f, ls, color, lh in blocks:
        for ln in ls:
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) / 2, y), ln, font=f, fill=color, stroke_width=3, stroke_fill=(0, 0, 0, 255))
            y += lh
        y += 18
    bf = _font("en", int(38 * k))
    d.rounded_rectangle([int(40 * k), int(70 * k), int(40 * k) + d.textlength(badge, font=bf) + int(50 * k), int(140 * k)], int(30 * k), fill=(0, 0, 0, 140))
    d.text((int(65 * k), int(80 * k)), badge, font=bf, fill=(255, 255, 255, 235))
    img.save(path)
    return img


def variants(mode):
    return {"ta": [("ta", ["ta"])], "en": [("en", ["en"])],
            "bilingual": [("ta", ["ta", "en"])],
            "separate": [("ta", ["ta"]), ("en", ["en"])]}[mode]


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])


def render(cfg, channel_key, ch, story, voice_lang, caption_langs, outdir, tag):
    os.makedirs(outdir, exist_ok=True)
    v = cfg["video"]
    kind = "kids" if ch["audience"] == "kids" else "general"
    seed0 = sum(map(ord, story["title_en"])) % 100000
    visuals.W, visuals.H = v["width"], v["height"]
    sprite_cache = {}
    clips, total = [], 0.0
    for i, sc in enumerate(story["scenes"]):
        base = os.path.join(outdir, f"{tag}_s{i}")
        mp3 = voice.speak(cfg, channel_key, voice_lang, sc[voice_lang], base + ".mp3", sc.get("voice", "narrator"), sc.get("tone", "normal"), story.get("narrator_gender", "male"))
        dur = voice.duration(mp3) + 0.45
        total += dur
        use3d = bool(sc.get("scene3d")) and cfg["video"].get("engine", "3d") == "3d"
        if use3d:
            img = None
        else:
            img = visuals.make_background(cfg, kind, story.get("character_sheet", ""),
                                          sc.get("image_prompt", "scene"), seed0 + i, base + ".jpg")
        spec = []
        for lg in caption_langs:
            if lg == "ta":
                spec.append(("ta", sc["ta"], 58 if len(caption_langs) == 1 else 54, (255, 255, 255, 255)))
            else:
                spec.append(("en", sc["en"], 54 if len(caption_langs) == 1 else 38, (255, 235, 130, 255)))
        capimg = caption_png(spec, ch["display_name"], base + "_cap.png", v["width"], v["height"])
        clip = base + ".mp4"
        fxs = sc.get("fx") or {}
        sprites = []
        for si, sp in enumerate(fxs.get("sprites") or []):
            key = (sp.get("prompt", ""), sp.get("kind", ""))
            if key not in sprite_cache:
                sprite_cache[key] = visuals.make_sprite(cfg, sp.get("kind", "generic"), sp.get("prompt", "object"),
                                                        kind == "kids", seed0 + 100 + len(sprite_cache),
                                                        base + f"_sp{si}.png")
            sprites.append(cv2.cvtColor(sprite_cache[key], cv2.COLOR_RGBA2BGRA))
        bg = cv2.resize(cv2.imread(img), (v["width"], v["height"])) if img else None
        cap_arr = np.asarray(capimg.convert("RGBA"))
        if sc.get("scene3d") and cfg["video"].get("engine", "3d") == "3d":
            video3d.render_scene3d(cfg, kind, sc["scene3d"], dur, v["fps"], cap_arr, clip, mp3, seed=seed0 + i)
        else:
            fx.render_scene(bg, sprites, fxs, dur, v["fps"], cap_arr, clip, mp3, kind, seed=seed0 + i)
        clips.append(clip)
    lst = os.path.join(outdir, f"{tag}_list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    out = os.path.join(outdir, f"{tag}.mp4")
    music = os.path.join("assets", "music", f"{channel_key}.mp3")
    if os.path.exists(music):
        raw = out + ".raw.mp4"
        _run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw])
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-stream_loop", "-1", "-i", music,
              "-filter_complex", "[1:a]volume=0.10[m];[0:a][m]amix=inputs=2:duration=first[a]",
              "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", out])
        os.remove(raw)
    else:
        _run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    for c in glob.glob(os.path.join(outdir, f"{tag}_s*")) + [lst]:
        os.remove(c)
    if total > cfg["video"]["max_seconds"]:
        print(f"  எச்சரிக்கை: வீடியோ {total:.0f}s (Shorts உச்சம் {cfg['video']['max_seconds']}s)")
    return out, total
