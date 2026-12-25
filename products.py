"""'எப்படி தயாராகுது?' - பொருள் பட்டியல். ஒவ்வொரு படியும்: (காட்சி, அமைப்பு, உண்மைத் தகவல் - இதை வச்சுதான் வசனம் எழுதப்படும்)"""
CH = dict(shape="bar", color="brown", finish="chocolate"); CHW = dict(shape="bar_wrapped", color="silver", finish="metal", color2="red", finish2="plastic")
PN = dict(shape="pencil", color="yellow", finish="plastic", count=5); SL = dict(shape="slat", color="tan", finish="wood"); SLF = dict(SL, filled=True)
GB = dict(shape="bottle", color="clear", finish="glass"); GBF = dict(GB, liquid="orange", cap="red", label="white")
BR0 = dict(shape="brick", color="#7a5a40", finish="clay"); BR1 = dict(shape="brick", color="clay", finish="clay")
C0 = dict(shape="disc", color="silver", finish="metal", r=0.15, h=0.022); C1 = dict(shape="coin", color="silver", finish="metal"); CG = dict(shape="coin", color="gold", finish="gold")
BI0 = dict(shape="biscuit", color="cream", finish="dough"); BI1 = dict(shape="biscuit", color="#c98a3e", finish="baked"); BIS = dict(shape="sandwich_biscuit", color="#b9772f", finish="baked", color2="cream", finish2="dough")
CR = dict(shape="crayon", color="red", finish="wax", count=1, label=False); CR6 = dict(shape="crayon", count=5, finish="wax")
SO0 = dict(shape="box", size=(0.3, 0.46, 0.12), color="green", finish="soap"); SO = dict(shape="soapbar", color="green", finish="soap")
CA0 = dict(shape="candle", color="cream", finish="wax"); CA = dict(CA0, lit=True); CAR = dict(shape="candle", color="red", finish="wax", lit=True)
TY0 = dict(shape="cylinder", r=0.24, h=0.14, color="black", finish="rubber"); TY = dict(shape="tyre", color="black", finish="rubber")
NA = dict(shape="nail", color="silver", finish="metal"); PB = dict(shape="bottle", color="#bfe6ff", finish="glass"); PBF = dict(PB, liquid="#dff4ff", cap="blue", label="blue")
MA = dict(shape="marble", color="clear", color2="blue"); PA = dict(shape="stack", color="white", finish="paper"); PS = dict(shape="sheet", color="white", finish="paper")

