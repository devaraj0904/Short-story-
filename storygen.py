"""கதை உருவாக்கம்: LLM -> JSON (தமிழ் + ஆங்கிலம்). demo provider இணையம்/கீ இல்லாமல் டெஸ்ட் செய்ய."""
import json, os, random, re
import requests

SCENE_SPEC = """Each scene object (about 8 seconds, 17-26 spoken words in total, 1 to 4 lines):
 {"lines": [ {"who": "narrator|girl|boy|woman|man|grandma|grandpa|child|ghost|animal",
              "tone": "normal (DEFAULT, everyday conversational) | excited | sad | eerie | whisper (eerie/whisper ONLY at the 2-4 truly spooky moments)",
              "ta": "what this speaker says, in spoken Tamil, NO quote marks",
              "en": "same meaning in English"} ],
  LINES RULE: this is a performance. Narration is "narrator" (voiced by the hero's gender). When a character talks, put their words in their own line with their own "who" (a ghost's words are who=ghost, a cat or dog or any animal sound/words are who=animal, a girl's are girl...). Never put a character's speech inside the narrator's text. Max 2 different speakers per scene.
  "scene3d": {
    "env": "village_day|village_night|garden_day|forest_day|forest_night|road_night|bedroom_night|haunted_house",
    "camera": {"move": "push|pull|pan_left|pan_right|orbit|none", "amount": 0.5-3, "height": 0.9-1.6, "shake": 0-1,
               "focus": {"x": -1..1, "depth": 0..1}, "follow": null_or_actor_index},
    "actors": [ {"kind": "child|girl|adult|woman|grandma|grandpa|teddy|doll|ghost|animal|eyes|bus|car|cart", "species": "rabbit|cat|dog|wolf|bear|monkey|elephant|lion|tiger|cow|goat|crow|parrot|hen|fox|mouse|squirrel|tortoise (animal only; animals stand on two legs, wear shirts and talk)",
                 "from": {"x": -1..1, "depth": 0..1, "scale": 0.8-2}, "to": {"x": -1..1, "depth": 0..1, "scale": 0.8-2},
                 "start": 0-1, "end": 0-1,
                 "pose": "idle|walk|run|wave|scared|cheer|point|sad|think|laugh|sit",
                 "motion": "none|walk|hop|wave|drive|float", "talk": true_when_this_character_speaks,
                 "mood": "happy|scared|angry|sad|neutral", "facing": "toward|away|left|right", "color": "#rrggbb"} ],
    "lamps": [ {"slot": 0-5, "mode": "on|off|flicker|dies|wakes", "at": 0-1} ],
    "lights": [ {"x": -1..1, "depth": 0..1, "y": 1-3, "color": "#8fb4ff", "intensity": 0.5-3} ],
    "rain": true_or_false, "lightning": [0.5], "darkness_flicker": true_or_false } }
3D RULES: a real 3D scene is rendered, so each scene must SHOW its action: things move from -> to during the scene, a character
whose pose is wave/point/scared/run/cheer shows it. x is screen left/right (-1..1). depth 0 = near the camera, 1 = far on the horizon.
Characters stand at depth 0.05-0.35 (bedroom_night: only 0.05-0.15). Something arriving from far goes from depth 1.0 to about 0.4.
road_night has 6 street lamps (slot 0 near-left, 1 near-right, 2..5 farther): "dies" = flickers then goes dark at time "at",
"flicker" = keeps flickering, "off" = dark, "wakes" = lights up. Use lamps for tension (a lamp dying as a ghost appears).
Choose pose to match the narration (a scared character gets pose scared, mood scared). The speaker gets talk:true.
Vary env, camera move and framing between consecutive scenes. Max 3 actors per scene; keep the SAME kind, species and color for a character in every scene. Kids channel: child/girl, teddy, animals, funny kid-ghost."""

SCHEMA = """Return ONLY valid JSON (no markdown):
{ "title_ta": "...", "title_en": "...", "logline_en": "one-sentence premise",
  "narrator_gender": "male|female - the gender of the story's main character / the person telling it; if the hero is a woman or girl the whole story is narrated in a woman's voice, if a man or boy, in a man's voice",
  "moral_or_twist_en": "...", "character_sheet": "short English description of the main characters",
  "scenes": [ <<N>> scene objects ], "hashtags": ["#Shorts", "..."] }
Exactly <<N>> scenes. Total video length target: about <<LEN>> seconds.
""" + SCENE_SPEC

