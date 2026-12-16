#!/usr/bin/env python3
"""A 24-second Kadhai Cut example: every signature move once. Copy it, change the words, times and pictures.
Run through scripts/save.sh <project> template/build_storyboard.py  (writes storyboard.json and plan.json next to itself).
Assets it expects in the project (your own): footage-clean.mp4, hero.png, small.png (cut-outs from bake_stickers.py), scene.jpg."""
import json, os, pathlib
HERE = pathlib.Path(__file__).parent
ASSET = f"/projects/{os.environ.get('KC_PROJECT', 'my-reel')}/assets/"
DUR = float(os.environ.get("KC_DURATION", 24))
FULL_FRAME = {"x": 0, "y": 0, "width": 1080, "height": 1920}
MAX_ZOOM = 1.05          # more than this pushes the chin into the captions
PAD = 94                 # margin printed by bake_stickers.py
beats, overlays, effects, zooms, sections = [], [], [], [], []

def beat(at, said, kind, idea=None, visual=None, piece=None, **kw):
    beats.append({k: v for k, v in dict(at=at, said=said, kind=kind, idea=idea, visual=visual, piece=piece, **kw).items() if v})
def ov(piece, start, end, props, **kw): overlays.append({"piece": piece, "start": start, "end": end, "props": props, **kw})
def fx(name, at, seconds, where="all", amount=1, **props): effects.append({"name": name, "at": at, "seconds": seconds, "where": where, "amount": amount, **({"props": props} if props else {})})
def zoom(start, end, scale=MAX_ZOOM): zooms.append({"start": start, "end": end, "scale": min(scale, MAX_ZOOM), "rampIn": 0, "rampOut": 0})
def sec(id, title, start, end, job): sections.append({"id": id, "title": title, "start": start, "end": end, "job": job})
def sticker(src, start, end, x, y, w, h, enter="pop", label=None, **kw):
    props = {"src": ASSET + src, "baked": True, "pad": PAD, "x": x, "y": y, "w": w, "h": h, "enter": enter}
    for k in ("at", "rot", "scaleTo", "float", "dur"):
        if k in kw: props[k] = kw.pop(k)
    if label: props["label"] = label
    ov("overlays/sticker-pop", start, end, props, **kw)

# 1 HOOK: headline above the head, the hero object behind the shoulder
beat(0, "The unbelievable thing, said in the first second", "text", "hook", "headline slabs, hero sticker slides in behind the speaker", "overlays/headline")
ov("overlays/headline", 0, 2.5, {"kicker": "true story", "lines": ["The surprising", "*first line*"], "y": 222, "size": 82}, sound="impact")
fx("moody_cover", 0, 2.5, tone="warm", fade=.2, fade_out=.3)
sticker("hero.png", .6, 2.5, 830, 700, 560, 560, "right", behind="person", rot=-4, sound="impact")
sec("hook", "Hook", 0, 2.5, "hook")

# 2 COMPARISON: two real objects with price tags (best on a cut-out scene, see cutout_scenes.py)
beat(2.5, "This huge thing against that tiny thing", "object", "two numbers collide", "two stickers with price tags", "overlays/sticker-pop",
     moments=[{"at": 3.1, "what": "big sticker drops"}, {"at": 4.9, "what": "small sticker slides in"}, {"at": 6.4, "what": "the difference lands"}])
fx("glide_blur", 2.5, .32, "in")
sticker("hero.png", 2.5, 8, 330, 390, 480, 330, "drop", {"word": "Big one", "value": "5 TON", "side": "left", "x": 70, "y": 300, "size": 54, "at": .4}, at=.6, rot=-3, sound="impact")
sticker("small.png", 2.5, 8, 840, 420, 270, 270, "right", {"word": "Small one", "value": "100 g", "side": "right", "x": 1030, "y": 300, "size": 54, "at": .35}, at=2.4, rot=6)
sec("compare", "Big against small", 2.5, 8, "setup")

# 3 QUESTION: one giant word behind the head
beat(8, "So why?", "text", "the question", "giant WHY? behind the speaker", "overlays/big-word")
ov("overlays/big-word", 8, 10.5, {"word": "WHY?", "kicker": "the reason", "y": 560, "size": 300}, behind="person", sound="riser")
zoom(8, 10.5)
sec("why", "Why?", 8, 10.5, "question")

# 4 FLASHBACK: black and white, attempts struck out
beat(10.5, "It tried again and again", "diagram", "repeated failure", "black and white, three attempts struck out", "overlays/strike-list",
     moments=[{"at": 12.5, "what": "try 1 struck"}, {"at": 13.5, "what": "try 2 struck"}, {"at": 14.5, "what": "try 3 struck"}])
fx("color_grade", 10.5, 5, grade="bw", style="fade", dur=.3)
ov("overlays/strike-list", 10.5, 15.5, {"title": "", "x": 150, "y": 236, "w": 780, "size": 40, "items": [{"label": f"Try {n}", "at": .3 * n, "strike": 1 + n, "icon": "clock"} for n in (1, 2, 3)]}, behind="person")
sec("flashback", "Flashback", 10.5, 15.5, "story")

# 5 REVEAL: a full-screen photo metaphor, labels land on the spoken words
beat(15.5, "The real reason is hidden", "object", "the hidden cause", "full-screen photo with labels landing on the words", "overlays/picture",
     moments=[{"at": 15.9, "what": "first label"}, {"at": 17.8, "what": "BELIEF"}])
ov("overlays/picture", 15.5, 19.5, {"src": ASSET + "scene.jpg", "zoom": [1, 1.1], "focus": [.5, .45], "fadeIn": .12}, cutaway=True, region=FULL_FRAME, sound="sub_drop")
ov("overlays/label-tabs", 15.9, 19.5, {"lines": ["What you see"], "y": 285, "size": 56, "weight": 700})
ov("overlays/label-tabs", 17.8, 19.5, {"lines": ["BELIEF"], "y": 960, "size": 130, "weight": 800, "fill": "#E0262F", "color": "#FFFFFF"}, sound="impact")
sec("reveal", "The hidden reason", 15.5, 19.5, "reveal")

# 6 ASK: spotlight, one question to answer in the comments
beat(19.5, "What is yours?", "text", "the ask", "spotlight and a question", "overlays/label-tabs")
fx("light_spotlight", 19.5, round(DUR - 19.5, 3), amount=.75)
ov("overlays/label-tabs", 20, DUR, {"lines": ["What is yours?", "Tell me in the comments"], "y": 300, "size": 66, "weight": 700}, sound="ding")
sec("ask", "The ask", 19.5, DUR, "ask")

storyboard = {"title": "Kadhai Cut example", "theme": "kadhai-cut", "plan": "plan.json",
    "footage": {"file": "assets/footage-clean.mp4", "uncut": True, "duration": DUR, "look": {"name": "editorial_grade", "amount": .55}},
    "captions": "column", "captionPlacement": "fixed", "captionsOnGraphics": True,
    "layouts": [{"at": 0, "to": "full", "ramp": 0}], "zooms": zooms, "effects": effects, "overlays": overlays, "transitions": [], "sections": sections, "autoSounds": True}
for name, data in (("storyboard", storyboard), ("plan", {"beats": beats})): (HERE / f"{name}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
print(len(beats), "beats,", len(overlays), "overlays")
