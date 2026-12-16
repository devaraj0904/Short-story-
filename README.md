# Story Shorts Auto – 2 சேனல் (Kutty Kathai + Black Story)

கதை (தமிழ்+English) → குரல் → படம் → வீடியோ → YouTube திட்டமிட்ட அப்லோட். தினமும் தானா ஓடும்.

## 1. உடனே டெஸ்ட் (கீ தேவையில்ல)
    pip install -r requirements.txt
    python run.py demo            # outputs/demo/ல 2 வீடியோ
(ffmpeg நிறுவி இருக்கணும். குரலுக்கு edge-tts இணையம் வேணும்.)

## 2. AI கதைக்கு இலவச கீ (config.yaml -> llm.chain வரிசைப்படி; ஒண்ணு தோற்றா அடுத்தது)
    export GEMINI_API_KEY=...        # aistudio.google.com (இலவசம்)
    export GROQ_API_KEY=...          # console.groq.com (இலவசம்)
    export OPENROUTER_API_KEY=...    # openrouter.ai (:free மாடல்கள்)
    python run.py llmtest --channel blackstory   # ஒவ்வொரு LLM-ம் எழுதிய கதையை ஒப்பிட்டு பாரு
    # (கட்டண மேம்பாடு: ANTHROPIC_API_KEY + chain-ல anthropic சேர்)
repeat ஆகாமல் இருக்க: ஒவ்வொரு கதைக்கும் random "DNA" (பாத்திரம், இடம், twist, tone) கொடுக்குது + முந்தைய கதைகளோட ஒப்பீடு.
இலவச படங்கள்: Pollinations (key இல்லாம மெதுவு; POLLINATIONS_KEY இருந்தா வேகம்).
    python run.py make --channel kids        # 1 கதை -> வீடியோ (அப்லோட் இல்லை)
    python run.py make --channel blackstory

## 3. YouTube இணைப்பு (ஒவ்வொரு சேனலுக்கும் ஒருமுறை)
1. Google Cloud-ல ஒவ்வொரு சேனலுக்கும் தனி project -> YouTube Data API v3 ON -> OAuth client (Desktop).
   (quota project-க்கு 10,000/நாள்; ஒரு அப்லோட் = 1,600 => ஒரு project-க்கு ~6 அப்லோட்.)
2. OAuth consent screen-ஐ "In production" ஆக்கு (Testing-ல இருந்தா token 7 நாளில் காலாவதி).
3. `python auth_setup.py KIDS` / `python auth_setup.py BLACK` -> refresh token.
4. API project-க்கு YouTube "API compliance audit" சமர்ப்பி; அதுவரை அப்லோடான வீடியோ private-ஆவே இருக்கும்.

## 4. தினசரி தானியங்கி
GitHub repo-வில் இந்த folder-ஐ போட்டு, Settings > Secrets-ல கீகளை சேர் (daily.yml பாரு).
தினமும் 02:00 IST-க்கு 5+5 வீடியோ உருவாகி, config.yaml-ல உள்ள நேரங்களில் பப்ளிஷ் ஆகும்.

## முக்கியம்
- கதைகள் அனைத்தும் கற்பனை; உண்மை நபர்/சம்பவத்தை உரிமை கோராது. AI லேபிள் (containsSyntheticMedia) தானா போடப்படும்.
- Kids சேனல்: made-for-kids = true. Black Story: false (13+ கதைகள்).
- படம்/குரல் தரத்தை கண்காணிச்சு, வாரம் ஒருமுறை மாத்தங்கள் செய்யவும் (YouTube-ல "மொத்த தயாரிப்பு" வீடியோவுக்கு வருமானம் நிற்கும்).
- seeds/blackstory_seeds.txt-ல உங்க சொந்த விதைகளை சேர்க்கலாம்.


## 3D எஞ்சின் (புதிது)
- `video.engine: 3d` — உண்மையான 3D (C-ல் எழுதிய CPU ray-tracer: நிழல், பிரதிபலிப்பு, headlight ஒளி, தெரு விளக்கு அணைதல்). GPU/இணையம் தேவையில்லை.
- gcc வேணும் (GitHub Actions ubuntu-ல இருக்கு). ஒரு வீடியோ ≈ 8-10 நிமிடம் (2 core). தெளிவு: `render_width` 360/432/540.
- LLM இப்போ `scene3d` (env, actors, lamps, camera) தரும்; `engine: 2d` வச்சா பழைய முறை.


## கதை நீளம் (புதிது)
- `config.yaml` → `story.length_seconds: 60` (30 / 60 / 180 / 300...). சேனல்ல `length_seconds:` போட்டா அது முன்னுரிமை.
- கட்டளை: `python run.py make --channel kids --length 300` (5 நிமிஷக் கதை).
- காட்சி எண்ணிக்கை = நீளம் ÷ 8 வினாடி. 10 காட்சிக்கு மேல இருந்தா LLM முதல்ல கதைச் சட்டம் (beats), பிறகு 7 காட்சி துண்டுகளா எழுதும் -> நீண்ட கதையும் ஒழுங்கா இருக்கும்.
- 3 நிமிஷத்துக்குள்ள = YouTube Shorts (#Shorts சேரும்); அதுக்கு மேல சாதாரண வீடியோவா அப்லோட் ஆகும்.
- render நேரம் (2 core): ~ 1 நிமிஷ வீடியோவுக்கு 15-20 நிமிஷம்; 5 நிமிஷத்துக்கு ~ 1.5-2 மணி (GitHub Actions job limit 6 மணி). தினமும் 5+5 நீண்ட கதைன்னா matrix/பல job-ஆ பிரிக்கணும்.
- இணையம் இருக்கும்போது குரல் (edge-tts) நீளத்தை தீர்மானிக்கும்; காட்சிகள் குரல் நீளத்துக்கு ஏற்ப தானா நீளும்.
