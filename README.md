# Kadhai Cut

An AI reel editor for people who talk to camera, built on free tools that run on your own Mac. *Kadhai* is Tamil for "story"; *cut* is the edit, and the cut-out.

You give it a raw phone take. It removes the pauses, stammers and repeated words and lets you approve that clean cut. Then it builds the reel in a style you choose. The speaker always stays full frame, and everything they name appears for real: a cut-out photo, a clip, a number, or a giant word standing behind their head.

![Six moments from a Kadhai Cut reel: headline hook, price-tag stickers, WHY? behind the head, an iceberg reveal, a cut-out scene on beige paper, and a spotlight ending](docs/preview.jpg)

---

## Start here

### What you need

- **A Mac** with macOS 13 or newer, Apple silicon or Intel. The cut-out and head-tracking tools use Apple's built-in Vision, so Windows and Linux are not supported.
- **[Homebrew](https://brew.sh)**: setup uses it to install ffmpeg, Node, Python and uv if they are missing.
- **Xcode command line tools**: run `xcode-select --install` once if you have never installed them.
- **[Claude Code](https://claude.com/claude-code)** (recommended), or another AI coding agent that can run commands.
- About 4 GB of free disk space. No paid service is needed.

### Option A: let Claude Code set it up

Open Claude Code in any folder and say:

```text
Set up https://github.com/Vijayanandkrishnan/kadhai-cut
```

It clones the repository, runs the setup, starts ContentSkills (the free video engine underneath), installs the looks and checks everything. It stops to ask you before anything that needs your input. The steps it follows are in [AGENTS.md](AGENTS.md).

### Option B: set it up yourself

**1. Download and set up** (5 to 15 minutes the first time; safe to run again):

```bash
git clone https://github.com/Vijayanandkrishnan/kadhai-cut.git ~/kadhai-cut
cd ~/kadhai-cut && ./setup.sh
```

If it says `~/.local/bin` is not on your PATH, add this line to `~/.zshrc`, then open a new terminal:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

**2. Start the video engine** in its own terminal window, and leave it open while you edit:

```bash
kc start
```

The first start takes a few minutes. It is ready when it prints `ContentSkills is running` and `http://localhost:3000` opens in your browser.

**3. Install the 18 looks**, in a second terminal:

```bash
cd ~/kadhai-cut && ./setup.sh
```

The last line should be `Ready.` Then run `kc doctor` at any time to check the machine.

**4. Add free picture keys** (optional, but stickers need at least one). Open `~/.config/kadhai-cut/keys.env` and paste in the keys:

| Key | Get it free at | Used for |
|---|---|---|
| `PEXELS_KEY` | [pexels.com/api](https://www.pexels.com/api/) | Photos and video clips |
| `UNSPLASH_ACCESS_KEY` | [unsplash.com/developers](https://unsplash.com/developers) (the Access Key) | Photos |
| `PIXABAY_KEY` | [pixabay.com/api/docs](https://pixabay.com/api/docs/) | Photos (off by default, see Troubleshooting) |
| `GROQ_KEY` | [console.groq.com](https://console.groq.com/keys) (free) | Speech-to-text for Tamil and other languages (`kc transcribe`) |

Wikimedia Commons photos and Iconify icons need no key. Keys stay in that file, outside the repository, and are never uploaded.

### Make your first reel

1. Film vertically (9:16), with HDR off if your phone allows it and with no captions burned in.
2. In Claude Code, from any folder: **"kadhai cut this ~/Desktop/take.mp4"**.
3. It fixes the colour, finds the pauses, stammers and repeated words, and opens a **raw-cut review page** in your browser. On that page:
   - Play the video with the cuts.
   - Click any row to hear that cut.
   - Tick or untick cuts.
   - Press **M** twice to mark a cut of your own.
   - Press **Save**.

   Then tell Claude: "raw cut approved".
4. It suggests **three style and look combinations** for your kind of video (finance, real estate, makeup, small business, story, opinion and more) and asks where captions go: bottom, above the head, or mixed. You pick.
5. It finds the pictures, builds the storyboard and checks that no word hides behind your head. It shows you frames to check.
6. You **approve the storyboard in ContentSkills** at `http://localhost:3000`. It never approves for you. The final render takes about a minute.
7. **Changes later?** Say what to change, for example "move the elephant left" or "make WHY? smaller". Only the changed seconds are redrawn; the rest comes from the cache.

---

## The look

- **Full face, always.** No boxes, no cropped chin. Zooms stay under 1.05.
- **Real things, cut out.** Whole subjects only: white die-cut edge, soft shadow, a springy entrance, a price tag.
- **Depth.** Big words and objects sit behind the speaker, checked against the speaker's real head and hair so they stay readable.
- **A fresh look every reel.** Thirteen edit styles × eighteen looks, eight options shown every time,, and the same look is never used twice in a row.
- **Captions** under the chin, above the head, or switching between the two.

### Styles (how the reel is built)

| Style | Best for |
|---|---|
| **Kadhai Cut** | Stories, founder journeys, culture, motivation |
| **Proof Desk** | Finance, tech, news, education: a real bill, chart or screen explained line by line |
| **Walkthrough** | Real estate, interiors, hotels, travel: floor plan to building, map pin, one connected walk |
| **True Reveal** | Makeup, salons, repair, fitness: result first, honest before, same-angle wipe |
| **Hands and Hero** | Shops, food, sarees, jewellery: close-ups with real sound |
| **One Breath** | Opinions, founders, devotional: long holds, almost no graphics |
| **Daily Series** | Day-by-day series: episode counter, one lesson, how to apply it, tomorrow teaser |
| **Myth Buster** | Finance, health, tech: stamp the myth, the truth with one proof |
| **Countdown** | Tips and lists: numbered tiles, best one last |
| **Hot Take** | Opinions: the claim in the first second, agree/disagree poll |
| **Before After** | Results: swipe slider, numbers that count up |
| **Story Time** | Stories, history, true crime: cold open, timeline, one quote |
| **Explainer Board** | Teaching: diagram drawn step by step, rule box at the end |

### Looks (how it is drawn)

Kadhai Cut (paper and signal red), Merlot Editorial, Glow Tech, Night HUD, Paper Collage, Fresh Lifestyle, Clean Glass, Fashion Film, Comic Page, Archive Doc, Street Poster, Lines of Light, Ember Modern, Bone Horror, Cyan Sci-Fi, Quiet Minimal, UV Poster, Chalk Explainer.

Every reel you get **eight options drawn over a frame of your own take**: `kc style sheet <kind> --take take.mp4` (writes `style-options.jpg`). `kc style looks --take take.mp4` draws all 18 looks; `kc style list` names every style and look, and any style can go with any look.

---

## The tools

Every tool runs through one command, `kc`. Run `kc help` for the list. Claude Code calls these for you; you can also run them yourself.

| Command | What it does |
|---|---|
| `kc rawcut analyse / review / render` | Finds pauses, repeated words, stammers and restarts. Opens a review page. Makes a frame-exact cut (lips stay in sync) with a source-to-output time map |
| `kc transcribe take.mp4 work/asr` | Free speech-to-text for Tamil and other languages, a piece-by-piece check and a script table to correct |
| `kc words script.md words.json --project <p>` | Your corrected script turned into timed caption words |
| `kc status <p>` · `kc preview <p> 0-12` · `kc get <p> sections/` · `kc make <p> final.mp4` | Approval check, previews, downloads, and the final make (tagged and ready to post) |
| `kc style sheet <kind> --take take.mp4` | Eight fresh style + look options, drawn over your own frame; `kc style looks` draws all 18 looks; `kc style use` records your choice |
| `kc sticker "word" dir` | Searches Pexels, Unsplash and Wikimedia, cuts out every photo, refuses half subjects and tiny ones, ranks the rest, and keeps credits |
| `kc sticker --icon mdi:clock-outline dir` | A plain icon from Iconify |
| `kc guard storyboard.json --footage f.mp4 --assets dir --fix` | Moves or shrinks any word or sticker that would hide behind the speaker's head |
| `kc captions storyboard.json --footage f.mp4 --words w.json --top / --auto / --at 14-16` | Captions above the head for the whole reel, now and then, or at chosen moments |
| `kc fix <project> storyboard.json` | Saves an edit and redraws only the seconds that changed |
| `kc colour take.mp4 take-sdr.mp4` | Fixes grey-green skin from HDR phone takes |
| `kc erase`, `kc scenes`, `kc bake`, `kc stock`, `kc clips` | Caption eraser, cut-out scenes, sticker baker, stock search, clip sheets |
| `kc start`, `kc look <id>`, `kc looks`, `kc doctor`, `kc home` | Start ContentSkills, install looks, check the machine, print the repository folder |

The full method, with every rule and step, is in [skill/SKILL.md](skill/SKILL.md).

## Where things live

Nothing is installed system-wide and nothing clashes with other projects:

| What | Where |
|---|---|
| This repository and its own Python packages | `~/kadhai-cut` and `~/kadhai-cut/.venv` |
| ContentSkills, with the faster-renders patch | `~/contentskills` (or set `CONTENTSKILLS_HOME` before setup) |
| Your keys and style history | `~/.config/kadhai-cut/` |
| The `kc` command | `~/.local/bin/kc` (a link) |
| The Claude Code skill | `~/.claude/skills/kadhai-cut` (a link to `skill/`, so `git pull` updates it) |

## Update, or remove

To update:

```bash
cd ~/kadhai-cut && git pull && ./setup.sh
```

To remove everything:

```bash
rm -rf ~/kadhai-cut ~/.local/bin/kc ~/.claude/skills/kadhai-cut ~/.config/kadhai-cut
```

Also delete `~/contentskills` if nothing else uses it. That folder holds your ContentSkills projects too.

## Troubleshooting

| You see | Do this |
|---|---|
| `kc: command not found` | Add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc` and open a new terminal |
| `fetch failed`, `ECONNREFUSED ... 4100` | ContentSkills is not running: `kc start` in its own terminal |
| `swiftc` missing | `xcode-select --install`, then `./setup.sh` again |
| `ffmpeg built with zimg` missing | `brew reinstall ffmpeg` |
| Grey or green skin | The take is HDR: run `kc colour` first (Claude does this for you) |
| `captions-heard FAIL` on a Tamil or Tanglish reel | A false alarm: that check uses an English speech model. The video is still made; check the captions by eye |
| Pixabay `HTTP 429` | Pixabay sometimes refuses downloads from scripts; it is off by default. Pexels and Unsplash cover it |
| `0 whole subjects` from `kc sticker` | Try a plainer word ("lipstick" rather than "makeup look"); it already retries with isolated shots |
| A port is in use (3000, 4000, 4100) | Another ContentSkills is running: use that one, or stop it first |
| Renders feel slow | `kc doctor` should say the faster-renders patch is applied. Keep ContentSkills' window open between edits so its cache stays warm |

## What is inside

| Folder | What it holds |
|---|---|
| `setup.sh`, `bin/kc` | One-step setup and the single command for every tool |
| `skill/` | `SKILL.md`: the full method, for Claude Code or another agent |
| `styles/` | Thirteen edit styles, eighteen looks and three caption positions |
| `theme/` | The Kadhai Cut theme and its two pieces, `sticker-pop` and `broll-clip` |
| `scripts/` | Every tool `kc` runs |
| `template/` | A 24-second example storyboard that uses each signature move |
| `patches/` | The ContentSkills faster-renders fix (setup applies it) |

No footage, sticker photos or API keys are included.

### The faster-renders patch

ContentSkills downloaded a project's files again for every job, and its cache compared file dates, so unchanged frames were redrawn. The patch compares contents instead. In our test on one 2.5-second section, an unchanged re-render went from 92 s to 16 s. It was made against ContentSkills commit `36117a0`, and setup applies it (or uses that commit if a newer one does not take the patch).

## Licence

MIT, see [LICENSE](LICENSE). The theme builds on ContentSkills' Newsprint theme, the looks extend other ContentSkills themes, and `patches/` changes ContentSkills code, © 2026 Blotato, also MIT: see [LICENSE-ContentSkills](LICENSE-ContentSkills). Kadhai Cut is not affiliated with Blotato.

Photos found with `kc sticker` keep their own licences (Pexels, Unsplash, Pixabay, or the Creative Commons licence shown on Wikimedia). `candidates.json` records each photo's page, author and licence, so you can credit them.

The preview image is not covered by the MIT licence: please don't reuse the presenter's likeness. Photos in it: elephant by [Mehmet Turgut Kirkgoz](https://www.pexels.com/photo/elephant-in-nature-16063217/), rope by [Engin Akyurt](https://www.pexels.com/photo/brown-rope-on-white-background-4554334/), iceberg by [Chris Spain](https://www.pexels.com/photo/majestic-iceberg-in-greenland-waters-33614460/), all on Pexels.