PRODUCTS = {
    "chocolate": ("சாக்லேட்", "Chocolate bar", [
        ("hero", dict(items=[CH, CH], bg="#8a3b1c"), "hook: this chocolate bar began as bitter beans inside a fruit"),
        ("raw", dict(grain="beans", color="#5a3018", finish="wood"), "cocoa beans come from cacao pods, are fermented for about a week and sun-dried"),
        ("tunnel", dict(mode="heat", item_in=dict(shape="ball", r=0.12, color="#9a6b45", finish="wood"), item_out=dict(shape="ball", r=0.12, color="#3f2010", finish="wood")), "the beans are roasted; roasting creates the chocolate smell"),
        ("roll", dict(color="#3a1c0c", finish="chocolate"), "shells are removed, the nibs are ground between rollers into a smooth cocoa paste"),
        ("melt", dict(color="#4a2411"), "sugar and milk powder are added and the paste is stirred for hours (conching) until silky"),
        ("pour", dict(color="#4a2411", item=CH), "the tempered liquid chocolate is poured into moulds, which are shaken to remove air bubbles"),
        ("tunnel", dict(mode="cool", item_in=CH, item_out=CH), "a cooling tunnel sets it so that it snaps when broken"),
        ("press", dict(item_in=CH, item_out=CHW, steam=False), "a machine wraps each bar in foil in a fraction of a second"),
        ("pack", dict(item=CHW, brand="brown"), "the bars are packed in boxes and go to shops"),
        ("hero", dict(items=[CH, CHW], bg="#b3262a"), "closing line with a question to viewers")]),
    "pencil": ("பென்சில்", "Pencil", [
        ("hero", dict(items=[PN], bg="#1c5fae"), "hook: there is no lead inside a lead pencil"),
        ("raw", dict(grain="granules", color="#2a2b30", finish="graphite"), "the core is graphite, a soft form of carbon, mixed with clay"),
        ("cut", dict(color="tan", finish="wood", width=0.40, height=0.03, piece=0.58, item_out=dict(shape="slat", color="tan", finish="wood")), "soft wood is cut into thin slats and grooves are carved"),
        ("press", dict(item_in=SL, item_out=SLF, steam=False), "graphite rods are laid in the grooves; more clay makes H, more graphite makes B"),
        ("press", dict(item_in=SLF, item_out=dict(shape="box", size=(0.4, 0.56, 0.06), color="tan", finish="wood"), steam=False), "a second slat is glued on top like a sandwich"),
        ("cut", dict(color="tan", finish="wood", width=0.40, height=0.06, piece=0.66, item_out=dict(PN, color="tan", finish="wood")), "the sandwich is cut into separate six-sided pencils"),
        ("tunnel", dict(mode="paint", color="yellow", item_in=dict(PN, color="tan", finish="wood"), item_out=PN), "each pencil gets several thin coats of paint"),
        ("inspect", dict(item=PN), "the metal ring and eraser are fixed and the tip is checked"),
        ("hero", dict(items=[PN], bg="#13836b"), "closing: one pencil can draw a line tens of kilometres long; question to viewers")]),
    "glass_bottle": ("கண்ணாடி பாட்டில்", "Glass bottle", [
        ("hero", dict(items=[GB], bg="#0f6f7c"), "hook: this shiny bottle was once sand"),
        ("raw", dict(grain="granules", color="#e2c58d", finish="stone"), "silica sand, soda ash and limestone are mixed with old broken glass"),
        ("melt", dict(color="#ff8a1e", glow=1), "the furnace melts it at about 1500 degrees Celsius until it flows like honey"),
        ("blow", dict(color="#ff7a1e", glow=1, item_out=GB), "a glowing lump (gob) drops into a mould and air is blown in to make the hollow bottle"),
        ("tunnel", dict(mode="heat", item_in=GB, item_out=GB), "bottles are cooled very slowly in a long oven (annealing), otherwise they would crack"),
        ("inspect", dict(item=GB, zoom=1.7), "cameras check every bottle for tiny cracks and bubbles; rejects are melted again"),
        ("pour", dict(color="orange", item=GB), "clean bottles are filled"),
        ("pack", dict(item=GBF, brand="orange"), "capped, labelled and packed"),
        ("hero", dict(items=[GBF, GB], bg="#d4581a"), "closing: glass can be recycled again and again without losing quality; question")]),
    "brick": ("செங்கல்", "Brick", [
        ("hero", dict(items=[BR1], bg="#7b4a2a"), "hook: your house stands on burnt mud"),
        ("raw", dict(grain="granules", color="#8a5f3e", finish="clay"), "clay soil is dug and stones are removed"),
        ("melt", dict(color="#7a5238"), "water is added and the clay is kneaded into a smooth dough"),
        ("cut", dict(color="#7a5a40", finish="clay", width=0.24, height=0.15, piece=0.48, item_out=BR0), "a machine squeezes out a long clay bar and wires or blades cut it to size"),
        ("press", dict(item_in=BR0, item_out=BR0, steam=False), "the frog (hollow) is pressed on top so that cement grips better"),
        ("tunnel", dict(mode="cool", item_in=BR0, item_out=BR0), "the wet bricks are dried first, otherwise they burst in the fire"),
        ("tunnel", dict(mode="heat", item_in=BR0, item_out=BR1), "the kiln burns them at about 1000 degrees; iron in the clay turns them red"),
        ("pack", dict(item=BR1, brand="orange"), "cooled bricks are stacked and sent to building sites"),
        ("hero", dict(items=[BR1], bg="#1c5fae"), "closing: some bricks thousands of years old, like in Keezhadi, still stand; question")]),
    "coin": ("நாணயம்", "Coin", [
        ("hero", dict(items=[C1, CG], bg="#23365f"), "hook: a coin is hit with tonnes of force in one blink"),
        ("melt", dict(color="#ff7a1e", glow=1), "metals such as steel, nickel, copper or zinc are melted"),
        ("roll", dict(color="#c9ccd2", glow=1), "the hot slab is rolled into a thin sheet of exact thickness"),
        ("press", dict(item_in=dict(shape="sheet", color="silver", finish="metal"), item_out=C0, steam=False), "a punch cuts round blanks from the sheet; the leftover is melted again"),
        ("tunnel", dict(mode="heat", item_in=C0, item_out=C0), "blanks are heated to make the metal soft"),
        ("tunnel", dict(mode="wash", item_in=C0, item_out=C0), "they are washed until they shine"),
        ("press", dict(item_in=C0, item_out=C1, steam=False), "two dies strike both faces at the same time and the design appears"),
        ("inspect", dict(item=C1, zoom=2.6), "every coin's weight, size and design are checked"),
        ("hero", dict(items=[CG, C1], bg="#7a1f3d"), "closing: look at the tiny mark near the year on Indian coins, it tells which mint made it; question")]),
    "biscuit": ("பிஸ்கட்", "Biscuit", [
        ("hero", dict(items=[BI1, BIS], bg="#c0561b"), "hook: why does a biscuit have holes?"),
        ("raw", dict(grain="granules", color="#f1e4c6", finish="dough"), "flour, sugar, oil and milk powder are measured"),
        ("melt", dict(color="#ecd3a0"), "a giant mixer kneads the dough"),
        ("roll", dict(color="#eed7a8", finish="dough"), "rollers press the dough into a thin sheet"),
        ("press", dict(item_in=dict(shape="disc", r=0.17, h=0.04, color="cream", finish="dough"), item_out=BI0, steam=False), "a cutter stamps the shape and pins make holes, so steam escapes and the biscuit stays flat"),
        ("tunnel", dict(mode="heat", item_in=BI0, item_out=BI1), "a long tunnel oven bakes them in a few minutes"),
        ("assemble", dict(item_in=BI1, item_out=BIS, part=dict(shape="biscuit", color="#b9772f", finish="baked")), "cream is added and another biscuit is placed on top"),
        ("pack", dict(item=BIS, brand="yellow"), "counted, sealed air-tight and boxed"),
        ("hero", dict(items=[BIS, BI1], bg="#1f7a55"), "closing question: which biscuit do you like with tea")]),
    "crayon": ("கிரேயான்", "Crayon", [
        ("hero", dict(items=[CR6], bg="#5a35a8"), "hook: crayons are born as hot coloured soup"),
        ("raw", dict(grain="pellets", color="#f6f2e4", finish="wax"), "the base is paraffin wax"),
        ("melt", dict(color="#d0191c"), "wax is melted and colour powder is stirred in"),
        ("pour", dict(color="#d0191c", item=dict(shape="cylinder")), "the liquid is poured into hundreds of crayon-shaped holes"),
        ("tunnel", dict(mode="cool", item_in=dict(CR, count=1), item_out=dict(CR, count=1)), "cold water around the mould hardens them within minutes"),
        ("assemble", dict(item_in=dict(CR, count=1), item_out=dict(CR, label=True), part=dict(shape="disc", r=0.04, h=0.02, color="red")), "a machine rolls a paper label around each crayon so that it does not break or stain the hand"),
        ("inspect", dict(item=CR6, zoom=1.7), "colours are mixed into sets and checked"),
        ("pack", dict(item=CR6, brand="yellow"), "packed in boxes"),
        ("hero", dict(items=[CR6], bg="#1c78c0"), "closing question: what is your favourite colour")]),
    "soap": ("சோப்பு", "Soap", [
        ("hero", dict(items=[SO], bg="#0f7a6a"), "hook: soap is made from oil, the very thing it removes"),
        ("melt", dict(color="#e8d58a"), "vegetable oils are heated with an alkali; the reaction is called saponification"),
        ("raw", dict(grain="pellets", color="#efe9d2", finish="soap"), "the soap is dried into small white noodles"),
        ("roll", dict(color="#63c08a", finish="soap"), "perfume and colour are mixed in and rollers make it smooth"),
        ("cut", dict(color="green", finish="soap", width=0.30, height=0.12, piece=0.48, item_out=SO0), "a long soap bar comes out and is cut into pieces"),
        ("press", dict(item_in=SO0, item_out=SO, steam=False), "a stamping press gives the final shape"),
        ("inspect", dict(item=SO), "shape and weight are checked"),
        ("pack", dict(item=SO, brand="green"), "wrapped and boxed"),
        ("hero", dict(items=[SO], bg="#2a4fa8"), "closing: soap grabs oil on one side and water on the other, that is how dirt leaves; question")]),
    "candle": ("மெழுகுவர்த்தி", "Candle", [
        ("hero", dict(items=[CA, CAR], bg="#5b1f4b"), "hook: when a candle burns, it is not the thread that burns, it is the wax vapour"),
        ("raw", dict(grain="pellets", color="#f4efe0", finish="wax"), "wax pellets arrive at the factory"),
        ("melt", dict(color="#f1dfae"), "they are melted at about 70 degrees and perfume is added"),
        ("pour", dict(color="#f1dfae", item=dict(shape="candle")), "a cotton wick is held in the middle and wax is poured in the mould"),
        ("tunnel", dict(mode="cool", item_in=CA0, item_out=CA0), "slow cooling avoids cracks and bubbles"),
        ("tunnel", dict(mode="paint", color="red", item_in=CA0, item_out=dict(CA0, color="red")), "some are dipped or sprayed with colour"),
        ("inspect", dict(item=CA0), "wick length and shape are checked"),
        ("pack", dict(item=CA0, brand="purple"), "packed carefully"),
        ("hero", dict(items=[CA, CAR], bg="#123a63"), "closing question")]),
    "tyre": ("டயர்", "Tyre", [
        ("hero", dict(items=[TY], bg="#9a2a1d", zoom=1.2), "hook: a tyre is born from the milk of a tree"),
        ("raw", dict(grain="pellets", color="#e9dcc0", finish="rubber"), "natural rubber latex from rubber trees, plus synthetic rubber"),
        ("melt", dict(color="#1c1c20"), "carbon black is mixed in; it makes tyres black and far stronger"),
        ("roll", dict(color="#1c1c20", finish="rubber"), "rollers make long rubber sheets with fabric and steel wires inside"),
        ("assemble", dict(item_in=dict(shape="disc", r=0.24, h=0.05, color="black", finish="rubber"), item_out=TY0, part=dict(shape="disc", r=0.24, h=0.05, color="black", finish="rubber")), "layers are built up on a drum into a smooth green tyre"),
        ("press", dict(item_in=TY0, item_out=TY), "a hot mould presses it at high heat (vulcanising) and the tread pattern appears"),
        ("inspect", dict(item=TY, zoom=1.7), "X-ray and balance checks for safety"),
        ("pack", dict(item=TY, brand="red"), "ready for the road"),
        ("hero", dict(items=[TY], bg="#c98a12", zoom=1.2), "closing: the grooves push out rain water so that the vehicle does not slip; question")]),
    "nail": ("ஆணி", "Nail", [
        ("hero", dict(items=[NA], bg="#34506b"), "hook: one machine can make hundreds of nails a minute"),
        ("melt", dict(color="#ff7a1e", glow=1), "steel is melted in a furnace"),
        ("roll", dict(color="#c9ccd2", glow=1), "hot steel is rolled into long wire rods"),
        ("cut", dict(color="silver", finish="metal", round=1, height=0.05, width=0.05, piece=0.5, item_out=dict(shape="cylinder", r=0.02, h=0.05, color="silver", finish="metal")), "the wire is pulled thinner and cut into pieces"),
        ("press", dict(item_in=dict(shape="box", size=(0.3, 0.42, 0.025), color="silver", finish="metal"), item_out=NA, steam=False), "a hammer flattens one end into the head and the other end is pinched to a point"),
        ("tunnel", dict(mode="wash", item_in=NA, item_out=NA), "they are tumbled and cleaned until they shine; some get a zinc coat against rust"),
        ("inspect", dict(item=NA), "bent nails are removed"),
        ("pack", dict(item=NA, brand="blue"), "weighed and packed"),
        ("hero", dict(items=[NA], bg="#8a3b1c"), "closing question")]),
    "water_bottle": ("பிளாஸ்டிக் பாட்டில்", "Plastic bottle", [
        ("hero", dict(items=[PBF, PB], bg="#1583c4"), "hook: this bottle was the size of a finger a moment ago"),
        ("raw", dict(grain="pellets", color="#d9efff", finish="plastic"), "it begins as PET plastic pellets"),
        ("melt", dict(color="#cfeaff"), "pellets are melted and moulded into small tubes called preforms"),
        ("blow", dict(color="#cfeaff", glow=0, item_out=PB), "the heated preform is stretched and air is blown at high pressure inside a mould"),
        ("tunnel", dict(mode="wash", item_in=PB, item_out=PB), "bottles are rinsed with clean water"),
        ("pour", dict(color="#cfeaff", item=PB), "they are filled in a clean room"),
        ("inspect", dict(item=PBF, zoom=1.7), "cap, level and label are checked"),
        ("pack", dict(item=PBF, brand="blue"), "packed"),
        ("hero", dict(items=[PBF], bg="#1f8a4a"), "closing: a plastic bottle can take hundreds of years to break down, so please recycle; question")]),
}
