"""குரல் (TTS) — மனிதக் குரல் போல கதை சொல்ல:
 1) Gemini TTS (இலவசம், மிகவும் இயல்பான, உணர்ச்சியோட) — கீ இருந்தா; வரம்பு முடிஞ்சா தானா அடுத்ததுக்கு
 2) edge-tts (இலவசம்) — வாக்கியம் வாக்கியமா ஏற்ற இறக்கம் + இடைவெளி சேர்த்து, லேசான audio மெருகு
 3) அமைதி ஆடியோ (டெஸ்ட் மட்டும்)"""
import asyncio, base64, os, random, re, subprocess, tempfile, time

_gem_off = False
LOG = []   # எந்த குரல் எஞ்சின் பயன்பட்டது (log-ல் காட்ட)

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

# ---------------------------------------------------------------- பாத்திரக் குரல்கள்
# who -> (Gemini voice, style, edge gender, edge rate%, edge pitchHz)
def _cast(who, narrator_gender, g):
    nv = (g.get("voices") or {})
    narr = nv.get(narrator_gender, "Sulafat" if narrator_gender == "female" else "Charon")
    table = {
        "narrator": (narr, "", narrator_gender, 0, 0),
        "girl": (nv.get("girl", "Leda"), "a young girl's voice", "female", 2, 8),
        "boy": (nv.get("boy", "Puck"), "a young boy's voice", "male", 2, 6),
        "woman": (nv.get("woman", "Sulafat"), "a grown woman's voice", "female", 0, 0),
        "man": (nv.get("man", "Charon"), "a grown man's voice", "male", 0, 0),
        "grandma": (nv.get("grandma", "Gacrux"), "an old grandmother's slightly shaky, kind voice", "female", -8, -4),
        "grandpa": (nv.get("grandpa", "Algenib"), "an old grandfather's slow, gravelly voice", "male", -8, -6),
        "child": (nv.get("child", "Zephyr"), "a small child's high-pitched cute voice", "female", 4, 14),
        "ghost": (nv.get("ghost", "Algenib"), "a ghost: hollow, raspy, growling, echoing, slow and creepy voice", "male", -22, -22),
        "animal": (nv.get("animal", "Puck"), "a playful high-pitched animal-like voice, with a little meow or bark sound", "female", 8, 24),
    }
    return table.get(who, table["narrator"])


# ---------------------------------------------------------------- Gemini TTS
def _gem_request(model, voice, style, text, key):
    import requests
    base = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    if model.startswith("gemini-3.8"):
        part = {"text": text}
        if style: part["speech_metadata"] = {"style": style}
        body = {"contents": [{"role": "user", "parts": [part]}],
                "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}}}
    else:  # பழைய மாடல்கள்
        prompt = (f"{style}. Read aloud:\n{text}" if style else text)
        body = {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    return requests.post(base, headers={"x-goog-api-key": key}, json=body, timeout=180)


def _gem_line(cfg, text, voice, style, out):
    """ஒரு வரியை Gemini-யால் பேச வை -> out (wav). வெற்றி: True"""
    global _gem_off
    g = cfg["tts"].get("gemini") or {}
    key = os.environ.get("GEMINI_API_KEY")
    models = g.get("models") or [g.get("model", "gemini-3.8-flash-tts")]
    gap = float(g.get("min_gap_seconds", 6.5))
    for model in models:
        for attempt in range(3):
            try:
                global _last_call
                wait = gap - (time.time() - _last_call)
                if wait > 0: time.sleep(wait)
                r = _gem_request(model, voice, style, text, key)
                _last_call = time.time()
                if r.status_code == 429:
                    print(f"  Gemini TTS 429 ({model}) - காத்திருக்கிறேன்")
                    time.sleep(30 if attempt < 2 else 1)
                    continue
                if r.status_code >= 400:
                    print(f"  Gemini TTS {r.status_code} ({model}): {r.text[:160]}")
                    break          # அடுத்த மாடல்
                parts = r.json()["candidates"][0]["content"]["parts"]
                data = next(p["inlineData"] for p in parts if "inlineData" in p)
                raw = base64.b64decode(data["data"])
                mime = data.get("mimeType", "")
                if raw[:4] == b"RIFF":
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "pipe:0", "-ar", "24000", "-ac", "1", out], input=raw, check=True)
                else:
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "pipe:0", out], input=raw, check=True)
                if duration(out) > 0.3:
                    return True
            except Exception as e:  # noqa
                print(f"  Gemini TTS பிழை ({model}): {str(e)[:120]}")
                time.sleep(2)
    return False


