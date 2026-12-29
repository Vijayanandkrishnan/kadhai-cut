#!/usr/bin/env python3
"""Search free stock photos/clips. Your own key comes from the environment, never from a file in this repository.
  PEXELS_KEY=... scripts/stock_search.py photo|video "elephant side view" [out.json]
Prints size, author and page (keep them for credits) and a download link. Check the source's licence before you publish."""
import json, os, ssl, sys, urllib.parse, urllib.request
try:  # python.org Python has no certificates of its own
    import certifi; urllib.request.install_opener(urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where()))))
except ImportError: pass
kind, q = sys.argv[1:3]; key = os.environ.get("PEXELS_KEY") or sys.exit("Set PEXELS_KEY (free at pexels.com/api)")
base = "https://api.pexels.com/videos/search?" if kind == "video" else "https://api.pexels.com/v1/search?"
req = urllib.request.Request(base + urllib.parse.urlencode({"query": q, "per_page": 15}), headers={"Authorization": key, "User-Agent": "kadhai-cut/1.0"})
d, out = json.load(urllib.request.urlopen(req, timeout=30)), []
for x in d.get("videos") or d.get("photos") or []:
    link = x["src"]["large2x"] if "src" in x else max((f for f in x["video_files"] if f.get("width")), key=lambda f: f["width"])["link"]
    out.append({"w": x["width"], "h": x["height"], "by": x.get("photographer") or x["user"]["name"], "page": x["url"], "download": link})
for i, x in enumerate(out): print(i, f'{x["w"]}x{x["h"]}', x["by"], x["page"], x["download"], sep=" | ")
if len(sys.argv) > 3: json.dump(out, open(sys.argv[3], "w"), indent=1)