TAMIL_RULES = """
TAMIL RULES (very important, the Tamil is read aloud by a speech engine and must be instantly understandable):
- Write the Tamil exactly as an ordinary Tamil person SPEAKS at home or tells a story to a friend: simple, natural, spoken Tamil. No bookish, poetic or Sanskrit-heavy words, no translation-style sentences.
- Short, clear sentences (max about 12 words each). One idea per sentence.
- The story must be clear to follow: scene 1 says WHO the hero is (name, age/job) and WHERE; every scene says who does what and why; never skip a logical step; no vague or confusing lines.
- Write ALL numbers, times and dates in Tamil words (பன்னிரண்டு மணி, not 12:00). No digits, no symbols, no emojis, no brackets, no English words written in Tamil letters except very common ones (bus, phone, school).
- Names: simple common Tamil names, used consistently.
- Normal scenes sound like a friendly conversation. Spooky wording and slow mysterious style ONLY in the few truly eerie moments (mark them with tone eerie or whisper).
"""

CRAFT = """STORYCRAFT (this decides whether viewers stay to the end):
- Scene 1 is a HOOK: begin with a strange question, a mystery or a cliffhanger so nobody can swipe away.
- Keep a curiosity gap: reveal information slowly. Plant one odd clue early that pays off at the end.
- Shape for <<N>> scenes: hook, setup, a problem that grows, a surprise around the middle, the worst moment about 3/4 through, a clever resolution, then a satisfying last line or twist.
- Lively spoken sentences, with short quoted dialogue. Every scene has ONE clear visible action. Never repeat the same action twice in a row.
"""

KIDS_PROMPT = """You write stories for children aged 4-12 (grown-ups should enjoy them too) for YouTube, in Tamil and English.
Tone: warm, funny, full of curiosity and a small safe thrill (a friendly mystery). Absolutely nothing truly scary, violent or romantic.
A friendly or funny ghost, a talking toy or animal is welcome. A clear lesson about right vs wrong that the child discovers himself (never preach).
Use simple spoken Tamil (not bookish).
""" + TAMIL_RULES + CRAFT + """STORY DNA (you MUST follow it, it makes this story different from earlier ones):
<<DNA>>
Do NOT reuse these earlier premises (be clearly different in plot, characters and setting):
<<RECENT>>
""" + SCHEMA

BLACK_PROMPT = """You write ghost stories for YouTube in Tamil and English for EVERYONE: teenagers and adults love them, and a family can watch them together.
Make them properly scary AND thrilling: dread, shadows, lamps dying, whispers, a creepy doll, a chase, a heart-stopping reveal, a twist ending.
No gore, no sexual content, no graphic violence, no harm to children or animals. ORIGINAL fiction inspired by the folklore / urban-legend seed.
Change all names, places and details; never claim it is a true story. Use simple spoken Tamil.
""" + TAMIL_RULES + CRAFT + """SEED: <<SEED>>
STORY DNA (you MUST follow it, it makes this story different from earlier ones):
<<DNA>>
Do NOT reuse these earlier premises (be clearly different in plot, characters and setting):
<<RECENT>>
""" + SCHEMA

OUTLINE_PROMPT = """Plan a story, do not write the scenes yet. Return ONLY valid JSON:
{ "title_ta": "...", "title_en": "...", "logline_en": "...", "narrator_gender": "male|female (gender of the main character)", "moral_or_twist_en": "...", "character_sheet": "...",
  "hashtags": ["#Shorts", "..."], "beats": [ <<N>> one-sentence plot beats, one per scene, in order ] }
The beats must follow this storycraft: hook first, curiosity gap with an early clue that pays off, problem that grows, surprise in the middle,
worst moment about 3/4 through, clever resolution, satisfying last beat.
"""

CHUNK_PROMPT = """You are writing scenes <<A>> to <<B>> (of <<N>>) of a Tamil + English story. Story so far:
TITLE: <<TITLE>>
CHARACTERS: <<CHARS>>
ALL BEATS (one per scene):
<<BEATS>>
PREVIOUS SCENE (for continuity): <<PREV>>
Write ONLY scenes <<A>>..<<B>>, following their beats. Keep names and look of characters consistent.
Return ONLY valid JSON: { "scenes": [ ... <<K>> scene objects ... ] }
""" + TAMIL_RULES + SCENE_SPEC


def fill(text, **kw):
    for k, v in kw.items():
        text = text.replace(f"<<{k}>>", str(v))
    return text


