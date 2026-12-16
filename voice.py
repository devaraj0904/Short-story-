"""குரல் (TTS) — மனிதக் குரல் போல கதை சொல்ல:
 1) Gemini TTS (இலவசம், மிகவும் இயல்பான, உணர்ச்சியோட) — கீ இருந்தா; வரம்பு முடிஞ்சா தானா அடுத்ததுக்கு
 2) edge-tts (இலவசம்) — வாக்கியம் வாக்கியமா ஏற்ற இறக்கம் + இடைவெளி சேர்த்து, லேசான audio மெருகு
 3) அமைதி ஆடியோ (டெஸ்ட் மட்டும்)"""
import asyncio, base64, os, random, re, subprocess, tempfile, time

_gem_off = False

TONE_STYLE = {
    "normal": "Speak naturally and clearly, like a friendly person casually telling a story to a friend, everyday conversational pace, clear pronunciation, warm and lively",
    "excited": "Speak with lively excitement and energy, clear pronunciation",
    "sad": "Speak softly and sadly, slower, clear pronunciation",
    "eerie": "Speak in a low, slow, eerie and mysterious voice with suspense, clear pronunciation",
    "whisper": "Speak in a hushed, creepy whisper, slow, with suspense, clear pronunciation",
}
# edge-tts: தொனிக்கு ஏற்ப (rate %, pitch Hz) மாற்றம்
TONE_EDGE = {"normal": (0, 0), "excited": (8, 4), "sad": (-10, -3), "eerie": (-14, -6), "whisper": (-20, -8)}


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



# ---------------------------------------------------------------- உரையை பேச்சுக்கு தயார் செய்
_ONES = ["", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது", "பத்து", "பதினொன்று", "பன்னிரண்டு",
         "பதிமூன்று", "பதினான்கு", "பதினைந்து", "பதினாறு", "பதினேழு", "பதினெட்டு", "பத்தொன்பது"]
_TENS = ["", "", "இருபது", "முப்பது", "நாற்பது", "ஐம்பது", "அறுபது", "எழுபது", "எண்பது", "தொண்ணூறு"]


def _ta_num(n):
    if n == 0: return "பூஜ்யம்"
    if n < 20: return _ONES[n]
    if n < 100: return (_TENS[n // 10] + (" " + _ONES[n % 10] if n % 10 else "")).strip()
    if n < 1000:
        h = n // 100
        hw = ["", "நூறு", "இருநூறு", "முந்நூறு", "நானூறு", "ஐந்நூறு", "அறுநூறு", "எழுநூறு", "எண்ணூறு", "தொள்ளாயிரம்"][h]
        if n % 100 and h == 1: hw = "நூற்று"
        elif n % 100: hw = hw[:-2] + "ற்று" if hw.endswith("நூறு") else "தொள்ளாயிரத்து"
        return (hw + (" " + _ta_num(n % 100) if n % 100 else "")).strip()
    th = n // 1000
    head = "ஆயிரம்" if th == 1 else _ta_num(th) + " ஆயிரம்"
    return (head + (" " + _ta_num(n % 1000) if n % 1000 else "")).strip()


def clean(text, lang):
    t = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", "", text)
    t = t.replace("*", "").replace("#", "").replace("_", " ").replace("~", " ")
    t = re.sub(r"[\"“”‘’()\[\]{}<>]", "", t) if lang == "ta" else re.sub(r"[“”()\[\]{}<>]", "", t)
    if lang == "ta":
        t = re.sub(r"(\d{1,2}):(\d{2})", lambda m: _ta_num(int(m.group(1))) + " மணி " + (_ta_num(int(m.group(2))) + " நிமிஷம்" if int(m.group(2)) else ""), t)
        t = re.sub(r"\d+", lambda m: _ta_num(int(m.group(0))) if int(m.group(0)) < 100000 else m.group(0), t)
        t = t.replace("&", " மற்றும் ").replace("%", " சதவீதம்")
    return re.sub(r"\s+", " ", t).strip()

# ---------------------------------------------------------------- Gemini TTS
def _gemini(cfg, channel_key, lang, text, path, gender="male", tone="normal"):
    global _gem_off
    g = (cfg["tts"].get("gemini") or {})
    key = os.environ.get("GEMINI_API_KEY")
    if _gem_off or not key or not g.get("enabled", True) or lang not in (g.get("langs") or ["ta", "en"]):
        return False
    import requests
    voice = ((g.get("voices") or {}).get(gender)) or "Charon"
    style = TONE_STYLE.get(tone, TONE_STYLE["normal"])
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


def _edge(cfg, channel_key, lang, text, path, gender="male", tone="normal", child=False):
    import edge_tts
    vv = cfg["tts"]["voices"]
    vname = (vv.get(gender) or vv[channel_key])[lang]
    v = {lang: vname}
    tr, tp = TONE_EDGE.get(tone, (0, 0))
    rate0, pitch0 = _pct(vv.get("rate", "+0%"), tr), _hz(vv.get("pitch", "+0Hz"), tp + (8 if child else 0))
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


def speak(cfg, channel_key, lang, text, path, voice="narrator", tone="normal", narrator_gender="male"):
    """text-ஐ path (mp3)-ல் சேமி. voice: narrator|male|female|child. கதையின் நாயகன்/நாயகி பாலினத்துக்கு ஏற்ற குரல்."""
    text = clean(text, lang)
    voice = (voice or "narrator").lower()
    child = voice == "child"
    gender = narrator_gender if voice == "narrator" else ("female" if child else voice)
    gender = gender if gender in ("male", "female") else "male"
    tone = tone if tone in TONE_EDGE else "normal"
    if cfg["tts"]["provider"] in ("edge", "auto"):
        try:
            if _gemini(cfg, channel_key, lang, text, path, gender, tone):
                return path
        except Exception as e:  # noqa
            print(f"  Gemini TTS பிழை: {e}")
        try:
            if _edge(cfg, channel_key, lang, text, path, gender, tone, child):
                return path
        except Exception as e:  # noqa
            print(f"  TTS பிழை -> அமைதி ஆடியோ: {e}")
    _silent(text, path)
    return path
