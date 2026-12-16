"""ஒருமுறை மட்டும் ஓட்டவும்: ஒரு சேனலுக்கான refresh token எடுக்க.
  export YT_CLIENT_ID_KIDS=... YT_CLIENT_SECRET_KIDS=...
  python auth_setup.py KIDS
உலாவி திறக்கும் -> அந்த சேனலை (brand account) தேர்ந்தெடுத்து Allow -> token திரையில் வரும்."""
import http.server, os, sys, threading, urllib.parse, webbrowser
import requests

prefix = sys.argv[1].upper()
cid, secret = os.environ[f"YT_CLIENT_ID_{prefix}"], os.environ[f"YT_CLIENT_SECRET_{prefix}"]
redirect = "http://localhost:8765/"
code_box = {}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        code_box["code"] = q.get("code", [None])[0]
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
        self.wfile.write("முடிந்தது! இந்த டேப்பை மூடலாம்.".encode())

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("localhost", 8765), H)
url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
    "client_id": cid, "redirect_uri": redirect, "response_type": "code", "access_type": "offline", "prompt": "consent",
    "scope": "https://www.googleapis.com/auth/youtube.upload"})
print("உலாவியில் திறக்கிறது:", url)
webbrowser.open(url)
t = threading.Thread(target=srv.handle_request); t.start(); t.join()
r = requests.post("https://oauth2.googleapis.com/token", data={
    "code": code_box["code"], "client_id": cid, "client_secret": secret,
    "redirect_uri": redirect, "grant_type": "authorization_code"})
print(r.json().get("refresh_token") and f"\nYT_REFRESH_TOKEN_{prefix}=" + r.json()["refresh_token"] or r.text)
