---
name: kadhai-cut
description: Edit a talking-head take (Tamil, Tanglish or any language) into a Kadhai Cut reel - full-frame speaker, real photo stickers with price tags, big words behind the head, cut-out scenes on beige paper, one signal red, captions under the chin. Uses free local tools (ContentSkills, Whisper, ffmpeg). Triggers on "kadhai cut this", "edit this reel", "make a reel from this take".
---

# Kadhai Cut

Work from the repository root. ContentSkills must be running (`npm start` in its folder) and the theme installed (`node scripts/install-theme.mjs`).

## Rules that do not bend
1. **Never cut the face.** Hair, jaw and chin stay fully visible in every shot. No boxes around the head, no opaque panel over the chest. Remove the background if a scene needs space.
2. **Zoom 1.05 at most.** More pushes the chin into the captions.
3. **Show the real thing.** A named object, animal or number appears as a photo cut-out or clip on the word that names it. Plain type alone is not enough.
4. **Captions under the chin**, one line, one or two words highlighted. If the take has burned-in captions, erase them first; never hide them behind a panel.
5. **A visual change every 2 to 4 seconds**, one signal red, at most one effect every 4 seconds.
6. **No paid service without the user's yes.** Keys come from the environment and are never written into the project.

## Steps
1. **Look.** `ffprobe` the take and make a contact sheet. Note the chin and hair positions and any burned-in captions. Work at 1080x1920, 30 fps.
   **Then fix the colour, before anything else:** `scripts/fix_colour.sh take.mp4 take-sdr.mp4`. Many phones film in HDR, and an unconverted take gives grey-green skin. Use `take-sdr.mp4` from here on.
2. **Clean.** Burned-in white captions: `CAPTION_ROWS=1378-1498 scripts/erase_captions.py take-sdr.mp4 clean.mp4`. Check the first second and the frames where captions change.
3. **Cut-out scenes** (2 to 4 of them, for comparisons and lists): `scripts/cutout_scenes.py clean.mp4 footage-clean.mp4 4.0-10.0,27.7-32.9`.
4. **Words.** Transcribe with a multilingual Whisper model, rewrite in the spelling people use online (Tanglish for Tamil), one token per spoken word, and save with `contentskills_save_words`. Do not run a `cut` job on non-English speech.
5. **Pictures.** Find or make one per named object. `scripts/cutout photo.jpg cut.png`, then `scripts/bake_stickers.py cut.png hero.png 560`. Clips: `scripts/clip_sheet.sh`. Keep a credits list.
6. **Storyboard.** Copy `template/build_storyboard.py`; shape it hook, setup, question, story, reveal, ask. Labels start on the exact word time. `scripts/save.sh <project> <file>`.
7. **Look at frames.** `scripts/frames.sh <project> 1,3,6 sheet.jpg` (12 moments at most). Check every face, caption and label by eye.
8. **Pre-draw.** `scripts/prerender.sh <project> template/storyboard.json`.
9. **Make.** The user approves the storyboard in ContentSkills. Never approve it for them. Then run `make`, label the result with `scripts/fix_colour.sh --tag cut.mp4 final.mp4`, and watch it with sound.

## Placement (1080x1920)
| Thing | Where |
|---|---|
| Headline | y 222, size 82 or less |
| Keyword slam | y 250, `maxSize` 140 |
| Stickers with price tags | centre y 390 to 430, label y 300 |
| Big word behind the head | y 560, size 300, `behind: "person"` |
| Full-screen photo or clip | `cutaway: true` with the full-frame `region` |
| Captions | style `column`, `captionPlacement: "fixed"`, about y 1520 to 1620 |

## Known traps
- Check skin against the converted take at three moments before the final render. If it looks grey or green, the colour step was missed.
- The `captions-heard` check uses an English model, so it fails on Tamil speech. Check captions by eye.
- Live SVG filters make every frame slow. Bake stickers and black-and-white clips first.
- Full-screen pieces without a `region` come out tiny.