# ---- repeat ஆகாமல் இருக்க: ஒவ்வொரு முறையும் குறியீடே random கலவையை தேர்ந்தெடுக்கும் ----
NAMES = ["Arun", "Meena", "Karthik", "Selvi", "Murugan", "Kavya", "Raja", "Lakshmi", "Vijay", "Priya", "Siva", "Nila",
         "Bala", "Anbu", "Thenmozhi", "Gopi", "Revathi", "Kumar", "Ezhil", "Jothi", "Mani", "Pavithra", "Surya", "Deepa"]
GENRES_KIDS = ["a toy that comes alive at night and teaches a lesson", "a friendly funny ghost who is scared of kids",
               "a robot learning to be kind", "a magic school-bag", "a talking animal in a village", "a mini-superhero kid with a good deed power",
               "a dinosaur in a modern city", "a festival (Pongal / Diwali) mishap", "a space trip with a naughty alien kid",
               "a haunted-looking house that is actually friendly", "a cricket match with a moral", "a magical mango tree"]
PLACES_KIDS = ["a village pond", "a school playground", "a busy market", "a mango orchard", "a train station", "a beach",
               "a temple festival", "a farm", "a hill village", "a city apartment", "a river bank", "a bus stand"]
PLACES_HORROR = ["a highway toll plaza", "a closed cinema theatre", "a rented flat", "a coconut grove", "a hostel terrace",
                 "a lonely railway gate", "a hill-station bungalow", "a night-shift factory", "a village temple tank",
                 "a government hospital ward", "a wedding hall after midnight", "a lorry on a ghat road"]
HEROES_KIDS = ["a little girl", "a boy", "a puppy", "a crow", "a monkey", "a baby elephant", "a tortoise", "a squirrel",
               "twin siblings", "a grandmother and grandson", "a street vendor's son", "a parrot"]
HEROES_HORROR = ["a night-shift nurse", "a lorry driver", "a college student", "a newly married couple", "a security guard",
                 "a village postman", "a bus conductor", "a photographer", "a delivery rider", "a retired teacher"]
LESSONS = ["honesty", "sharing", "respecting elders", "hard work", "kindness to animals", "road safety", "not bullying",
           "cleanliness", "teamwork", "patience", "gratitude", "not being greedy", "keeping promises", "saying sorry",
           "helping a stranger", "not judging by looks", "saving water", "listening to parents"]
STRUCTURES = ["ordinary day goes wrong, then fixed by a good choice", "a wrong choice and its funny consequence",
              "a mystery solved by kindness", "a race or contest with a surprise winner", "a lost-and-found story",
              "a story told as a dialogue between two animals", "a promise kept against the odds"]
TWISTS = ["the narrator was the ghost all along", "the ghost was trying to warn them", "it was a loop, it begins again",
          "the 'haunted' thing had a human cause but one detail stays unexplained", "the rescuer is not alive",
          "a small object proves it was real", "the last line reveals a date or a number", "the place never existed on any map",
          "the missing person left a message", "everybody else already knew"]
TONES = ["slow-burn dread", "sudden jump-scare at the end", "sad and haunting", "creepy with dark humor", "eerie and quiet"]


FEMALE_NAMES = ["Meena", "Selvi", "Kavya", "Lakshmi", "Priya", "Nila", "Divya", "Anitha", "Deepa", "Revathi", "Sudha", "Mythili", "Janani", "Bhuvana", "Kalai"]
MALE_NAMES = ["Arun", "Karthik", "Murugan", "Raja", "Vijay", "Siva", "Ravi", "Prakash", "Suresh", "Ganesh", "Dinesh", "Manoj", "Bala", "Kumar", "Senthil"]
WILDCARDS = ["a broken clock", "a red umbrella", "a missing key", "a singing well", "an old radio", "a muddy footprint", "a banyan tree swing",
             "a locked trunk box", "a torn photograph", "a rusty bicycle", "a whistle", "a lantern", "a wet saree on the line", "a letter without a stamp",
             "a temple bell", "a half-eaten mango", "a clay pot", "a mirror with a crack", "a paper boat", "a school bell at night",
             "a stray cat", "a kite stuck on a roof", "a tiffin carrier", "an auto-rickshaw horn", "a coin that returns"]


def make_dna(ch):
    gender = random.choice(["female", "male"])
    nm = random.choice(FEMALE_NAMES if gender == "female" else MALE_NAMES)
    extra = f"\n- Main character gender: {gender} (name: {nm}) -> narrator_gender must be {gender}\n- Must include this object/clue: {random.choice(WILDCARDS)}"
    d, t = _make_dna(ch)
    return d + extra, t


