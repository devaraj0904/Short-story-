"""புது 3D வரிசை:  plan (வசனம் + குரல்) -> render (பல கணினிகளில் துண்டு துண்டா) -> compose (எழுத்து + இசை + YouTube)
  python pipeline.py plan [--channel kids --format making --count 1]
  python pipeline.py render --video 0 --shard 3 --of 16
  python pipeline.py compose --video 0 [--upload]"""
import argparse, datetime as dt, difflib, glob, json, os, random, re, subprocess, sys, traceback, wave
import numpy as np, yaml

IST = dt.timezone(dt.timedelta(hours=5, minutes=30)); FPS = 24; HIST = "state/history.json"
RW, RH, SAMPLES = 540, 960, 12; OW, OH = 1080, 1920


def sh(c): 
    r = subprocess.run(c, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-1500:])
    return r.stdout


def pcm(path, sr=44100):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ar", str(sr), "-ac", "2", "-"], capture_output=True, check=True); return np.frombuffer(r.stdout, np.int16).reshape(-1, 2) / 32768.0


def load_hist(): return json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else {}


def levels(a, s, e):
    """24fps குரல் அளவு 0..1"""
    m = np.abs(a).mean(1); n = max(1, int((e - s) * FPS)); w = 44100 // FPS; v = np.array([m[int(s * 44100) + k * w: int(s * 44100) + (k + 1) * w].mean() if int(s * 44100) + k * w < len(m) else 0 for k in range(n)]); return [round(float(x), 2) for x in np.clip(v / (np.percentile(v, 88) + 1e-6), 0, 1)]


def actor_for(who, acts):
    al = {"boy": ["child"], "man": ["adult"], "child": ["child", "girl"], "narrator": []}.get(who, [who]); T = [i for i, a in enumerate(acts) if a.get("talk")]
    for i in T + list(range(len(acts))):
        if acts[i].get("kind") in al: return i
    return T[0] if who != "narrator" and T else None


