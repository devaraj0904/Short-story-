"""தினமும் எந்த வகை வீடியோ, எந்த தலைப்பு, என்ன வசனம். ஒரே தலைப்பு இரண்டாவது முறை வராது (state/history.json)."""
import copy, json, random
import storygen, topics
from products import PRODUCTS
from storygen import _call_one, _extract_json, available_providers, TAMIL_RULES

PLAYLIST = {  # (சேனல் பார்வையாளர், வகை) -> playlist பெயர்
    ("kids", "moral"): "குட்டி நல்ல கதைகள் | Good Stories for Kids", ("kids", "comedy"): "சிரிப்போ சிரிப்பு | Funny Kids Stories",
    ("kids", "making"): "இது எப்படி தயாராகுது? (குட்டீஸ்) | How It's Made for Kids", ("kids", "evolve"): "அப்போ இப்போ எப்போ? (குட்டீஸ்) | Then, Now, Next for Kids", ("kids", "nature"): "இயற்கை நண்பர்கள் | Nature Friends",
    ("general", "making"): "பொருள் பிறந்த கதை | How Things Are Made", ("general", "evolve"): "அதுக்கு அப்புறம் என்ன? | What Came Next", ("general", "nature"): "மண்ணும் மரமும் | Soil and Trees",
    ("general", "comedy"): "சிரிச்சுட்டுப் போங்க | Tamil Comedy Shorts", ("general", "moral"): "ஒரு நிமிஷ கருத்து | One Minute Wisdom", ("general", "ghost"): "பேய்க் கதைகள் | Black Story Ghost Stories"}
ROTA = {"kids": [("moral", "making"), ("comedy", "nature"), ("moral", "evolve"), ("comedy", "making"), ("nature", "moral"), ("making", "comedy"), ("evolve", "moral")],
        "general": [("evolve", "ghost"), ("making", "comedy"), ("nature", "ghost"), ("evolve", "moral"), ("making", "ghost"), ("comedy", "nature"), ("ghost", "making")]}
FACT = {"making": PRODUCTS, "evolve": topics.EVOLVE, "nature": topics.NATURE}


def todays(aud, ordinal, count):
    r = ROTA[aud]; out, d = [], ordinal
    while len(out) < count:
        out += [f for f in r[d % len(r)] if f not in out or count > 6]; d += 1
    return out[:count]


def llm(cfg, prompt, temp=0.9, tries=5, check=None):
    ch = available_providers(cfg); err = None
    if not ch: raise RuntimeError("LLM key இல்ல (GEMINI_API_KEY)")
    for k in range(tries):
        try:
            r = _extract_json(_call_one(cfg, storygen.order(ch, k), prompt, temp))
            if check: check(r)
            return r
        except Exception as e:  # noqa
            err = e; import time; time.sleep(8 + 12 * k); print(f"  [LLM] முயற்சி {k + 1}: {str(e)[:140]}")
    raise RuntimeError(f"வசனம் எழுத முடியல: {err}")


SAY = """You write the voice-over of a short 3D video in Tamil with English subtitles. AUDIENCE: <<AUD>>.
TOPIC: <<TOPIC>>. The pictures are fixed: one line of narration block per shot, in this order. Each shot has its true facts:
<<SHOTS>>
RULES:
- Use ONLY these facts. Do not add any other number, date, name or claim. If unsure, leave it out. A guess about the future must be said as a guess.
- Give this video its own angle, not the usual "how it works" lecture: <<ANGLE>>.
- 14 to 22 spoken Tamil words per shot. The first shot must make the viewer curious in its first three words. Connect each shot to the next (because, but, so).
- Put one light, clean joke or funny comparison from daily Tamil life in at least two shots. The last shot ends with the question for viewers.
- "label": a tiny Tamil tag shown on screen, max 3 words (a year, a stage name), or "".
<<TAMIL>>
Return ONLY valid JSON: {"title_ta": "catchy, max 45 characters", "title_en": "max 45 characters", "logline_en": "one sentence", "narrator_gender": "male|female", "hashtags": ["#Shorts", "3 to 5 more"], "scenes": [{"ta": "...", "en": "...", "label": "..."}]} with exactly <<N>> scenes."""