def _make_dna(ch):
    if ch["audience"] == "kids":
        return (f"- Genre: {random.choice(GENRES_KIDS)} (it must be exciting and fun for kids)\n"
                f"- Hero: {random.choice(HEROES_KIDS)} (name if human: {random.choice(NAMES)})\n"
                f"- Setting: {random.choice(PLACES_KIDS)}\n- Lesson: {random.choice(LESSONS)}\n"
                f"- Structure: {random.choice(STRUCTURES)}"), "dna"
    return (f"- Protagonist: {random.choice(HEROES_HORROR)} (name: {random.choice(NAMES)})\n"
            f"- Setting: {random.choice(PLACES_HORROR)}\n- Twist type: {random.choice(TWISTS)}\n"
            f"- Tone: {random.choice(TONES)}"), "dna"


from demo_stories import DEMO  # noqa


def _load_seed(path="seeds/blackstory_seeds.txt"):
    lines = [l.strip() for l in open(path, encoding="utf-8") if l.strip() and not l.startswith("#")]
    return random.choice(lines) if lines else "an abandoned house at night"


def _extract_json(text):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


# ---- இலவச LLM வழங்குநர்கள் (எல்லாம் ஒரே 'chain'-ல; ஒண்ணு தோற்றா அடுத்தது) ----
OPENAI_STYLE = {
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", "openai/gpt-oss-120b"),
    "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY", "deepseek/deepseek-chat-v3.1:free"),
    "nvidia": ("https://integrate.api.nvidia.com/v1/chat/completions", "NVIDIA_API_KEY", "meta/llama-3.3-70b-instruct"),
}


def order(chain, k):
    """Gemini-தான் நல்ல தமிழ்: முதல் 3 முயற்சி அதுக்கே; பிறகு மத்தவை"""
    return chain[0] if k < 3 else chain[k % len(chain)]


def available_providers(cfg):
    keys = {"anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY",
            "openrouter": "OPENROUTER_API_KEY", "nvidia": "NVIDIA_API_KEY"}
    return [p for p in cfg["llm"].get("chain", [cfg["llm"]["provider"]]) if os.environ.get(keys.get(p, ""), "")]


