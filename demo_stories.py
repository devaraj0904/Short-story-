"""60+ வினாடி டெமோ கதைகள் (3D). ta/en + scene3d."""

def act(kind, x, d, x2=None, d2=None, scale=1.0, scale2=None, **kw):
    a = dict(kind=kind, **kw)
    a["from"] = dict(x=x, depth=d, scale=scale)
    if x2 is not None or d2 is not None or scale2 is not None:
        a["to"] = dict(x=x if x2 is None else x2, depth=d if d2 is None else d2, scale=scale if scale2 is None else scale2)
    return a


def sc(ta, en, env, actors, move="push", amount=1.5, height=1.2, focus=None, follow=None, **kw):
    cam = dict(move=move, amount=amount, height=height)
    if focus: cam["focus"] = dict(x=focus[0], depth=focus[1])
    if follow is not None: cam["follow"] = follow
    cam.update(kw.pop("cam", {}))
    return {"ta": ta, "en": en, "scene3d": dict(env=env, camera=cam, actors=actors, **kw)}


BLUE = dict(x=0.55, y=1.9, depth=0.1, color="#7fa8ff", intensity=2.2)
RAVI = "#2f6fd6"

KIDS = {
    "title_ta": "ரவியும் நீல ஒளி பூதமும்", "title_en": "Ravi and the Blue-Light Ghost",
    "logline_en": "A boy who blamed the neighbour's cat for a broken flower pot is visited at midnight by a tiny blue ghost.",
    "moral_or_twist_en": "Telling the truth makes your heart light.",
    "character_sheet": "Ravi, a small boy in a blue t-shirt; Paati, a kind grandmother in a purple saree; Mitti the orange cat; a tiny friendly blue ghost",
    "hashtags": ["#Shorts", "#KidsStories", "#TamilKathai", "#MoralStory"],
    "scenes": [
        sc("நடு ராத்திரி. ரவி வீட்டு ஜன்னல்ல திடீர்னு ஒரு நீல ஒளி எரிஞ்சுது! அது யாரு? ஏன் வந்துச்சு? அதுக்கு முன்னாடி நடந்ததை சொல்றேன் கேளுங்க.",
           "Midnight. A blue light suddenly glowed at Ravi's window! Who was it? Why did it come? Let me tell you what happened before.",
           "bedroom_night", [act("child", -0.35, 0.08, color=RAVI, pose="scared", mood="scared", talk=True), act("teddy", 0.5, 0.11, scale=1.5)],
           move="push", amount=1.0, height=1.1, focus=(0.05, 0.09), lights=[BLUE]),
        sc("முந்தின நாள் காலை. ரவி பந்து விளையாடிட்டு இருந்தான். திடீர்னு 'டமால்!' பாட்டி வீட்டு பூந்தொட்டி உடைஞ்சு சிதறிப் போச்சு!",
           "The morning before. Ravi was playing ball. Suddenly, CRASH! Grandma's flower pot broke into pieces!",
           "village_day", [act("child", -0.75, 0.1, 0.1, 0.17, color=RAVI, motion="run"), act("grandma", 0.65, 0.32, scale=1.0, pose="idle"), act("animal", 0.2, 0.14, species="cat", scale=1.3)],
           move="pan_right", amount=1.0, follow=0),
        sc("பாட்டி வெளிய ஓடி வந்தாங்க. 'யாரு உடைச்சது?'ன்னு கத்தினாங்க. ரவிக்கு பயம் வந்துடுச்சு. அவன் வாய திறக்கவே இல்ல.",
           "Grandma rushed out. 'Who broke it?' she shouted. Ravi got scared. He did not open his mouth.",
           "village_day", [act("grandma", 0.3, 0.14, 0.2, 0.12, pose="point", talk=True, mood="angry"), act("child", -0.55, 0.14, color=RAVI, pose="scared", mood="scared"), act("animal", 0.0, 0.1, species="cat", scale=1.3)],
           move="push", amount=1.5, height=1.2, focus=(0.0, 0.13)),
        sc("பக்கத்துல மிட்டி பூனை உக்காந்திருந்துச்சு. ரவி மெதுவா சொன்னான், 'பாட்டி... மிட்டிதான் உடைச்சுது!' அது பொய்யா இருந்துச்சு.",
           "Mitti the cat was sitting nearby. Ravi said softly, 'Grandma... Mitti broke it!' But that was a lie.",
           "village_day", [act("child", -0.4, 0.1, color=RAVI, pose="point", talk=True, mood="sad"), act("animal", 0.25, 0.09, species="cat", scale=1.6), act("grandma", 0.7, 0.25, pose="idle", mood="angry")],
           move="orbit", amount=0.8, height=1.0, focus=(0.0, 0.1)),
        sc("பாட்டி மிட்டிய திட்டினாங்க. பாவம் மிட்டி கண்ணீரோட தெருவுல ஓடிப் போச்சு. ரவிக்கு மனசு ரொம்ப உறுத்துச்சு.",
           "Grandma scolded Mitti. Poor Mitti ran away down the street in tears. Ravi's heart felt heavy.",
           "village_day", [act("animal", 0.0, 0.1, 0.4, 0.75, species="cat", scale=1.5, motion="hop"), act("child", -0.5, 0.12, color=RAVI, pose="sad", mood="sad"), act("grandma", 0.6, 0.22, pose="idle")],
           move="pull", amount=1.5, height=1.1),
        sc("அன்னிக்கு ராத்திரி ரவிக்கு தூக்கமே வரல. அப்போ அறைக்குள்ள நீல ஒளி நிறைஞ்சுது. ஒரு குட்டிப் பேய் மிதந்து வந்துச்சு!",
           "That night Ravi could not sleep. Then a blue light filled the room. A tiny ghost came floating in!",
           "bedroom_night", [act("child", -0.45, 0.09, color=RAVI, pose="scared", mood="scared"), act("ghost", 0.55, 0.22, 0.15, 0.1, scale=1.0, friendly=True)],
           move="push", amount=1.2, height=1.1, focus=(0.05, 0.1), lights=[BLUE]),
        sc("'பயப்படாத ரவி! நான் உடைஞ்ச பூந்தொட்டியோட ஆவி. மிட்டி மேல தப்பில்ல. அவ பசியோட தெருவுல அழுதுட்டு இருக்கா.'",
           "'Don't be afraid, Ravi! I am the spirit of the broken pot. Mitti did nothing wrong. She is crying hungry on the street.'",
           "bedroom_night", [act("ghost", 0.3, 0.1, scale=1.1, friendly=True, talk=True), act("child", -0.5, 0.1, color=RAVI, pose="think", mood="sad")],
           move="orbit", amount=0.7, height=1.0, focus=(0.0, 0.1), lights=[BLUE]),
        sc("'உண்மைய சொல்லு. அப்போ நான் மறைஞ்சிடுவேன்.' ரவி கண்ணீர தொடைச்சான். 'காலையில சொல்றேன்!'ன்னு வாக்கு கொடுத்தான்.",
           "'Tell the truth. Then I will disappear.' Ravi wiped his tears. 'I will tell her in the morning!' he promised.",
           "bedroom_night", [act("child", -0.3, 0.08, color=RAVI, pose="cheer", mood="happy", talk=True), act("ghost", 0.45, 0.12, scale=1.0, friendly=True), act("teddy", -0.8, 0.1, scale=1.4, pose="wave")],
           move="push", amount=0.8, height=1.1, focus=(0.0, 0.09), lights=[BLUE]),
        sc("காலையில ரவி பாட்டிகிட்ட ஓடினான். 'பாட்டி, பந்து பட்டு உடைஞ்சுது. நான்தான் பொய் சொன்னேன். மன்னிச்சிடுங்க!'",
           "In the morning Ravi ran to Grandma. 'Grandma, my ball broke it. I lied. Please forgive me!'",
           "village_day", [act("child", -0.7, 0.2, 0.0, 0.12, color=RAVI, motion="run", talk=True), act("grandma", 0.3, 0.14, pose="idle", mood="happy")],
           move="pull", amount=1.2, follow=0),
        sc("பாட்டி சிரிச்சாங்க. மிட்டியும் திரும்பி வந்துச்சு. ஜன்னல்ல அந்த குட்டிப் பேய் கையாட்டுச்சு. உண்மை சொன்னா மனசு லேசாகும்!",
           "Grandma smiled. Mitti came back too. At the window the little ghost waved. Telling the truth makes your heart light!",
           "village_day", [act("child", -0.4, 0.1, color=RAVI, pose="cheer", mood="happy"), act("grandma", 0.15, 0.14, pose="wave", mood="happy"),
                           act("animal", 0.6, 0.08, species="cat", scale=1.5, motion="hop"), act("ghost", -0.85, 0.3, scale=0.9, friendly=True, alpha=0.35)],
           move="pull", amount=2.0, height=1.2),
    ],
}

