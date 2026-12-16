"""YouTube Data API v3: resumable upload + publishAt (திட்டமிட்ட நேரத்தில் தானா பப்ளிஷ்). requests மட்டும் போதும்."""
import os
import requests


def access_token(prefix):
    r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": os.environ[f"YT_CLIENT_ID_{prefix}"], "client_secret": os.environ[f"YT_CLIENT_SECRET_{prefix}"],
        "refresh_token": os.environ[f"YT_REFRESH_TOKEN_{prefix}"], "grant_type": "refresh_token"})
    r.raise_for_status()
    return r.json()["access_token"]


def upload(prefix, path, title, description, tags, publish_at_iso, made_for_kids, lang="ta"):
    token = access_token(prefix)
    body = {
        "snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:15],
                    "categoryId": "24", "defaultLanguage": lang, "defaultAudioLanguage": lang},
        "status": {"privacyStatus": "private", "publishAt": publish_at_iso,
                   "selfDeclaredMadeForKids": made_for_kids, "containsSyntheticMedia": True,
                   "embeddable": True},
    }
    size = os.path.getsize(path)
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
         "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
                      params={"uploadType": "resumable", "part": "snippet,status"}, headers=h, json=body, timeout=60)
    r.raise_for_status()
    loc = r.headers["Location"]
    with open(path, "rb") as f:
        r2 = requests.put(loc, data=f, headers={"Content-Type": "video/mp4", "Content-Length": str(size)}, timeout=900)
    r2.raise_for_status()
    return r2.json()["id"]
