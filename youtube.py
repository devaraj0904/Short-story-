"""YouTube Data API v3: ஒரு முறை இணைப்பு (போன்லயே), அப்லோட் + publishAt, playlist, தலைப்புத் தேடல்."""
import base64, hashlib, json, os, sys, time
import requests

API = "https://www.googleapis.com/youtube/v3"; SCOPE = "https://www.googleapis.com/auth/youtube"
_tok = {}


def _cred(prefix):
    g = lambda k: os.environ.get(f"YT_{k}_{prefix}") or os.environ.get(f"YT_{k}") or ""
    return g("CLIENT_ID").strip(), g("CLIENT_SECRET").strip()


def _fernet(prefix):
    from cryptography.fernet import Fernet
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(("shorts:" + prefix + ":" + _cred(prefix)[1]).encode()).digest()))


def _refresh(prefix):
    r = os.environ.get(f"YT_REFRESH_TOKEN_{prefix}", "").strip(); f = f"state/yt_{prefix}.enc"
    if r: return r
    if os.path.exists(f) and _cred(prefix)[1]:
        try: return _fernet(prefix).decrypt(open(f, "rb").read()).decode()
        except Exception: print(f"::warning::{prefix}: சேமிச்ச இணைப்பு பொருந்தல, மறுபடி youtube-connect ஓட்டணும்")
    return ""


def connected(prefix): return bool(all(_cred(prefix)) and _refresh(prefix))


def access_token(prefix):
    t = _tok.get(prefix)
    if t and t[1] > time.time(): return t[0]
    cid, sec = _cred(prefix); r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={"client_id": cid, "client_secret": sec, "refresh_token": _refresh(prefix), "grant_type": "refresh_token"})
    if r.status_code == 400: raise RuntimeError("YouTube அனுமதி காலாவதி: youtube-connect-ஐ மறுபடி ஓட்டணும் (Google-ல app 'In production'-ல இருக்கணும்)")
    r.raise_for_status(); j = r.json(); _tok[prefix] = (j["access_token"], time.time() + j.get("expires_in", 3600) - 300); return j["access_token"]


def _call(prefix, method, path, **k):
    r = requests.request(method, f"{API}/{path}", headers={"Authorization": f"Bearer {access_token(prefix)}"}, timeout=60, **k)
    if r.status_code >= 400: raise RuntimeError(f"YouTube {r.status_code}: {r.json().get('error', {}).get('message', '')[:200]}")
    return r.json()


def search_titles(prefix, q):
    try: return [x["snippet"]["title"] for x in _call(prefix, "GET", "search", params={"part": "snippet", "type": "video", "maxResults": 15, "q": q}).get("items", [])]
    except Exception as e: print(f"  தலைப்புத் தேடல் முடியல: {e}"); return []  # noqa


def upload(prefix, path, title, description, tags, publish_at_iso, made_for_kids, lang="ta", category="24"):
    body = {"snippet": {"title": title[:100].replace("<", "").replace(">", ""), "description": description[:4900].replace("<", "").replace(">", ""), "tags": tags[:15], "categoryId": category, "defaultLanguage": lang, "defaultAudioLanguage": lang},
            "status": {"privacyStatus": "private", "publishAt": publish_at_iso, "selfDeclaredMadeForKids": made_for_kids, "containsSyntheticMedia": True, "embeddable": True}}
    size = os.path.getsize(path); h = {"Authorization": f"Bearer {access_token(prefix)}", "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos", params={"uploadType": "resumable", "part": "snippet,status"}, headers=h, json=body, timeout=60)
    if r.status_code >= 400: raise RuntimeError(f"அப்லோட் {r.status_code}: {r.text[:300]}")
    with open(path, "rb") as f: r2 = requests.put(r.headers["Location"], data=f, headers={"Content-Type": "video/mp4", "Content-Length": str(size)}, timeout=1800)
    r2.raise_for_status(); return r2.json()["id"]