ANGLES = ["the object itself tells its own life story in first person (I was ...)", "a curious grandchild's question answered like a friend over tea", "a detective solving why each step is needed", "a countdown where each step has a surprise", "what would go wrong if this step was skipped", "a running cricket-style commentary", "a letter to someone living a hundred years from now"]


def facts_video(cfg, kind, aud, hist, avoid=()):
    used = {h.get("topic") for ch in hist.values() for h in ch if isinstance(h, dict)}; pool = [k for k in FACT[kind] if f"{kind}:{k}" not in used]
    if pool: key = random.choice(pool); ta, en, shots = FACT[kind][key]
    else: key, ta, en, shots = invent(cfg, kind, used)
    n = len(shots); angle = random.choice(ANGLES)
    p = storygen.fill(SAY, AUD="children aged 5 to 12, very simple words, playful" if aud == "kids" else "teenagers and adults, warm and smart, never childish", TOPIC=f"{ta} / {en}", SHOTS="\n".join(f"{i + 1}. {s[2]}" for i, s in enumerate(shots)), ANGLE=angle, TAMIL=TAMIL_RULES, N=n)
    if avoid: p += "\nThese titles already exist on YouTube, make yours clearly different: " + "; ".join(avoid)

    def ok(r): assert len(r["scenes"]) == n and all(x.get("ta") and x.get("en") for x in r["scenes"]), "காட்சி எண்ணிக்கை தப்பு"
    st = llm(cfg, p, 0.9, check=ok)
    for x, (shot, par, _) in zip(st["scenes"], shots): x["shot"] = [kind, shot, par]
    storygen._norm_lines(st); st["topic"] = f"{kind}:{key}"; st["angle"] = angle
    return st


INV = {"making": """Allowed shots (name: parameters):
 hero {"items":[ITEM], "bg":"#rrggbb"}; raw {"grain":"chips|beans|pellets|granules","color":"#rrggbb","finish":FIN}; melt {"color":"#rrggbb","glow":0|1}; roll {"color":"#rrggbb","finish":FIN,"glow":0|1};
 cut {"color":"#rrggbb","finish":FIN,"item_out":ITEM}; press {"item_in":ITEM,"item_out":ITEM,"steam":false}; tunnel {"mode":"heat|cool|paint|wash","color":"#rrggbb","item_in":ITEM,"item_out":ITEM};
 pour {"color":"#rrggbb","item":ITEM}; blow {"color":"#rrggbb","glow":0|1,"item_out":ITEM(bottle)}; assemble {"item_in":ITEM,"item_out":ITEM,"part":ITEM}; inspect {"item":ITEM}; pack {"item":ITEM,"brand":"red"}
 ITEM = {"shape":"bar|bottle|jar|candle|brick|coin|disc|biscuit|ball|marble|crayon|soapbar|tyre|sheet|stack|lollipop|cylinder|box","color":"#rrggbb","finish":FIN}  FIN = chocolate|plastic|metal|gold|glass|wood|clay|wax|soap|dough|baked|rubber|paper|candy|stone
Choose an everyday product whose finished look is really one of these shapes. First and last shot are "hero".""",
 "evolve": """Allowed shot: stage {"model":"MODEL","bg":"#rrggbb"} with MODEL = """ + "|".join(["cart", "motorwagen", "oldcar", "sedan", "modern", "flying", "torch", "oillamp", "bulb", "led", "solar", "drum", "letter", "rotary", "brick", "keypad", "smart", "glasses", "sundial", "sandclock", "pendulum", "watch", "smartwatch", "stonetablet", "palmleaf", "typewriter", "laptop", "voiceorb"]) + """ (brick = first mobile phone). Pick a fresh idea that connects these things in an unusual way: what people complained about, and what came next.""",
 "nature": """Allowed shots: seed {"g0":0-1,"g1":0-1,"rain":0|1,"worm":0|1} (underground sprouting), plant {"g0":0-1,"g1":0-1,"fruit":"tomato|brinjal|lemon|chili|guava","water":0|1,"warm":0|1} (potted plant growing), treegrow {"g0":0-1,"g1":0-1,"dry":0|1}, bee {"color":"#rrggbb"} (flower with a bee). Practical and true for Tamil Nadu homes."""}


