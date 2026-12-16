"""குரல் (TTS): edge-tts (இலவச தமிழ்/ஆங்கில குரல்கள்). இல்லன்னா அமைதி ஆடியோ (டெஸ்ட் மட்டும்)."""
import asyncio, subprocess


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def _silent(text, path):
    secs = max(2.5, len(text.split()) / 2.4)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-t", f"{secs:.2f}", "-c:a", "libmp3lame", path], check=True)


def speak(cfg, channel_key, lang, text, path):
    """text-ஐ path (mp3)-ல் சேமி. எப்போதும் ஒரு கோப்பை உருவாக்கும்."""
    if cfg["tts"]["provider"] == "edge":
        try:
            import edge_tts
            v = cfg["tts"]["voices"][channel_key]

            async def go():
                await edge_tts.Communicate(text, v[lang], rate=v.get("rate", "+0%"),
                                           pitch=v.get("pitch", "+0Hz")).save(path)
            asyncio.run(go())
            if duration(path) > 0.5:
                return path
        except Exception as e:  # noqa
            print(f"  TTS பிழை -> அமைதி ஆடியோ: {e}")
    _silent(text, path)
    return path