def add_to_playlist(prefix, title, vid):
    pid, tok = None, None
    while pid is None:
        j = _call(prefix, "GET", "playlists", params={"part": "snippet", "mine": "true", "maxResults": 50, **({"pageToken": tok} if tok else {})}); pid = next((x["id"] for x in j.get("items", []) if x["snippet"]["title"] == title), None); tok = j.get("nextPageToken")
        if not tok: break
    if not pid: pid = _call(prefix, "POST", "playlists", params={"part": "snippet,status"}, json={"snippet": {"title": title[:150], "defaultLanguage": "ta"}, "status": {"privacyStatus": "public"}})["id"]
    _call(prefix, "POST", "playlistItems", params={"part": "snippet"}, json={"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}}); print("  playlist ✔", title)


# ------------------------------------------------------------------ இணைப்பு (device flow)
def connect(prefix, name):
    cid, sec = _cred(prefix)
    if not (cid and sec): raise SystemExit("::error::YT_CLIENT_ID, YT_CLIENT_SECRET என்ற இரண்டு secrets-ஐ முதல்ல GitHub-ல போடணும்")
    print(f"::add-mask::{sec}"); r = requests.post("https://oauth2.googleapis.com/device/code", data={"client_id": cid, "scope": SCOPE}, timeout=60)
    if r.status_code >= 400: raise SystemExit(f"::error::Google: {r.text[:300]} (client வகை 'TVs and Limited Input devices'-ஆ இருக்கணும்)")
    j = r.json(); url, code = j.get("verification_url") or j.get("verification_uri"), j["user_code"]; print(f"\n=== {name}: {url} திறந்து இந்தக் கோடு போடுங்க: {code} ===\n", flush=True); issue = _issue(name, url, code); iv = int(j.get("interval", 5)); end = time.time() + int(j.get("expires_in", 1800))
    while time.time() < end:
        time.sleep(iv); t = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={"client_id": cid, "client_secret": sec, "device_code": j["device_code"], "grant_type": "urn:ietf:params:oauth:grant-type:device_code"}); k = t.json(); e = k.get("error")
        if e == "authorization_pending": continue
        if e == "slow_down": iv += 5; continue
        if e: _close(issue, f"இணைப்பு நடக்கல: {e}"); raise SystemExit(f"::error::{e}")
        for s in ("refresh_token", "access_token"): print(f"::add-mask::{k.get(s, '')}")
        _tok[prefix] = (k["access_token"], time.time() + 3000); c = _call(prefix, "GET", "channels", params={"part": "snippet", "mine": "true"}).get("items", [])
        if not c: _close(issue, "இந்த Google கணக்குல YouTube சேனல் இல்ல"); raise SystemExit("::error::சேனல் இல்ல")
        os.makedirs("state", exist_ok=True); open(f"state/yt_{prefix}.enc", "wb").write(_fernet(prefix).encrypt(k["refresh_token"].encode())); m = f"இணைந்த சேனல்: {c[0]['snippet']['title']} ({name} வீடியோக்களுக்கு)"; print("::notice::" + m); _close(issue, "✔ " + m); return
    _close(issue, "நேரம் முடிஞ்சது, மறுபடி ஓட்டுங்க"); raise SystemExit("::error::நேரம் முடிஞ்சது")


def _gh(m, p, **k): return requests.request(m, f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{p}", headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"}, timeout=30, **k)


def _issue(name, url, code):
    if not os.environ.get("GITHUB_TOKEN"): return None
    r = _gh("POST", "issues", json={"title": f"YouTube இணைப்பு ({name}): {code}", "body": f"1. {url} திறங்க\n2. இந்தக் கோடு போடுங்க: **{code}**\n3. **{name}** சேனல் இருக்கிற Google கணக்கைத் தேர்ந்தெடுத்து அனுமதி குடுங்க\n\nஇது உங்களுக்கு மட்டும். 30 நிமிஷத்துல காலாவதி ஆகும்."}); return r.json().get("number")


def _close(n, msg):
    if n: _gh("POST", f"issues/{n}/comments", json={"body": msg}); _gh("PATCH", f"issues/{n}", json={"state": "closed"})


if __name__ == "__main__" and sys.argv[1:2] == ["connect"]: connect(sys.argv[2], sys.argv[3])
