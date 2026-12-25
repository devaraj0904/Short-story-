"""பரிணாமம் (எப்படி மாறி வந்தது -> அடுத்து என்ன) + இயற்கை. ஒவ்வொரு படிக்கும் சரிபார்த்த உண்மை; வசனம் இதை வச்சு மட்டும் எழுதப்படும்."""
S = lambda m, bg, f, **k: ("stage", dict(model=m, bg=bg, **k), f)
EVOLVE = {
 "car": ("காருக்கு அப்புறம் என்ன?", "What comes after the car", [
  S("modern", "#1c5fae", "hook: everyone tells how the car came; almost nobody asks what each vehicle could NOT do, and that is what created the next one"),
  S("cart", "#8a5a2a", "the bullock cart: about as fast as walking; the problem was that the animal needs rest, food and water"),
  S("motorwagen", "#3a6a4a", "1885-86, Karl Benz's three-wheeled Motorwagen; the problem: Bertha Benz's famous long trip in 1888 showed brakes and hill climbing were weak, and she suggested fixes"),
  S("oldcar", "#6a3a2a", "1908, Ford's Model T; from 1913 the moving assembly line cut the time to build one from about twelve hours to about an hour and a half, so ordinary people could buy it"),
  S("sedan", "#2a6a7a", "families everywhere used cars; the new problems were accidents and smoke, so the three-point seat belt came in 1959 from Volvo, which let every company use it"),
  S("modern", "#7a1f3d", "today sensors, airbags and computers help the driver; the problem that remains is fuel and traffic"),
  S("modern", "#13836b", "electric cars: surprisingly not new, electric cars already ran in the 1890s; batteries were too weak then", ev=True),
  S("flying", "#3a4ab8", "the next step, clearly said as a guess: small electric air taxis are being tested; the open problems are noise, safety and price"),
  S("flying", "#1c5fae", "closing: every invention is an answer to a complaint; ask viewers what complaint about today's vehicles they would fix")]),
 "light": ("இருட்டை ஜெயிச்ச கதை", "How we beat the dark", [
  S("bulb", "#3a2a6a", "hook: Edison did not make the first electric light; so what did he really do?"),
  S("torch", "#5a2a1a", "fire was the first light; the problem: smoke, danger and it dies fast"),
  S("oillamp", "#6a3a1a", "oil lamps with a wick gave steady light for thousands of years; the problem: weak light and costly oil"),
  S("bulb", "#2a3a5a", "many inventors made electric lamps before 1879; Edison's team made one that lasted long enough to be useful, with a carbon filament"),
  S("bulb", "#5a1a2a", "the problem: an old bulb wastes about ninety percent of its electricity as heat"),
  S("led", "#1a5a4a", "LED uses far less electricity; the hard part was blue light, solved in the early 1990s; its inventors won the 2014 Nobel Prize in physics"),
  S("solar", "#1a3a6a", "solar street lights store the day's sunlight in a battery and give it back at night"),
  S("solar", "#4a2a6a", "closing: next puzzle is too much light, which hides the stars and confuses birds and insects; ask viewers to switch off one light tonight")]),
 "phone": ("பேச்சு பறந்த கதை", "How our voice learned to travel", [
  S("smart", "#7a1f5d", "hook: the phone in your hand may have no wires, but most of its journey is through cables under the sea"),
  S("drum", "#7a4a1a", "drums sent messages from village to village; the problem: distance and secrecy"),
  S("letter", "#3a6a4a", "letters carried exact words; the problem: days of waiting"),
  S("rotary", "#6a2a2a", "1876, Alexander Graham Bell's telephone patent; now voice itself travelled; the problem: you were tied to a wire"),
  S("brick", "#2a4a7a", "1973, Martin Cooper made the first call from a handheld mobile phone in New York; it weighed over a kilo"),
  S("keypad", "#1a6a6a", "phones became small and cheap; India's first mobile call was in 1995"),
  S("smart", "#3a3a8a", "the smartphone swallowed the camera, torch, map and bank; the new problem: it also swallows our time"),
  S("glasses", "#5a2a7a", "a guess about the future: smart glasses may show information in front of the eye; the open problem is privacy"),
  S("smart", "#c0561b", "closing: the best call is still the one to someone who is waiting for you; ask whom they will call today")]),
 "time": ("நேரத்தைப் பிடிச்ச மனிதன்", "Catching time", [
  S("smartwatch", "#23365f", "hook: nobody can see time, so how did we learn to measure it?"),
  S("sundial", "#8a6a2a", "sundials read the moving shadow; the problem: no use at night or on cloudy days"),
  S("sandclock", "#6a3a2a", "sand clocks measured short periods anywhere, even on ships; the problem: someone must turn it"),
  S("pendulum", "#4a2a1a", "1656, Christiaan Huygens built the pendulum clock; the error fell from many minutes a day to well under a minute"),
  S("watch", "#1a4a5a", "watches moved to the wrist and became common for men during the First World War, because soldiers needed free hands"),
  S("smartwatch", "#5a1f3d", "quartz crystals vibrate 32768 times a second, that is how most watches keep time"),
  S("smartwatch", "#13635b", "the phone gets time from atomic clocks; GPS would go wrong by kilometres without them"),
  S("sandclock", "#3a2a6a", "closing: we can now measure time perfectly, but still cannot buy one extra minute; ask what they will do with the next ten minutes")]),
 "writing": ("எழுத்து நடந்த பாதை", "The journey of writing", [
  S("laptop", "#1c5fae", "hook: a mistake on your phone needs one tap to erase; once, a mistake meant a new stone"),
  S("stonetablet", "#6a5a4a", "words were carved on stone; very lasting, but heavy, and could not travel"),
  S("palmleaf", "#7a5a1a", "Tamil literature lived on palm leaves; leaves decay, so people copied them again and again; that is how old poems survived"),
  S("letter", "#3a6a4a", "paper from China made writing light and cheap"),
  S("typewriter", "#5a2a2a", "typewriters made neat fast letters in the late 1800s; the QWERTY key order comes from them"),
  S("laptop", "#2a3a7a", "computers made copying free; the new problem: old file types cannot be opened, so digital writing can also be lost"),
  S("voiceorb", "#5a1f6d", "now people speak and the machine writes"),
  S("palmleaf", "#8a3a1a", "closing: some palm leaves still speak after centuries; ask viewers what one sentence they would leave for people five hundred years from now")]),
}
N = lambda s, f, **k: (s, k, f)
NATURE = {
 "seed": ("விதை எப்படி மேல எழும்புது?", "How does a seed know which way is up", [
  N("seed", "hook: bury a seed upside down in the dark, it still finds the sky; how", g0=0.0, g1=0.35), N("seed", "the seed first drinks water and swells", g0=0.05, g1=0.4, rain=1), N("seed", "the root comes first and goes down; tiny starch grains in root cells sink like stones and tell it which way is down", g0=0.2, g1=0.7),
  N("seed", "the stem goes up to find light, living on food stored in the seed", g0=0.45, g1=1.0), N("plant", "after leaves open, the plant makes its own food from sunlight, water and air", g0=0.05, g1=0.5), N("treegrow", "one small seed can become a home for hundreds of birds and insects"), N("plant", "closing: activity for viewers: put a bean seed in wet cotton in a glass and watch it for five days", g0=0.3, g1=0.9)]),
 "homegarden": ("மாடியில ஒரு தக்காளித் தோட்டம்", "A tomato garden at home", [
  N("plant", "hook: seeds of one tomato in the kitchen can give a basket of tomatoes", g0=0.85, g1=1.0), N("seed", "sow seeds only about one centimetre deep; too deep and they get tired before reaching light", g0=0.1, g1=0.9), N("plant", "the pot must have a hole at the bottom, because roots need air also; standing water rots them", g0=0.05, g1=0.4),
  N("plant", "water in the morning, near the soil, not on the leaves; test with a finger: water only if the top is dry", g0=0.45, g1=0.5, water=1), N("bee", "gently shaking the flowers helps pollen fall, bees do this by buzzing"), N("plant", "about two to three months after sowing the fruits turn red", g0=0.6, g1=1.0, warm=1), N("plant", "closing question: what will you grow first", g0=0.9, g1=1.0)]),
 "bee": ("தேனீ இல்லன்னா என்ன ஆகும்?", "A world without bees", [
  N("bee", "hook: this small worker has never taken a salary but works in our kitchen"), N("bee", "a bee visits flowers for nectar and carries pollen dust from flower to flower without knowing", color="#ff7ab0"), N("plant", "only after pollen reaches, many flowers become fruits", g0=0.5, g1=1.0), N("plant", "about three quarters of the main food crops depend at least partly on pollinators", g0=0.85, g1=1.0, fruit="lemon"),
  N("bee", "a single bee makes only a small part of a teaspoon of honey in its whole life", color="#ffffff"), N("plant", "what we can do: plant flowers, keep a shallow water dish with stones, avoid spraying poison when flowers are open", g0=0.3, g1=0.8, water=1), N("bee", "closing: do not kill a bee, open the window; question")]),
 "tree": ("ஒரு மரம் என்ன வேலை செய்யுது?", "What a tree does all day", [
  N("treegrow", "hook: if a tree sent you a monthly bill, how much would it be?"), N("seed", "it begins with roots that hold the soil and let rain water go into the ground", g0=0.3, g1=1.0, rain=1), N("treegrow", "a dry land slowly becomes cool when trees come, because leaves release water vapour", dry=1), N("treegrow", "standing under a tree feels cooler than under a sheet roof for the same reason", g0=0.7, g1=1.0),
  N("bee", "birds, bees and squirrels live on it and carry its seeds"), N("treegrow", "native trees such as neem, pungam and banyan suit Tamil Nadu and need less water after the first years", g0=0.5, g1=1.0, warm=1), N("treegrow", "closing: a sapling needs care for its first two summers; ask viewers to name the tree nearest to their house", g0=0.05, g1=0.6)]),
 "earthworm": ("மண்ணுக்குள்ள ஒரு இன்ஜினியர்", "The engineer under the soil", [
  N("seed", "hook: an engineer without hands, legs or eyes works under your feet", g0=0.0, g1=0.1), N("seed", "earthworms eat dead leaves and soil and leave rich castings", g0=0.05, g1=0.3), N("seed", "their tunnels bring air and rain water to the roots", g0=0.3, g1=0.8, rain=1), N("plant", "plants grow better in such living soil", g0=0.1, g1=0.8),
  N("seed", "they breathe through wet skin, so they come out when it rains heavily and die if they dry", g0=0.5, g1=0.7, rain=1), N("plant", "make compost: vegetable peels and dry leaves in a pot with holes, turn it weekly, ready in about two to three months", g0=0.6, g1=1.0), N("treegrow", "closing: healthy soil is the root of the forest; question", g0=0.4, g1=1.0)]),
 "rain": ("மழை நீர் எங்க போகுது?", "Where does the rain go", [
  N("seed", "hook: it rained all night, still there is no water in the well by summer; why", g0=0.5, g1=0.6, rain=1), N("treegrow", "bare hard land lets the rain run away to the drain", dry=1, g0=0.0, g1=0.12), N("seed", "roots and grass slow it so that it sinks into the ground", g0=0.5, g1=1.0, rain=1), N("treegrow", "Tamil Nadu made rain water harvesting compulsory for buildings in the early 2000s", g0=0.4, g1=0.9),
  N("plant", "a simple pit with stones and sand near the roof pipe takes rain to the ground", g0=0.4, g1=0.7, water=1), N("treegrow", "when many houses do it, the water level in nearby wells improves", g0=0.6, g1=1.0), N("seed", "closing: save it when it falls; ask where the rain on their roof goes", g0=0.8, g1=1.0, rain=1)]),
}
