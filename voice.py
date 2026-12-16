"""குரல் (TTS) — மனிதக் குரல் போல கதை சொல்ல:
 1) Gemini TTS (இலவசம், மிகவும் இயல்பான, உணர்ச்சியோட) — கீ இருந்தா; வரம்பு முடிஞ்சா தானா அடுத்ததுக்கு
 2) edge-tts (இலவசம்) — வாக்கியம் வாக்கியமா ஏற்ற இறக்கம் + இடைவெளி சேர்த்து, லேசான audio மெருகு
 3) அமைதி ஆடியோ (டெஸ்ட் மட்டும்)"""
import asyncio, base64, os, random, re, subprocess, tempfile, time

_gem_off = False


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def _silent(text, path):
    secs = max(2.5, len(text.split()) / 2.4)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-t", f"{secs:.2f}", "-c:a", "libmp3lame", path], check=True)


POLISH = "highpass=f=70,equalizer=f=180:t=q:w=1.2:g=1.8,equalizer=f=3200:t=q:w=1.5:g=1.2,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=9"


def _polish(src, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", POLISH, "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-q:a", "3", dst], check=True)


# ---------------------------------------------------------------- Gemini TTS
def _gemini(cfg, channel_key, lang, text, path):
    global _gem_off
    g = (cfg["tts"].get("gemini") or {})
    key = os.environ.get("GEMINI_API_KEY")
    if _gem_off or not key or not g.get("enabled", True):
        return False
    import requests
    voice = (g.get("voices") or {}).get(channel_key, "Sulafat")
    style = (g.get("style") or {}).get(channel_key, "Narrate warmly like a storyteller, expressive, natural pauses")
    langname = "Tamil" if lang == "ta" else "English"
    prompt = f"{style}. Read this {langname} text aloud:\n{text}"
    model = g.get("model", "gemini-2.5-flash-preview-tts")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    for attempt in range(3):
        try:
            r = requests.post(url, params={"key": key}, json=body, timeout=120)
            if r.status_code == 429:
                if attempt < 2:
                    time.sleep(25); continue
                _gem_off = True; print("  Gemini TTS வரம்பு -> edge-tts"); return False
            if r.status_code >= 400:
                print(f"  Gemini TTS {r.status_code}: {r.text[:120]}")
                if r.status_code in (400, 403, 404): _gem_off = True
                return False
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = base64.b64decode(part["data"])
            raw = path + ".raw.mp3"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "pipe:0", raw],
                           input=pcm, check=True)
            _polish(raw, path); os.remove(raw)
            return duration(path) > 0.5
        except Exception as e:  # noqa
            print(f"  Gemini TTS பிழை: {e}")
            time.sleep(3)
    return False


# ---------------------------------------------------------------- edge-tts (வாக்கிய அளவு ஏற்ற இறக்கம்)
def _pct(base, delta):
    b = int(str(base).replace("%", "").replace("+", "") or 0)
    return f"{b + delta:+d}%"


def _hz(base, delta):
    b = int(str(base).replace("Hz", "").replace("+", "") or 0)
    return f"{b + delta:+d}Hz"


def _split(text):
    parts = re.findall(r"[^.?!…]+(?:\.\.\.|…|[.?!])+|[^.?!…]+$", text.strip().replace("\n", " "))
    return [p.strip() for p in parts if p.strip()]


def _edge(cfg, channel_key, lang, text, path):
    import edge_tts
    v = cfg["tts"]["voices"][channel_key]
    rate0, pitch0 = v.get("rate", "+0%"), v.get("pitch", "+0Hz")
    sents = _split(text) or [text]
    rnd = random.Random(len(text))
    tmp = tempfile.mkdtemp()
    files = []
    for i, s in enumerate(sents):
        dr, dp, pause = rnd.randint(-3, 3), rnd.randint(-2, 2), 0.28
        if s.endswith("?"): dr, dp, pause = dr + 1, dp + 6, 0.4
        elif s.endswith("!"): dr, dp, pause = dr + 8, dp + 4, 0.32
        elif s.endswith("...") or s.endswith("…"): dr, dp, pause = dr - 14, dp - 3, 0.6
        if i == len(sents) - 1: pause = 0.1
        f = os.path.join(tmp, f"s{i}.mp3")

        async def go(s=s, f=f, dr=dr, dp=dp):
            await edge_tts.Communicate(s, v[lang], rate=_pct(rate0, dr), pitch=_hz(pitch0, dp)).save(f)
        asyncio.run(go())
        sil = os.path.join(tmp, f"p{i}.mp3")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{pause}", "-c:a", "libmp3lame", sil], check=True)
        files += [f, sil]
    lst = os.path.join(tmp, "l.txt")
    open(lst, "w").write("".join(f"file '{x}'\n" for x in files))
    raw = os.path.join(tmp, "all.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-ar", "24000", "-ac", "1", raw], check=True)
    _polish(raw, path)
    return duration(path) > 0.5


def speak(cfg, channel_key, lang, text, path):
    """text-ஐ path (mp3)-ல் சேமி. எப்போதும் ஒரு கோப்பை உருவாக்கும்."""
    if cfg["tts"]["provider"] in ("edge", "auto"):
        try:
            if _gemini(cfg, channel_key, lang, text, path):
                return path
        except Exception as e:  # noqa
            print(f"  Gemini TTS பிழை: {e}")
        try:
            if _edge(cfg, channel_key, lang, text, path):
                return path
        except Exception as e:  # noqa
            print(f"  TTS பிழை -> அமைதி ஆடியோ: {e}")
    _silent(text, path)
    return path
