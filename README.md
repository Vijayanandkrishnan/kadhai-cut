# Kadhai Cut

A reel editing style for people who talk to camera. *Kadhai* is Tamil for "story"; *cut* is the edit, and the cut-out.

The speaker stays full frame. Everything they name shows up for real: a photo sticker with a price tag, a clip, or a giant word standing behind their head.

![Six moments from a Kadhai Cut reel: headline hook, price-tag stickers, WHY? behind the head, an iceberg reveal, a cut-out scene on beige paper, and a spotlight ending](docs/preview.jpg)

## The look

- **Full face, always.** No boxes, no cropped chin. Zooms stay under 1.05.
- **Real things, cut out.** White die-cut edge, soft shadow, a springy entrance, a black and red price tag.
- **Depth.** Big words and objects sit behind the speaker.
- **Paper scenes.** For comparisons and lists, the background becomes warm beige paper.
- **One red.** Beige, ink and a single signal red.
- **Captions under the chin.** One line, with the spoken word in red.
- **Story shape.** Hook, setup, question, flashback, reveal, ask.

| Paper | Sticker beige | Ink | Signal red |
|---|---|---|---|
| `#EFEDE8` | `#E8DED0` | `#16110F` | `#E3262E` |

## What is inside

| Folder | What it holds |
|---|---|
| `theme/` | The theme and its two pieces, `sticker-pop` and `broll-clip` |
| `template/` | A 24-second example storyboard that uses each signature move |
| `scripts/` | Colour fix for HDR phone takes, caption eraser, cut-out scenes, sticker baker, stock search, and save, frames and pre-render helpers |
| `skill/` | `SKILL.md`: the full method, for Claude Code or another agent |
| `patches/` | An optional ContentSkills fix that makes repeat renders faster |

No footage, sticker photos or API keys are included. Bring your own.

## Set up

You need [ContentSkills](https://github.com/blotato/contentskills) running on your computer, plus ffmpeg, Node and Python 3 with `opencv-python`, `numpy` and `pillow`. The cut-out tools use Apple Vision, so they need a Mac. The shell scripts use zsh.

```bash
node scripts/install-theme.mjs
swiftc -O scripts/cutout.swift -o scripts/cutout
swiftc -O scripts/person_matte.swift -o scripts/person_matte
```

To use it with Claude Code, copy `skill/` to `.claude/skills/kadhai-cut/` and ask it to "kadhai cut this take".

## Before you edit: fix the colour

Many phones film in HDR. Edited as normal video, skin turns grey and slightly green. Run this on every new take first:

```bash
scripts/fix_colour.sh take.mp4 take-sdr.mp4
```

It converts HLG takes and copies normal ones unchanged. It stops on PQ takes, which need an SDR export. Better still, film with HDR off and without burned-in captions.

## Try the example

Create a project called `my-reel` in ContentSkills with a vertical take at least 24 seconds long. Put your own `footage-clean.mp4`, `hero.png`, `small.png` and `scene.jpg` in one folder, then:

```bash
scripts/upload.sh my-reel footage-clean.mp4 hero.png small.png scene.jpg
scripts/save.sh my-reel template/build_storyboard.py
scripts/frames.sh my-reel 1.5,6,9,14,18.5,22 sheet.jpg
```

Captions need word timings: see step 4 in [`skill/SKILL.md`](skill/SKILL.md).

## Faster repeat renders (optional)

ContentSkills downloads a project's files again for each job, and its cache compared file dates, so unchanged frames were redrawn. The patch compares contents instead. In our test on one 2.5-second section, an unchanged re-render went from 92 s to 16 s. It was made against commit `36117a0`:

```bash
git -C /path/to/contentskills apply "$PWD/patches/contentskills-faster-renders.patch"
```

## Keys

`stock_search.py` is the only script that uses an API key. It reads `PEXELS_KEY` from your environment. Never save keys in this folder.

## Licence

MIT, see [LICENSE](LICENSE). The theme builds on ContentSkills' Newsprint theme, and `patches/` changes ContentSkills code, © 2026 Blotato, also MIT: see [LICENSE-ContentSkills](LICENSE-ContentSkills). Kadhai Cut is not affiliated with Blotato.

The preview image is not covered by the MIT licence: please don't reuse the presenter's likeness. Photos in it: elephant by [Mehmet Turgut Kirkgoz](https://www.pexels.com/photo/elephant-in-nature-16063217/), rope by [Engin Akyurt](https://www.pexels.com/photo/brown-rope-on-white-background-4554334/), iceberg by [Chris Spain](https://www.pexels.com/photo/majestic-iceberg-in-greenland-waters-33614460/), all on Pexels.