def _call_one(cfg, prov, prompt, temp):
    if prov == "anthropic":
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=180,
                          headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                          json={"model": cfg["llm"]["anthropic_model"], "max_tokens": 16000, "temperature": min(temp, 1.0),
                                "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status()
        return r.json()["content"][0]["text"]
    if prov == "gemini":
        r = None
        for m in [cfg["llm"]["gemini_model"]] + list(cfg["llm"].get("gemini_backup", [])):
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                              headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=300,
                              json={"contents": [{"parts": [{"text": prompt}]}],
                                    "generationConfig": {"responseMimeType": "application/json", "temperature": temp}})
            if r.status_code not in (404, 429, 500, 503):
                break
            print(f"  Gemini {r.status_code} ({m})")
        r.raise_for_status()
        parts = r.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))
    if prov in OPENAI_STYLE:
        url, env, default_model = OPENAI_STYLE[prov]
        model = cfg["llm"].get(f"{prov}_model", default_model)
        r = requests.post(url, timeout=180, headers={"Authorization": f"Bearer {os.environ[env]}"},
                          json={"model": model, "temperature": temp, "max_tokens": 16000,
                                "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    raise ValueError(prov)


def _tokens(t):
    return set(re.findall(r"[a-z]{3,}", t.lower()))


def too_similar(story, history, thresh=0.45):
    new = _tokens(story.get("title_en", "") + " " + story.get("logline_en", ""))
    for h in history[-60:]:
        old = _tokens((h if isinstance(h, str) else h.get("title", "") + " " + h.get("logline", "")))
        if new and old and len(new & old) / len(new | old) >= thresh:
            return h
    return None


SECONDS_PER_SCENE = 8.0


def scene_count(length):
    return max(4, round(length / SECONDS_PER_SCENE))


def _prompt(ch, dna, recent, seed, n, length):
    base = KIDS_PROMPT if ch["audience"] == "kids" else BLACK_PROMPT
    return fill(base, DNA=dna, RECENT=recent, SEED=seed, N=n, LEN=length)


def _norm_lines(story):
    """lines -> ta/en (தலைப்புக்கும் கேப்ஷனுக்கும்) ; பழைய வடிவத்துக்கு ஒரு narrator வரி"""
    for x in story.get("scenes", []):
        ls = x.get("lines")
        if ls:
            ls = [l for l in ls if isinstance(l, dict) and (l.get("ta") or l.get("en"))]
            for l in ls:
                l["who"] = str(l.get("who", "narrator")).lower().strip()
                l["tone"] = str(l.get("tone", "normal")).lower().strip()
            x["lines"] = ls
            x["ta"] = " ".join((l.get("ta") or "").strip() for l in ls).strip()
            x["en"] = " ".join((l.get("en") or "").strip() for l in ls).strip()
        elif x.get("ta") and x.get("en"):
            x["lines"] = [{"who": "narrator", "tone": x.get("tone", "normal"), "ta": x["ta"], "en": x["en"]}]
    g = str(story.get("narrator_gender", "male")).lower()
    story["narrator_gender"] = "female" if g.startswith("f") else "male"
    return story


def _validate(story, n):
    _norm_lines(story)
    sc = story["scenes"]
    assert len(sc) >= max(4, int(n * 0.8)) and all("ta" in x and "en" in x for x in sc), "காட்சி குறைவு"
    for x in sc:
        assert isinstance(x.get("scene3d"), dict) and x["scene3d"].get("actors") is not None, "scene3d இல்ல"
    return story


def _long_story(cfg, prov, ch, dna, recent, seed, n, length, temp):
    """5 நிமிஷம் போன்ற நீண்ட கதை: முதல்ல கதைச் சட்டம் (beats), பிறகு 8 காட்சி துண்டுகளா."""
    base = _prompt(ch, dna, recent, seed, n, length)
    head = base[:base.index("Return ONLY valid JSON")]          # விதிகள் மட்டும்
    out = _extract_json(_call_one(cfg, prov, head + fill(OUTLINE_PROMPT, N=n), temp))
    beats = out["beats"]
    assert len(beats) >= n * 0.8, "beats குறைவு"
    scenes, k = [], 7
    for a in range(0, len(beats), k):
        b = min(len(beats), a + k)
        prev = (scenes[-1]["en"] if scenes else "(start)")
        p = fill(CHUNK_PROMPT, A=a + 1, B=b, N=len(beats), TITLE=out["title_en"], CHARS=out.get("character_sheet", ""),
                 BEATS="\n".join(f"{i+1}. {t}" for i, t in enumerate(beats)), PREV=prev, K=b - a)
        chunk = _extract_json(_call_one(cfg, prov, head + p, temp))["scenes"]
        scenes += chunk
    out["scenes"] = scenes
    out.pop("beats", None)
    return out


def generate(cfg, channel_key, ch, history, only_provider=None, length=None):
    """ஒரு கதையை (dict) திருப்பு. length = வினாடி (30 / 60 / 180 / 300...). history = முந்தைய {title, logline}."""
    length = int(length or ch.get("length_seconds") or cfg.get("story", {}).get("length_seconds", 60))
    n = scene_count(length)
    if cfg["llm"]["provider"] == "demo":
        s = json.loads(json.dumps(DEMO[channel_key]))
        s["seed"] = "demo"
        return s
    recent = "\n".join(f"- {h if isinstance(h, str) else h['title'] + ': ' + h.get('logline', '')}" for h in history[-25:]) or "- none"
    chain = [only_provider] if only_provider else available_providers(cfg)
    if not chain:
        raise RuntimeError("எந்த LLM key-உம் இல்ல (GEMINI_API_KEY / GROQ_API_KEY / OPENROUTER_API_KEY ...)")
    last_err = None
    for attempt in range(6):
        dna, _ = make_dna(ch)
        seed = _load_seed() if ch["audience"] != "kids" else "kids"
        prov = order(chain, attempt)
        temp = 1.0 + 0.1 * (attempt // len(chain))
        try:
            if n > 10:
                story = _long_story(cfg, prov, ch, dna, recent, seed, n, length, temp)
            else:
                story = _extract_json(_call_one(cfg, prov, _prompt(ch, dna, recent, seed, n, length), temp))
            _validate(story, n)
            dup = too_similar(story, history)
            if dup:
                print(f"  ஏற்கனவே இருக்கிற கதை மாதிரி இருக்கு ({dup}) -> மீண்டும்")
                continue
            story["seed"], story["dna"], story["provider"], story["length_seconds"] = seed, dna, prov, length
            return story
        except Exception as e:  # noqa
            last_err = e
            print(f"  [{prov}] பிழை (முயற்சி {attempt+1}): {str(e)[:120]}")
    raise RuntimeError(f"கதை உருவாக்க முடியவில்லை: {last_err}")
