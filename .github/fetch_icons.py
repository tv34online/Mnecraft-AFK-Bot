import gzip, io, os, re
import xml.etree.ElementTree as ET
import requests
from PIL import Image

PLAYLIST = "https://tv34online.gitverse.site/playlist.m3u"
EPG = "https://iptvx.one/EPG"
H = {"User-Agent": "Mozilla/5.0"}

def norm(s):
    return re.sub(r"[^\w]", "", s.lower().replace("ё", "е"))

def get(url):
    r = requests.get(url, headers=H, timeout=60)
    r.raise_for_status()
    return r.content

# --- EPG: название -> иконка
raw = get(EPG)
try:
    raw = gzip.decompress(raw)
except OSError:
    pass
icons = {}
for ch in ET.fromstring(raw).iter("channel"):
    ic = ch.find("icon")
    if ic is None or not ic.get("src"):
        continue
    for dn in ch.findall("display-name"):
        if dn.text:
            icons.setdefault(norm(dn.text), ic.get("src"))
    icons.setdefault(norm(ch.get("id", "")), ic.get("src"))

# --- плейлист
text = get(PLAYLIST).decode("utf-8", "ignore")
channels = []
for line in text.splitlines():
    if line.startswith("#EXTINF"):
        name = line.rsplit(",", 1)[-1].strip()
        logo = re.search(r'tvg-logo="([^"]*)"', line)
        tid = re.search(r'tvg-(?:id|name)="([^"]*)"', line)
        channels.append((name, logo.group(1) if logo else "", tid.group(1) if tid else ""))

os.makedirs("icons", exist_ok=True)
missing = []
for i, (name, logo, tid) in enumerate(channels, 1):
    cands = [icons.get(norm(name)), icons.get(norm(tid)), logo]
    ok = False
    for url in filter(None, cands):
        try:
            img = Image.open(io.BytesIO(get(url))).convert("RGBA")
            img.save(f"icons/{i}.png", "PNG")
            ok = True
            break
        except Exception as e:
            print(f"{i} {name}: {url} -> {e}")
    if not ok:
        missing.append(f"{i} {name}")
    print(("OK  " if ok else "MISS"), i, name)

with open("icons/missing.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(missing))