_last_call = 0.0


# ---------------------------------------------------------------- edge-tts (இரண்டாம் தேர்வு)
def _pct(base, delta):
    b = int(str(base).replace("%", "").replace("+", "") or 0)
    return f"{b + delta:+d}%"


def _hz(base, delta):
    b = int(str(base).replace("Hz", "").replace("+", "") or 0)
    return f"{b + delta:+d}Hz"


def _edge_line(cfg, lang, text, egender, erate, ehz, tone, out):
    import edge_tts
    vv = cfg["tts"]["voices"]
    vname = vv[egender][lang]
    tr, tp = TONE_EDGE.get(tone, (0, 0))
    rate, pitch = _pct(vv.get("rate", "+0%"), tr + erate), _hz(vv.get("pitch", "+0Hz"), tp + ehz)
    mp3 = out + ".e.mp3"

    async def go():
        await edge_tts.Communicate(text, vname, rate=rate, pitch=pitch).save(mp3)
    asyncio.run(go())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "24000", "-ac", "1", out], check=True)
    os.remove(mp3)
    return duration(out) > 0.3


def speak(cfg, channel_key, lang, scene, path, narrator_gender="male"):
    """scene (dict: lines/ta/en) -> path (mp3). ஒவ்வொரு வரிக்கும் அந்த பாத்திரத்தின் குரல்."""
    global _gem_off
    g = cfg["tts"].get("gemini") or {}
    lines = scene.get("lines") if isinstance(scene, dict) else None
    if not lines:
        lines = [{"who": "narrator", "tone": scene.get("tone", "normal") if isinstance(scene, dict) else "normal",
                  "ta": scene.get("ta", ""), "en": scene.get("en", "")}] if isinstance(scene, dict) else [{"who": "narrator", "tone": "normal", "ta": scene, "en": scene}]
    tmp = tempfile.mkdtemp()
    segs = []; speak.lines = []; clock = 0.0
    if cfg["tts"]["provider"] in ("edge", "auto", "gemini"):
        for i, l in enumerate(lines):
            text = clean(l.get(lang) or "", lang)
            if not text: continue
            who = l.get("who", "narrator")
            tone = l.get("tone", "normal") if l.get("tone") in TONE_EDGE else "normal"
            gv, gstyle, eg, er, eh = _cast(who, narrator_gender, g)
            style = TONE_STYLE[tone] if who == "narrator" else (gstyle + ". " + TONE_STYLE.get(tone, ""))
            f = os.path.join(tmp, f"l{i}.wav")
            ok, engine = False, ""
            if not _gem_off and os.environ.get("GEMINI_API_KEY") and g.get("enabled", True) and lang in (g.get("langs") or ["ta", "en"]):
                ok = _gem_line(cfg, text, gv, style, f); engine = f"gemini:{gv}"
                if not ok:
                    _gem_fail = getattr(speak, "_fails", 0) + 1; speak._fails = _gem_fail
                    if _gem_fail >= 3: _gem_off = True; print("  Gemini TTS தொடர்ந்து தோல்வி -> edge-tts")
            if not ok:
                try:
                    ok = _edge_line(cfg, lang, text, eg, er, eh, tone, f); engine = f"edge:{eg}"
                except Exception as e:  # noqa
                    print(f"  TTS பிழை: {str(e)[:100]}")
            if ok:
                LOG.append(engine); print(f"  குரல்[{who}/{tone}] <- {engine}")
                sil = os.path.join(tmp, f"p{i}.wav")
                pause = 0.35 if tone in ("eerie", "whisper") else 0.22
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{pause}", sil], check=True)
                segs += [f, sil]; d_ = duration(f); speak.lines.append({"i": i, "who": who, "s": round(clock, 3), "e": round(clock + d_, 3)}); clock += d_ + pause
    if segs:
        lst = os.path.join(tmp, "l.txt")
        open(lst, "w").write("".join(f"file '{x}'\n" for x in segs))
        raw = os.path.join(tmp, "all.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-ar", "24000", "-ac", "1", raw], check=True)
        _polish(raw, path)
        if duration(path) > 0.5:
            return path
    full = " ".join((l.get(lang) or "") for l in lines)
    _silent(full, path)
    return path