def plan(a):
    import formats, voice, youtube
    cfg = yaml.safe_load(open("config.yaml", encoding="utf-8")); hist = load_hist(); now = dt.datetime.now(IST); out = []; bad = 0; os.makedirs("work", exist_ok=True)
    for key, ch in cfg["channels"].items():
        if a.channel and a.channel != key: continue
        n = a.count or ch["stories_per_day"]; kinds = [a.format] * n if a.format else formats.todays(ch["audience"], now.date().toordinal(), n); conn = youtube.connected(ch["oauth_prefix"])
        if not conn: print(f"::warning::[{key}] YouTube இன்னும் இணைக்கல: வீடியோ Releases பக்கத்துல இருக்கும்")
        for kind in kinds:
            try:
                st = formats.make(cfg, key, ch, kind, hist, a.length)
                if conn:                                                        # YouTube-ல ஏற்கனவே இதே தலைப்பு இருக்கா?
                    same = [t for t in youtube.search_titles(ch["oauth_prefix"], st["title_ta"]) if difflib.SequenceMatcher(None, t.lower(), st["title_ta"].lower()).ratio() > .7]
                    if same:
                        print("  ஒரே மாதிரி தலைப்பு இருக்கு -> மாத்துறேன்", same[:3]); r = formats.llm(cfg, f"Write a new title for this Tamil video, clearly different from {same[:5]}. Story: {st.get('logline_en', '')}. Return ONLY JSON {{\"title_ta\":\"max 45 chars\",\"title_en\":\"...\"}}"); st.update(title_ta=r["title_ta"], title_en=r["title_en"])
                v = len(out); d = f"work/v{v}"; os.makedirs(d, exist_ok=True); f0 = 0
                print(f"[{key}/{kind}] {st['title_ta']} / {st['title_en']}")
                for i, sc in enumerate(st["scenes"]): print(f"  {i + 1}. " + " | ".join(f"{l['who']}: {l['ta']}" for l in sc["lines"]))
                for again in (0, 1):                                               # நடுவுல குரல் மாறினா முழு வீடியோவும் ஒரே குரலில் மறுபடி
                    if again: voice._gem_off = True; print("  இயல்பான குரலின் இன்றைய அளவு முடிஞ்சது -> முழு வீடியோவும் ஒரே குரலில்")
                    f0 = 0; voice.LOG.clear()
                    for i, sc in enumerate(st["scenes"]):
                        mp = f"{d}/s{i:02d}.mp3"; voice.speak.lines = []; voice.speak(cfg, key, "ta", sc, mp, st.get("narrator_gender", "male"))
                        if not voice.speak.lines: raise RuntimeError("குரல் வரல")                      # குரலில்லா வீடியோ வேண்டாம்
                        dur = voice.duration(mp) + .30; A = pcm(mp); acts = (sc.get("scene3d") or {}).get("actors") or []; sc["dur"] = dur; sc["f0"] = f0; sc["n"] = int(round(dur * FPS)); f0 += sc["n"]; sc["seg"] = voice.speak.lines
                        sc["lv"] = [[l["s"], l["e"], actor_for(l["who"], acts), levels(A, l["s"], l["e"])] for l in voice.speak.lines]
                    if len({x.split(":")[0] for x in voice.LOG}) == 1: break
                st.update(frames=f0, channel=key, seed=random.randint(1, 9999), audience=ch["audience"], playlist=formats.PLAYLIST[(ch["audience"], kind)]); slots = ch["publish_slots_ist"]; hhmm = slots[kinds.index(kind) % len(slots)]; st["slot"] = hhmm
                json.dump(st, open(f"{d}/plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); out.append(st); print(f"  {f0 / FPS:.0f} வினாடி, குரல்: {sorted(set(voice.LOG))}")
                hist.setdefault(key, []).append({"title": st["title_en"], "title_ta": st["title_ta"], "logline": st.get("logline_en", ""), "format": kind, "topic": st.get("topic", ""), "dna": st.get("dna", "")[:160], "date": f"{now:%Y-%m-%d}"})
            except Exception as e:  # noqa
                bad += 1; print(f"::error::[{key}/{kind}] {e}"); traceback.print_exc()
    os.makedirs("state", exist_ok=True); json.dump(hist, open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not out: raise SystemExit("எந்த வீடியோவும் திட்டமிட முடியல")
    per = max(8, min(48, 240 // len(out))); m = [{"v": v, "s": s, "of": per} for v in range(len(out)) for s in range(per)]; m.sort(key=lambda x: x["v"]); g = os.environ.get("GITHUB_OUTPUT")
    if g: open(g, "a").write(f"matrix={json.dumps({'include': m})}\nvideos={json.dumps(list(range(len(out))))}\n")


def render(a):
    from bl import core, evolve, making, story
    st = json.load(open(f"work/v{a.video}/plan.json", encoding="utf-8")); N = st["frames"]; f0, f1 = N * a.shard // a.of, N * (a.shard + 1) // a.of; od = f"frames/v{a.video}"; os.makedirs(od, exist_ok=True)
    for i, sc in enumerate(st["scenes"]):
        a0, a1 = max(f0, sc["f0"]), min(f1, sc["f0"] + sc["n"])
        if a0 >= a1: continue
        core.reset(RW, RH, SAMPLES)
        if sc.get("shot"): k, shot, p = sc["shot"]; up = (making if k == "making" else evolve).SHOTS[shot](p)
        else: up = story.build(sc["scene3d"], st["audience"] == "kids", st["seed"] % 97, sc["dur"], sc["lv"])
        for f in range(a0, a1): ts = (f - sc["f0"]) / FPS; up(ts / sc["dur"], ts); core.render(os.path.abspath(f"{od}/{f:05d}.jpg"))
        print(f"காட்சி {i}: {a1 - a0} frames", flush=True)


# ------------------------------------------------------------------ எழுத்து
def _font(lang, size):
    from PIL import ImageFont
    from render import FONT_CANDIDATES
    for p in FONT_CANDIDATES[lang]:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.truetype(sorted(glob.glob("/usr/share/fonts/**/*Tamil*.ttf", recursive=True))[0], size)


def _lines(d, text, f, w):
    L, c = [], ""
    for t in text.split():
        n = (c + " " + t).strip()
        if d.textlength(n, font=f) <= w or not c: c = n
        else: L.append(c); c = t
    return L + [c]


def caption(ta, en, kids):
    """(png RGBA) - ஒரு சின்ன வாக்கியத் துண்டு: தமிழ் பெருசு, ஆங்கிலம் கீழே சின்னதா"""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (OW, 520)); d = ImageDraw.Draw(im); s = 66
    while True:
        f = _font("ta", s); L = _lines(d, ta, f, 900)
        if len(L) <= 2 or s < 44: break
        s -= 4
    g = _font("en", 34); E = _lines(d, en, g, 900)[:3] if en else []; lh = int(s * 1.42); h = len(L) * lh + len(E) * 48 + 34; W = max([d.textlength(x, font=f) for x in L] + [d.textlength(x, font=g) for x in E]) + 70
    d.rounded_rectangle([(OW - W) / 2, 0, (OW + W) / 2, h], 30, fill=(10, 12, 20, 165)); y = 12
    for x in L: d.text((OW / 2, y), x, font=f, fill=(255, 255, 255) if not kids else (255, 246, 214), anchor="ma", stroke_width=3, stroke_fill=(0, 0, 0)); y += lh
    for x in E: d.text((OW / 2, y + 4), x, font=g, fill=(255, 214, 92), anchor="ma"); y += 48
    return np.asarray(im)


def chip(text, size, fg, bg, lang="ta"):
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    while size > 26 and d.textlength(text, font=_font(lang, size)) + size > 960: size -= 3               # நீளமான எழுத்து திரைக்குள்ள அடங்கணும்
    f = _font(lang, size); w = int(d.textlength(text, font=f)) + size; h = int(size * 1.75); im = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=bg); d.text((w / 2, h / 2), text, font=f, fill=fg, anchor="mm"); return np.asarray(im)


def put(fr, im, x, y, al=1.0):
    """fr RGB uint8-ல் RGBA ஒட்டு"""
    if x < 0: im = im[:, -x:]; x = 0
    if y < 0: im = im[-y:]; y = 0
    h, w = im.shape[:2]; h = min(h, fr.shape[0] - y); w = min(w, fr.shape[1] - x); a = (im[:h, :w, 3:4].astype(np.uint16) * int(al * 256)) >> 8; r = fr[y:y + h, x:x + w]; r[:] = ((r * (255 - a) + im[:h, :w, :3] * a) // 255).astype(np.uint8)


def phrases(sc):
    """[(start, end, ta, en)]: வரிகளை 3-6 சொல் துண்டுகளா"""
    out = []
    for l in sc["seg"]:
        src = sc["lines"][l["i"]]; w = (src.get("ta") or "").split(); en = [x for x in re.split(r"(?<=[.!?])\s+", (src.get("en") or "").strip()) if x]; G, c = [], []
        for t in w:
            c.append(t)
            if (len(c) >= 3 and t[-1:] in ".,!?;…") or sum(map(len, c)) > 30 or len(c) >= 6: G.append(c); c = []
        if c: (G.append(c) if len(c) > 1 or not G else G[-1].extend(c))
        tot = sum(len(" ".join(g)) for g in G) or 1; t0, k = l["s"], 0
        for g in G:
            L = len(" ".join(g)); t1 = t0 + (l["e"] - l["s"]) * L / tot; mid = (k + L / 2) / tot * sum(map(len, en)); pick, acc = "", 0
            for x in en:
                pick = x; acc += len(x)
                if mid <= acc: break
            out.append((t0, t1, " ".join(g), pick)); t0 = t1; k += L
    return out


def compose(a):
    import cv2, music
    d = f"work/v{a.video}"; st = json.load(open(f"{d}/plan.json", encoding="utf-8")); fr = f"frames/v{a.video}"; cfg = yaml.safe_load(open("config.yaml", encoding="utf-8")); ch = cfg["channels"][st["channel"]]; kids = st["audience"] == "kids"; N = st["frames"]; miss = [f for f in range(N) if not os.path.exists(f"{fr}/{f:05d}.jpg")]
    if len(miss) > N * .02: raise SystemExit(f"{len(miss)} frames இல்ல - வீடியோ முழுசா இல்லாததால நிறுத்தியாச்சு")
    A = np.zeros((int(N / FPS * 44100) + 44100, 2)); duck = np.zeros(len(A))
    for i, sc in enumerate(st["scenes"]):
        x = pcm(f"{d}/s{i:02d}.mp3"); o = int(sc["f0"] / FPS * 44100); x = x[:len(A) - o]; A[o:o + len(x)] += x
        for l in sc["seg"]: duck[int(o + l["s"] * 44100):int(o + l["e"] * 44100)] = 1
        if i and st["format"] != "ghost":                                                         # காட்சி மாறும்போது மெல்லிய "ஊஷ்"
            n = int(.45 * 44100); w = np.random.RandomState(i).randn(n); w = np.convolve(w, np.ones(24) / 24, "same") * np.sin(np.pi * np.arange(n) / n) ** 2 * .10; p = max(0, o - n // 2); A[p:p + n] += w[:len(A) - p, None]
    k = 2205; duck = np.convolve(np.pad(duck, k), np.ones(2 * k + 1) / (2 * k + 1), "same")[k:-k]; M = music.track(len(A) / 44100, st["format"], st["seed"]); L = min(len(M), len(A)); A[:L] += M[:L] * (.30 - .185 * duck[:L])[:, None]; A = np.clip(A[:int(N / FPS * 44100)], -1, 1)
    with wave.open(f"{d}/mix.wav", "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100); w.writeframes((A * 32767).astype(np.int16).tobytes())
    os.makedirs("outputs", exist_ok=True); out = f"outputs/{st['channel']}_{st['format']}_{dt.datetime.now(IST):%Y%m%d}_{a.video}.mp4"; en = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-i", f"{d}/mix.wav", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "44100", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    bad = chip(ch["display_name"], 32, (255, 255, 255, 235), (0, 0, 0, 120), "en"); last = None; ti = caption(st["title_ta"], "", kids)
    for i, sc in enumerate(st["scenes"]):
        P = [(s, e, caption(t, x, kids)) for s, e, t, x in phrases(sc)]; lab = chip(sc["label"], 54, (20, 20, 24, 255), (255, 206, 74, 240)) if str(sc.get("label") or "").strip() else None
        for f in range(sc["n"]):
            im = cv2.imread(f"{fr}/{sc['f0'] + f:05d}.jpg"); im = last if im is None else im; last = im; g = cv2.resize(im, (OW, OH), interpolation=cv2.INTER_LANCZOS4); g = cv2.cvtColor(cv2.addWeighted(g, 1.35, cv2.GaussianBlur(g, (0, 0), 1.6), -.35, 0), cv2.COLOR_BGR2RGB); ts = f / FPS
            if i and f < 4: g = cv2.convertScaleAbs(g, alpha=1, beta=(4 - f) * 11)
            put(g, bad, 40, 70)
            if lab is not None: put(g, lab, (OW - lab.shape[1]) // 2, 128, min(1, ts / .25))
            for s, e, c in P:
                if s <= ts < e + .06: y = 1325 + int(16 * max(0, 1 - (ts - s) / .12)); put(g, c, 0, y, min(1, .4 + (ts - s) / .12)); break
            en.stdin.write(g.tobytes())
    en.stdin.close()
    if en.wait(): raise SystemExit("ffmpeg தோல்வி")
    f = int(st["scenes"][0]["n"] * .45); sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{f / FPS:.2f}", "-i", out, "-frames:v", "1", out[:-4] + ".jpg"]); os.makedirs("outputs/preview", exist_ok=True); sh(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-vf", f"fps={12 / (N / FPS):.4f},scale=360:-1,tile=6x2", "-frames:v", "1", f"outputs/preview/sheet{a.video}.jpg"])
    disc = "AI உதவியுடன் உருவாக்கிய சொந்த 3D அனிமேஷன், சொந்த இசை. | Original 3D animation and music, made with AI assistance."; title = f"{st['title_ta']} | {st['title_en']}"[:91] + " #Shorts"; desc = f"{st['title_ta']}\n{st['title_en']}\n\n{st.get('logline_en', '')}\n\n{disc}\n" + ("இது கற்பனைக் கதை. | This story is fiction.\n" if not st["scenes"][0].get("shot") else "") + "\n" + " ".join(st.get("hashtags", ["#Shorts"])[:6])
    open(out[:-4] + ".txt", "w", encoding="utf-8").write(f"தலைப்பு:\n{title}\n\nவிளக்கம்:\n{desc}\n\nPlaylist: {st['playlist']}\n"); print("முடிஞ்சது", out, f"{os.path.getsize(out) / 1e6:.1f}MB")
    if a.upload:
        import youtube
        if not youtube.connected(ch["oauth_prefix"]): print("::warning::YouTube இணைக்கல -> Releases-ல மட்டும்"); return
        now = dt.datetime.now(IST) + dt.timedelta(minutes=20); h, m = map(int, st["slot"].split(":")); w = now.replace(hour=h, minute=m, second=0, microsecond=0); w += dt.timedelta(days=w <= now)
        vid = youtube.upload(ch["oauth_prefix"], out, title, desc, [t.strip("#") for t in st.get("hashtags", [])] + ["Tamil", "Shorts"], w.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), ch["made_for_kids"], "ta", "27" if st["scenes"][0].get("shot") else "24"); print(f"::notice::YouTube ✔ https://youtu.be/{vid} வெளியாகும் நேரம் {w:%d-%b %H:%M}")
        try: youtube.add_to_playlist(ch["oauth_prefix"], st["playlist"], vid)
        except Exception as e: print(f"::warning::playlist-ல சேர்க்க முடியல: {e}")  # noqa


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("cmd", choices=["plan", "render", "compose"]); p.add_argument("--channel", default=""); p.add_argument("--format", default=""); p.add_argument("--count", type=int, default=0); p.add_argument("--length", type=int, default=60); p.add_argument("--video", type=int, default=0); p.add_argument("--shard", type=int, default=0); p.add_argument("--of", type=int, default=1); p.add_argument("--upload", action="store_true"); a = p.parse_args(); globals()[a.cmd](a)