BLACK = {
    "title_ta": "அணையும் தெரு விளக்கு", "title_en": "The Lamp That Dies at 11:11",
    "logline_en": "A night watchman who laughs at a village superstition about a street lamp meets a ghost girl searching for her lost doll.",
    "moral_or_twist_en": "She only wanted her doll back.",
    "character_sheet": "Murugan, a night watchman in a dark coat; a small ghost girl in white; an old creepy doll in a red dress",
    "hashtags": ["#Shorts", "#BlackStory", "#TamilHorror", "#PeyKathai"],
    "scenes": [
        sc("எங்க ஊர் ரோட்டுல ஒரு தெரு விளக்கு இருக்கு. ராத்திரி சரியா பதினொரு மணி பதினொரு நிமிஷத்துக்கு அது தானா அணைஞ்சிடும். ஏன்னு யாருக்காவது தெரியுமா?",
           "There is a street lamp on our village road. At exactly 11:11 every night, it switches off by itself. Does anyone know why?",
           "road_night", [act("adult", -0.3, 0.32, -0.3, 0.26, pose="walk", facing="away")],
           move="push", amount=2.0, height=1.5, focus=(-0.35, 0.3), lamps=[dict(slot=0, mode="flicker")]),
        sc("ஊர்ல யாரும் அந்த நேரத்துல வெளிய வர மாட்டாங்க. ஆனா இரவுக் காவலாளி முருகன் இதை வெறும் கதைன்னு சிரிச்சான். அன்னிக்கு அவன் சோதிச்சுப் பாக்க முடிவு பண்ணினான்.",
           "No one in the village goes out at that hour. But night watchman Murugan laughed it off as a story. That night he decided to test it.",
           "road_night", [act("adult", 0.2, 0.3, -0.2, 0.1, pose="walk", facing="toward", mood="happy")],
           move="pan_left", amount=1.0, height=1.5, follow=0),
        sc("மணி பதினொண்ணு பத்து. முருகன் அந்த விளக்கு கீழ போய் நின்னான். கடிகாரத்தை பார்த்தான். பதினொரு மணி பதினொரு நிமிஷம்.",
           "11:10. Murugan stood under that lamp and looked at his watch. 11:11.",
           "road_night", [act("adult", -0.42, 0.24, pose="think", facing="toward", talk=True)],
           move="push", amount=1.5, height=1.4, focus=(-0.4, 0.26), lamps=[dict(slot=0, mode="dies", at=0.75)]),
        sc("டக்! விளக்கு அணைஞ்சது. அடுத்த விளக்கும் அணைஞ்சது. ஒவ்வொண்ணா ரோடு முழுக்க இருட்டுல மூழ்குச்சு. காத்து நின்னு போச்சு.",
           "Click! The lamp went out. Then the next one. One by one the whole road sank into darkness. Even the wind stopped.",
           "road_night", [act("adult", -0.25, 0.14, pose="scared", mood="scared", facing="toward")],
           move="pull", amount=1.5, height=1.5, focus=(0.0, 0.4),
           lamps=[dict(slot=0, mode="off"), dict(slot=1, mode="dies", at=0.2), dict(slot=2, mode="dies", at=0.4), dict(slot=3, mode="dies", at=0.6), dict(slot=4, mode="dies", at=0.8), dict(slot=5, mode="off")]),
        sc("இருட்டுல ரோட்டு நடுவுல ஒரு பழைய பொம்மை கிடந்துச்சு. முருகன் குனிஞ்சு அத எடுத்தான். அப்போ அந்த பொம்மையோட தலை மெதுவா திரும்புச்சு!",
           "In the dark, an old doll lay in the middle of the road. Murugan bent down and picked it up. Then its head slowly turned!",
           "road_night", [act("adult", -0.3, 0.12, pose="think", facing="toward"), act("doll", 0.25, 0.09, scale=1.5)],
           move="push", amount=1.2, height=1.1, focus=(0.0, 0.1), lamps=[dict(slot=i, mode="off") for i in range(6)], lights=[dict(x=0.1, y=1.0, depth=0.1, color="#ff4030", intensity=0.8)]),
        sc("பின்னாடி இருந்து ஒரு சின்னப் பொண்ணோட சிரிப்பு கேட்டுச்சு. முருகன் திரும்பிப் பார்த்தான். தூரத்துல ஒரு வெள்ளை உருவம் மிதந்து வந்துச்சு!",
           "From behind came the giggle of a little girl. Murugan turned around. Far away, a white figure came floating towards him!",
           "road_night", [act("adult", -0.4, 0.12, pose="scared", mood="scared", facing="toward"), act("ghost", 0.1, 1.0, 0.1, 0.35, scale=1.0)],
           move="push", amount=1.0, height=1.4, focus=(0.0, 0.5), lightning=[0.6], lamps=[dict(slot=i, mode="off") for i in range(6)]),
        sc("முருகன் தலை தெறிக்க ஓடினான். ஆனா அந்த உருவம் அவன் கூடவே மிதந்து வந்துச்சு. ஒவ்வொரு விளக்கையும் கடந்தப்போ அது மின்னி அணைஞ்சது!",
           "Murugan ran for his life. But the figure floated right behind him. Every lamp they passed flickered and died!",
           "road_night", [act("adult", 0.2, 0.08, 0.0, 0.5, pose="run", facing="away"), act("ghost", 0.15, 0.0, 0.1, 0.35, scale=1.1)],
           move="pan_left", amount=1.0, height=1.4, follow=0, shake=0.4, lamps=[dict(slot=0, mode="flicker"), dict(slot=1, mode="dies", at=0.3), dict(slot=2, mode="dies", at=0.6)]),
        sc("மூச்சு வாங்க அவன் நின்னான். அப்போதான் கவனிச்சான், அந்த பொம்மை இன்னும் அவன் கையிலயே இருக்கு! அவன் அதை எடுத்துட்டு ஓடி வந்துட்டான்!",
           "Gasping, he stopped. That is when he noticed: the doll was still in his hands! He had carried it all the way!",
           "road_night", [act("adult", -0.2, 0.1, pose="scared", mood="scared", facing="toward", talk=True), act("ghost", 0.35, 0.2, 0.3, 0.12, scale=1.2)],
           move="push", amount=1.3, height=1.3, focus=(0.0, 0.12), shake=0.5, lightning=[0.3], lamps=[dict(slot=i, mode="off") for i in range(6)]),
        sc("அந்தப் பொண்ணு தன் பொம்மையத்தான் தேடிட்டு இருந்தா. முருகன் நடுங்கிட்டே அதை விளக்கு கீழ வச்சான். விளக்கு எரிஞ்சுது. அவ சிரிச்சு மறைஞ்சா.",
           "The girl was only searching for her doll. Trembling, Murugan placed it under the lamp. The lamp lit up. She smiled and faded away.",
           "road_night", [act("adult", -0.35, 0.12, pose="sad", mood="neutral", facing="toward"), act("ghost", 0.25, 0.14, 0.25, 0.14, friendly=True, alpha=0.5), act("doll", -0.05, 0.08, scale=1.2)],
           move="orbit", amount=0.6, height=1.2, focus=(0.0, 0.12), lamps=[dict(slot=0, mode="wakes", at=0.4), dict(slot=1, mode="wakes", at=0.5), dict(slot=2, mode="wakes", at=0.6)]),
        sc("அதுக்கப்புறம் அந்த விளக்கு அணையவே இல்ல. ஆனா சில ராத்திரி, அந்த பொம்மை இடம் மாறி இருக்கும். யாரோ விளையாடுறா மாதிரி.",
           "After that, the lamp never went out again. But on some nights, the doll is found in a different place. As if someone is playing with it.",
           "road_night", [act("doll", 0.0, 0.12, scale=1.5), act("ghost", 0.1, 0.9, scale=1.0, alpha=0.4)],
           move="pull", amount=2.0, height=1.1, focus=(0.0, 0.2), lamps=[dict(slot=i, mode="on") for i in range(6)]),
    ],
}

DEMO = {"kids": KIDS, "blackstory": BLACK}
