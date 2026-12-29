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
| `styles/` | Six edit styles, twelve looks and three caption positions to choose from |
| `bin/kc`, `setup.sh` | One command for every tool, and one-step setup |
| `template/` | A 24-second example storyboard that uses each signature move |
| `scripts/` | Colour fix for HDR phone takes, caption eraser, cut-out scenes, sticker baker, stock search, and save, frames and pre-render helpers |
| `skill/` | `SKILL.md`: the full method, for Claude Code or another agent |
| `patches/` | An optional ContentSkills fix that makes repeat renders faster |

No footage, sticker photos or API keys are included. Bring your own.

## Set up (any Mac, one command)

```bash
git clone https://github.com/Vijayanandkrishnan/kadhai-cut.git ~/kadhai-cut
cd ~/kadhai-cut && ./setup.sh
```

`setup.sh` installs what is missing with Homebrew (ffmpeg, Node 22+, Python, uv), makes this folder's own `.venv` (nothing installed system-wide), builds the two Apple Vision tools, clones [ContentSkills](https://github.com/blotato/contentskills) to `~/contentskills` with the faster-renders patch, makes `~/.config/kadhai-cut/keys.env` for your free keys, puts the `kc` command in `~/.local/bin`, and links the skill into `~/.claude/skills/kadhai-cut`. Run it again any time; `kc doctor` checks a machine without changing it.

Then start ContentSkills and leave that terminal open, and install the 12 looks:

```bash
kc start
./setup.sh
```

In Claude Code: "kadhai cut this take.mp4". To update later: `git pull` (the skill follows, because it is a link).

## The tools

| Command | What it does |
|---|---|
| `kc rawcut analyse / review / render` | Finds pauses, repeated words, stammers and restarts; a review page to hear and approve each cut; a frame-exact cut with a source-to-output map |
| `kc style suggest <kind>` | Three fresh style + look combinations for finance, real estate, makeup, small business, story, opinion…; never the last reel's look |
| `kc sticker "word" dir` | Searches Pexels, Unsplash and Wikimedia, cuts out every photo, refuses half subjects, ranks the rest and keeps the credits |
| `kc guard storyboard.json --fix` | Measures the speaker's real head and hair; moves or shrinks any word or sticker that would hide behind them |
| `kc captions storyboard.json --top / --auto / --at` | Captions above the head for the whole reel or now and then |
| `kc fix <project> storyboard.json` | Saves an edit and redraws only the seconds that changed |
| `kc colour`, `kc erase`, `kc scenes`, `kc bake` | HDR colour fix, burned-in caption eraser, cut-out scenes, sticker baker |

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
git -C /path/to/contentskills apply "$PWD/patches/contentskills-faster-renders.patch"   # setup.sh does this for you
```

## Keys

Free keys (Pexels, Unsplash, Pixabay, GIPHY, Groq) go in `~/.config/kadhai-cut/keys.env`, which setup creates outside this folder; `kc` reads it for each run. A missing key only skips that library. Never save keys in this folder.

## Licence

MIT, see [LICENSE](LICENSE). The theme builds on ContentSkills' Newsprint theme, and `patches/` changes ContentSkills code, © 2026 Blotato, also MIT: see [LICENSE-ContentSkills](LICENSE-ContentSkills). Kadhai Cut is not affiliated with Blotato.

The preview image is not covered by the MIT licence: please don't reuse the presenter's likeness. Photos in it: elephant by [Mehmet Turgut Kirkgoz](https://www.pexels.com/photo/elephant-in-nature-16063217/), rope by [Engin Akyurt](https://www.pexels.com/photo/brown-rope-on-white-background-4554334/), iceberg by [Chris Spain](https://www.pexels.com/photo/majestic-iceberg-in-greenland-waters-33614460/), all on Pexels.