def invent(cfg, kind, used):
    """கையில் உள்ள தலைப்புகள் முடிஞ்சா புதுசு; உண்மைகளை இன்னொரு முறை தனியா சரிபார்க்கும்"""
    allowed = {"making": "hero raw melt roll cut press tunnel pour blow assemble inspect pack", "evolve": "stage", "nature": "seed plant treegrow bee"}[kind].split()

    def ok(r):
        assert 7 <= len(r["shots"]) <= 10 and r["key"]
        for s in r["shots"]: assert s["shot"] in allowed and isinstance(s["params"], dict) and s["fact"]
        if kind == "evolve":
            from_models = INV["evolve"]; assert all(s["params"].get("model") in from_models for s in r["shots"])
        if kind == "making":
            need = dict(hero=["items"], press=["item_in", "item_out"], tunnel=["item_in", "item_out"], cut=["item_out"], pour=["item"], blow=["item_out"], assemble=["item_in", "item_out"], inspect=["item"], pack=["item"])
            for s in r["shots"]: assert all(k in s["params"] for k in need.get(s["shot"], []))
    base = f"""Plan a new {kind} video topic not in this list: {sorted(x for x in used if x and x.startswith(kind))}.\n{INV[kind]}
Every "fact" is one well-established, textbook-level fact in plain English (first: a curious hook; last: a closing question). No disputed or uncertain claims, no exact numbers unless commonly known.
Return ONLY JSON {{"key":"short_english_slug","title_ta":"...","title_en":"...","shots":[{{"shot":"...","params":{{}},"fact":"..."}}]}} with 8 shots."""
    r = llm(cfg, base, 0.9, check=ok)
    r = llm(cfg, "You are a strict fact checker. In this plan, correct or replace with a safe general statement every fact that is wrong, exaggerated or that you are not fully sure about. Keep structure, shots and params exactly.\nReturn ONLY the JSON.\n" + json.dumps(r, ensure_ascii=False), 0.2, check=ok)
    return r["key"], r["title_ta"], r["title_en"], [(s["shot"], s["params"], s["fact"]) for s in r["shots"]]


COMEDY = ["a crow who opens a tea shop", "a buffalo stuck in a video call", "a boy who bargains with a ghost about homework", "a hen who thinks her egg is lost but sits on it", "a lion who is afraid of the dentist goat", "a grandfather learning selfies", "a dog who guards the wrong house for ten years", "a fox who starts a grape complaint office", "two crows gossiping about humans",
          "a tortoise food-delivery rider", "a ghost who cannot scare anyone because everyone looks at the phone", "a monkey who becomes a tailor", "a cat who joins a mouse yoga class", "an elephant trying to hide", "a parrot that repeats family secrets when guests come", "a goat who eats the exam paper"]
MORAL = ["waste of food", "charging the neighbour's goodwill", "listening before answering", "a small lie that keeps growing", "respecting the person who cleans our street", "saving water at the public tap", "a promise to a tree", "sharing credit", "money lent between friends", "screen time and a waiting grandmother", "helping without posting it", "forgiving first", "being late", "fear of failing", "comparing children"]


