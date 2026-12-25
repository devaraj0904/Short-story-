"""பயன்பாடு:
  python run.py demo                      # இணையம்/கீ இல்லாம டெஸ்ட் (outputs/ல வீடியோ)
  python run.py make --channel kids       # 1 கதை -> வீடியோ (அப்லோட் இல்லை)
  python run.py daily                     # தினசரி: எல்லா சேனலும், உருவாக்கி + திட்டமிட்டு அப்லோட்
  python run.py daily --no-upload         # உருவாக்க மட்டும்
  python run.py llmtest --channel blackstory   # எந்த இலவச LLM நல்ல கதை எழுதுதுன்னு ஒப்பிட
"""
import argparse, datetime as dt, json, os, yaml

import render, storygen, youtube

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
HIST = "state/history.json"


def load_hist():
    return json.load(open(HIST)) if os.path.exists(HIST) else {}


def save_hist(h):
    os.makedirs("state", exist_ok=True)
    json.dump(h, open(HIST, "w"), ensure_ascii=False, indent=1)


def next_slot(hhmm, after):
    h, m = map(int, hhmm.split(":"))
    t = after.replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t > after else t + dt.timedelta(days=1)


def description(story, ch, lang_caps):
    disc = ("AI உதவியுடன் உருவாக்கப்பட்ட கற்பனைக் கதை. | AI-assisted fictional story."
            if ch["audience"] != "kids" else
            "AI உதவியுடன் உருவாக்கப்பட்ட சிறுவர் கதை. | AI-assisted kids story.")
    return (f"{story['title_ta']} | {story['title_en']}\n\n{disc}\n"
            + ("இது முழுக்க கற்பனை; எந்த உண்மை நபர்/சம்பவத்தையும் குறிக்காது.\n" if ch["audience"] != "kids" else "")
            + "\n" + " ".join(story.get("hashtags", ["#Shorts"])))


def process(cfg, key, ch, hist, upload, slots, idx, outroot, length=None):
    story = storygen.generate(cfg, key, ch, hist.get(key, []), length=length)
    print(f"[{key}] {story['title_ta']} / {story['title_en']}")
    stamp = dt.datetime.now(IST).strftime("%Y%m%d_%H%M")
    results = []
    for n, (vlang, caps) in enumerate(render.variants(ch["mode"])):
        tag = f"{key}_{stamp}_{idx}_{vlang}"
        path, secs = render.render(cfg, key, ch, story, vlang, caps, os.path.join(outroot, key), tag)
        print(f"  வீடியோ: {path} ({secs:.0f}s)")
        if upload:
            when = slots[(idx + n) % len(slots)]
            title = (story["title_ta"] + " | " + story["title_en"]) if len(caps) > 1 or vlang == "ta" else story["title_en"]
            is_short = secs <= 178          # 3 நிமிஷத்துக்குள்ளதான் Shorts
            title = f"{title} #Shorts" if is_short else title
            vid = youtube.upload(ch["oauth_prefix"], path, title, description(story, ch, caps),
                                 [t.strip("#") for t in story.get("hashtags", [])] + (["Shorts"] if is_short else []),
                                 when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                                 ch["made_for_kids"], vlang)
            print(f"  அப்லோட் ✔ https://youtu.be/{vid}  (பப்ளிஷ்: {when:%d-%b %H:%M} IST)")
        results.append(path)
    hist.setdefault(key, []).append({"title": story["title_en"], "logline": story.get("logline_en", "")})
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["demo", "make", "daily", "llmtest"])
    ap.add_argument("--channel")
    ap.add_argument("--count", type=int)
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--length", type=int, help="கதை நீளம் வினாடியில்: 30, 60, 180, 300 ...")
    a = ap.parse_args()
    cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
    hist = load_hist()
    if a.cmd == "demo":
        cfg["llm"]["provider"], cfg["image"]["provider"], cfg["tts"]["provider"] = "demo", "procedural", cfg["tts"]["provider"]
        for key, ch in cfg["channels"].items():
            process(cfg, key, ch, {}, False, [], 0, "outputs/demo", length=a.length)
        return
    if a.cmd == "llmtest":   # ஒவ்வொரு LLM-ம் எழுதும் கதையை ஒப்பிட்டுப் பார்க்க
        key = a.channel or "blackstory"
        for p in storygen.available_providers(cfg):
            try:
                st = storygen.generate(cfg, key, cfg["channels"][key], [], only_provider=p, length=a.length)
                print(f"\n=== {p} ===\n{st['title_ta']} / {st['title_en']}\n{st.get('logline_en','')}")
                for sc in st["scenes"]:
                    print(" -", sc["ta"])
            except Exception as e:  # noqa
                print(f"\n=== {p} === தோல்வி: {e}")
        return
    if a.channel:
        c = a.channel.strip().lower().replace(" ", "")
        if c not in cfg["channels"]:
            c = "kids" if c.startswith(("kid", "kut", "child")) else ("blackstory" if c.startswith(("black", "ghost", "bs")) else c)
        if c not in cfg["channels"]:
            raise SystemExit("channel தப்பு: kids அல்லது blackstory மட்டும் போடுங்க")
        a.channel = c
    chans = {a.channel: cfg["channels"][a.channel]} if a.channel else cfg["channels"]
    upload = a.cmd == "daily" and not a.no_upload
    now = dt.datetime.now(IST) + dt.timedelta(minutes=30)
    made = failed = 0
    for key, ch in chans.items():
        if upload and not all(os.environ.get(f"YT_{k}_{ch['oauth_prefix']}") for k in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN")):
            # YouTube அனுமதி இல்லாம வீடியோ செஞ்சா அப்லோட் ஆகாது: நேரமும் AI அளவும் வீண்
            print(f"::warning::[{key}] YouTube இணைப்பு (YT_*_{ch['oauth_prefix']} secrets) இன்னும் போடல - இந்த சேனல் தவிர்க்கப்பட்டது")
            continue
        slots = sorted(next_slot(s, now) for s in ch["publish_slots_ist"])
        count = a.count or (ch["stories_per_day"] if a.cmd == "daily" else 1)
        for i in range(count):
            try:
                process(cfg, key, ch, hist, upload, slots, i, "outputs", length=a.length)
                made += 1
            except Exception as e:  # ஒரு கதை தோல்வியடைந்தாலும் மற்றவை தொடரும்
                failed += 1
                print(f"::error::✖ [{key} #{i}] தோல்வி: {e}")
            save_hist(hist)
    if failed and not made:
        raise SystemExit("எந்த வீடியோவும் உருவாகல")   # GitHub-ல் சிவப்பா காட்டும் (முன்பு தோற்றாலும் பச்சையா இருந்தது)


if __name__ == "__main__":
    main()
