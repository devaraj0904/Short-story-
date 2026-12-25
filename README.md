# தானியங்கி 3D Shorts

தினமும் இரவு 2 மணிக்கு (IST) தானா ஓடும். ஒவ்வொரு சேனலுக்கும் 2 வீடியோ, தினமும் வேற வகை.

| வகை | என்ன |
|---|---|
| making | ஒரு பொருள் எப்படி தயாராகுது |
| evolve | எப்படி மாறி வந்தது, அடுத்து என்ன |
| nature | விதை, செடி, மரம், மழை |
| moral / comedy | கருத்துக் கதை / காமெடி |
| ghost | பேய்க் கதை (Black Story மட்டும்) |

படம் Blender-ல் புதுசா வரையப்படுது, இசை கணக்கு மூலம் உருவாகுது. வேற யாருடைய வீடியோ, படம், பாட்டு எதுவும் இல்ல.
ஒரு தலைப்பு பயன்படுத்தினா `state/history.json`-ல் சேரும்; மறுபடி வராது.

## YouTube இணைப்பு (ஒரு முறை மட்டும், போன்லயே)
1. https://console.cloud.google.com : புது project, "YouTube Data API v3" Enable.
2. Google Auth Platform: app பெயர், உங்க email; Audience **External**, பிறகு **Publish app** (In production). Testing-ல விட்டா 7 நாள்ல இணைப்பு அறுந்துடும்.
3. Clients > Create client > வகை **TVs and Limited Input devices**. Client ID, Client secret இரண்டும் வரும்.
4. இந்த repo > Settings > Secrets and variables > Actions > New repository secret: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`.
5. Actions > **youtube-connect** > Run workflow > `kids`. ஒரு நிமிஷத்துல Issues-ல ஒரு கோடு வரும்; அதுல இருக்கிற link-ஐ திறந்து கோடு போட்டு அனுமதி குடுங்க. பிறகு `blackstory`-க்கும் அதே மாதிரி.

இணைப்பு மறையாக்கம் செஞ்சு `state/yt_*.enc`-ல் சேரும்; `YT_CLIENT_SECRET` இல்லாம திறக்க முடியாது.

## கையால் ஓட்ட
Actions > **daily-shorts** > Run workflow. சேனல், வகை தேர்ந்தெடுக்கலாம். வீடியோக்கள் **Releases** பக்கத்திலும் இருக்கும்.

## பழைய கோப்புகள்
`run.py, render.py, scene3d.py, video3d.py, render3d.c, fx.py, sprites.py, visuals.py` பழைய முறை; இப்போ `pipeline.py` + `bl/`.
