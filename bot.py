import json, os, re, urllib.request, urllib.parse
import xml.etree.ElementTree as ET

FEEDS = [
    "https://www.dealabs.com/rss/nouveaux",
    "https://www.dealabs.com/rss/hot",
]
KEYWORDS = ["erreur de prix", "erreur prix", "bug de prix", "bug prix", "price error", "prix erroné", "erreur"]
MIN_DISCOUNT = 70  # alerte si "-70%" ou plus dans le titre
EXCLUDE = ["fidélité", "fidelite", "cagnotte", "carte carrefour", "waaoh", "ticket leclerc"]
SEEN_FILE = "seen.json"
UA = {"User-Agent": "Mozilla/5.0 (compatible; PriceErrorBot/1.0)"}

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()

def is_interesting(text):
    t = text.lower()
    if any(x in t for x in EXCLUDE):
        return False
    if any(k in t for k in KEYWORDS):
        return True
    for m in re.findall(r"-\s?(\d{2,3})\s?%", t):
        if int(m) >= MIN_DISCOUNT:
            return True
    return False

def send(msg):
    token, chat = os.environ["TELEGRAM_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    data = urllib.parse.urlencode({"chat_id": chat, "text": msg}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=20)

def main():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    first_run = not seen
    new_seen = set(seen)
    for feed in FEEDS:
        try:
            root = ET.fromstring(fetch(feed))
        except Exception as e:
            print("Erreur flux", feed, e)
            continue
        for item in root.iter("item"):
            link = (item.findtext("link") or "").strip()
            title = (item.findtext("title") or "").strip()
            desc = item.findtext("description") or ""
            if not link or link in new_seen:
                continue
            new_seen.add(link)
            if first_run:
                continue  # évite le spam au premier lancement
            if is_interesting(title + " " + desc):
                send(f"🚨 Bon plan / erreur de prix\n{title}\n{link}")
    json.dump(sorted(new_seen)[-2000:], open(SEEN_FILE, "w"))

if __name__ == "__main__":
    main()