def fiction(cfg, chkey, ch, kind, hist, length):
    c = copy.deepcopy(ch); aud = ch["audience"]; h = [x for v in hist.values() for x in v if isinstance(x, dict)]
    used = " ".join(x.get("dna", "") for x in h[-60:])
    if kind == "ghost": return storygen.generate(cfg, chkey, c, h, length=length)
    seed = random.choice([s for s in (COMEDY if kind == "comedy" else MORAL) if s not in used] or (COMEDY if kind == "comedy" else MORAL))
    if kind == "comedy": extra = f"- THIS IS A COMEDY. Starting idea: {seed}. Clean situational Tamil humour: a silly misunderstanding that keeps growing, quick talk between two characters, a punchline in the last scene nobody expects. Never laugh at anyone's body, caste, religion, language, job or disability. The lesson is optional.\n- Use poses laugh, cheer, think, run a lot."
    else: extra = f"- THIS IS A STORY WITH A GOOD THOUGHT about: {seed}. Not preachy: the character discovers it through what happens. {'Heroes: children or animals.' if aud == 'kids' else 'Heroes: grown-ups in real daily life, no magic, no ghost.'}"
    old, orig = storygen.make_dna, ch["audience"]
    def dna(_):
        nm = random.choice(storygen.FEMALE_NAMES + storygen.MALE_NAMES); return extra + f"\n- Main human name if needed: {nm}\n- Setting: {random.choice(storygen.PLACES_KIDS)}\n- Include: {random.choice(storygen.WILDCARDS)}", "dna"
    storygen.make_dna = dna; c["audience"] = "kids"
    old_p = storygen.KIDS_PROMPT
    if orig != "kids": storygen.KIDS_PROMPT = storygen.KIDS_PROMPT.replace("You write stories for children aged 4-12 (grown-ups should enjoy them too)", "You write short stories for teenagers and adults (family-safe)").replace("the child discovers himself", "the character discovers")
    try: st = storygen.generate(cfg, chkey, c, h, length=length)
    finally: storygen.make_dna = old; storygen.KIDS_PROMPT = old_p
    st["dna"] = seed; return st


EDIT = """You are a native Tamil speaker from Tamil Nadu, a radio storyteller and strict editor. Below are the lines of a short video (Tamil + English meaning).
Rewrite EVERY Tamil line so that it sounds exactly like a person in Tamil Nadu talking to a friend (spoken Tamil: வந்துச்சு, பண்ணாங்க, இருக்கு, சொல்றேன்; never வந்தது, செய்தனர், உள்ளது, என்று கணிக்கலாம்).
Check each line: is every word a real Tamil word or a very common English word people really say? Is the grammar right? Does the sentence make sense on its own and follow from the previous one? Is the comparison sensible? A comparison must be literally true in Tamil daily life (say what is the same); if it is forced, delete it and speak plainly. Fix or replace anything strange, translated-sounding, unclear or unfunny.
The last line must hold a clear, specific question that a viewer can answer in a comment (not "what is this?"). If the video is for children, comments are switched off on YouTube: ask them to tell a parent or friend instead, never "comment".
AUDIENCE: <<AUD>>.
Keep the facts, the meaning, the speaker and the length (at most 20 words a line). Do not add new facts. Numbers as Tamil words. Also fix the titles: a natural, catchy Tamil title of at most 40 characters.
Return ONLY JSON: {"title_ta":"...","title_en":"...","lines":[{"i":0,"ta":"...","en":"matching English"}]} with exactly <<N>> lines in the same order.
"""


def polish(cfg, st, aud=""):
    """தமிழை இன்னொரு முறை தனியா திருத்துறது"""
    L = [l for s in st["scenes"] for l in s["lines"]]; src = {"title_ta": st["title_ta"], "title_en": st["title_en"], "about": st.get("logline_en", ""), "lines": [{"i": i, "who": l["who"], "ta": l["ta"], "en": l["en"]} for i, l in enumerate(L)]}

    def ok(r): assert len(r["lines"]) == len(L) and all(x["ta"].strip() and x["en"].strip() for x in r["lines"]) and r["title_ta"], "திருத்தம் முழுசா வரல"
    try: r = llm(cfg, storygen.fill(EDIT, N=len(L), AUD=aud) + json.dumps(src, ensure_ascii=False), 0.4, 4, ok)
    except Exception as e: print("  திருத்த முடியல:", e); return st  # noqa
    for l, x in zip(L, r["lines"]): l["ta"], l["en"] = x["ta"], x["en"]
    st["title_ta"], st["title_en"] = r["title_ta"], r["title_en"]; return storygen._norm_lines(st)


def make(cfg, chkey, ch, kind, hist, length=60, avoid=()):
    st = facts_video(cfg, kind, ch["audience"], hist, avoid) if kind in FACT else fiction(cfg, chkey, ch, kind, hist, length)
    st = polish(cfg, st, "children" if ch["audience"] == "kids" else "teenagers and adults"); st["format"] = kind; return st
