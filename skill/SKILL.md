---
name: kadhai-cut
description: Edit a talking-head take (Tamil, Tanglish or any language) into a finished reel - free transcription and a by-ear script, clean raw cut approved first, then a style and look chosen from eight options drawn over the take (13 styles such as Kadhai Cut, Proof Desk, Daily Series, Myth Buster, Countdown, Story Time; 18 looks), captions at the bottom or above the head, full-frame speaker, real whole-subject photo stickers and emoji, medium-size words that never hide behind the head, and fixes that redraw only the changed seconds. Uses free local tools (ContentSkills, Apple Vision, ffmpeg, Groq's free speech model, free photo libraries). Triggers on "kadhai cut this", "edit this reel", "edit this video using this skill", "make a reel from this take".
---

# Kadhai Cut

Every tool runs through `kc` (on the PATH after setup; `kc home` prints the repository folder, `kc help` lists commands).
**First time on a machine:** clone the repository and run `./setup.sh` (Homebrew tools, its own `.venv`, the Apple Vision tools, ContentSkills with the faster-renders patch, the keys file, `kc` and this skill). `kc doctor` checks a machine. Then `kc start` in a terminal left open (ContentSkills with the fast settings), and `./setup.sh` once more to install the 18 looks. Free keys go in `~/.config/kadhai-cut/keys.env`: `PEXELS_KEY`, `UNSPLASH_ACCESS_KEY`, `GROQ_KEY` (speech), `PIXABAY_KEY` (optional). Never print, copy or commit them.

## Rules that do not bend
1. **Never cut the face.** Hair, jaw and chin stay fully visible in every frame. No boxes around the head, no opaque panel over the chest. Remove the background if a scene needs space.
2. **The raw cut comes first and the user approves it.** No graphics until the speech cut is approved. Never decorate a cut that is still changing. If the analysis finds nothing to cut, say so and show the user the take as the raw cut anyway.
3. **Nothing important hides behind the head.** A word behind the speaker may lose at most 6% of any letter at any moment; `kc guard` checks this and moves, shrinks or brings it forward.
4. **Whole subjects only.** A sticker shows the complete object: never a half animal, a cut-off product or a head without a chin. `kc sticker` refuses those.
5. **Show the real thing.** A named object, animal, place or number appears as a photo, clip, emoji or proof on the word that names it. Plain type alone is not enough. Meaning first: the picture must match what is said, not just the keyword.
6. **Many options, a fresh look every reel.** Show the user eight style + look options drawn over their own frame (`kc style sheet`), never just two or three. Never reuse the last reels' looks or signature moves.
7. **Medium text.** On-screen words are medium, not huge: keyword pills and stacked words about 66 to 105 px, a big word behind the head about 140 px (width 760 or less), lists about 54 px. Small labels (tags, sub-lines) at least 24 px tall. Go bigger only if the user asks.
8. **Captions where the user chose:** bottom (under the chin), top (above the head) or mixed. One line, one or two words at a time, a key word highlighted (`#FFD600` or the look's accent; red only for a negative beat). Erase burned-in captions first; never hide them behind a panel.
9. **Zoom 1.05 at most** on the speaker, one accent colour, at most one effect every 4 seconds, a visual change every 2 to 4 seconds (One Breath excepted).
10. **No paid service without the user's yes.** Free sources only unless they agree (no AI image or video credits). Keys live only in `~/.config/kadhai-cut/keys.env`, never in a project or a repository.
11. **Never use an English-only speech model on Tamil.** Use `kc transcribe` (multilingual), then write the words by ear.
12. **The user approves the storyboard in ContentSkills. Never approve it for them.** Never put footage, stills of the user, or keys in the public repository.

## Steps
1. **Look and fix colour.** Work in a new folder (never change the original file). `ffprobe` the take; make a contact sheet (`ffmpeg -i take -vf "fps=1/2,scale=216:-2,tile=6x2" -frames:v 1 contact.jpg`). HLG/BT.2020 phone takes: `kc colour take.mp4 take-sdr.mp4` (otherwise grey-green skin). SDR takes: just scale to 1080x1920, 30 fps, tag bt709. The audio rate must split evenly into frames (48000 or 44100 at 30 fps).
2. **Words.** `kc transcribe take.mp4 work/asr [--lang ta]` (Groq whisper-large-v3, free). It writes `words-asr.json`, `transcript.md` (a whole pass and a piece-by-piece pass: long takes make the whole pass skip or repeat lines, so trust the pieces) and a `script.md` table to fill. Write every line in Tanglish as actually said (the spelling people use online), mark unsure lines `(?)`, and show the table to the user to correct. Then `kc words script.md words.json --project <p>` shares each line's time over its words and saves them. Never run a `cut` job on non-English speech.
3. **Raw cut, approved.**
   `kc rawcut analyse take.mp4 work/rawcut --words work/asr/words-asr.json` finds pauses, repeated words, stammers and restarts. Check a suspected repeat by transcribing that stretch alone: the speech model often invents repeats.
   `kc rawcut review work/rawcut` opens a page: play with the cuts, click a row to hear it, tick or untick, press M twice to mark your own cut, Save. (Port 8765; pass `--port` if busy.)
   `kc rawcut render work/rawcut` makes `rawcut.mp4` (cut on whole frames and samples, lips stay in sync), `edl.json` and `words-rawcut.json`. Shift `script.md` times with `edl.json` if anything was cut.
   Show the user `rawcut.mp4` and wait for "approved".
4. **Choose the style, look and captions: always many options.** `kc style sheet <kind> --take take.mp4` lists eight fresh style + look pairs (best fits first, every look different, never the last three reels' looks) and draws them over a frame of the take in `style-options.jpg`. Show the picture and the numbered list. If none fits, `kc style looks --take take.mp4` draws all 18 looks and `kc style list` names all 13 styles; any style goes with any look. Ask where captions go: bottom, top or mixed (top suits takes with empty wall above the head). Record the pick: `kc style use <style> <look> <reel>`. The look's theme is `kc-<look>` (or `kadhai-cut`); install a missing one with `kc look <id>`.
5. **Project.** `kc cs contentskills_create_project '{"name":"<p>"}'`, `kc upload <p> rawcut.mp4` (files go to `assets/`), `kc words script.md words.json --project <p>`. Clean first if needed: burned-in captions `CAPTION_ROWS=1378-1498 kc erase in.mp4 clean.mp4`; cut-out scenes `kc scenes clean.mp4 footage.mp4 4.0-10.0`.
6. **Pictures.** One per named thing, chosen for meaning.
   Photo stickers: `kc sticker "laptop" work/stk/laptop` (Pexels, Unsplash, Wikimedia; rejects half and tiny subjects; draws `sheet.jpg`; retries "<word> isolated"). Look at the sheets, pick, then `kc bake stk/laptop/cut/NN.png assets/laptop-baked.png 340` and upload. Use `"src"`, `"baked": true, "pad": 94` on `overlays/sticker-pop`.
   Emoji and icons: `kc sticker --icon fluent-emoji-flat:chart-increasing work/icons` (colour emoji) or `--icon mdi:clock` (white line icon). It writes a PNG: **use the PNG; the renderer shows SVG as a broken image.** Use it with `overlays/emoji-pop` `{"image": ".../assets/x.png"}`.
   Clips: `kc stock video "..."`, then `kc clips`. Keep a credits file from each `candidates.json` (page, author, licence) beside the delivery.
7. **Storyboard.** Copy `$(kc home)/template/build_storyboard.py` (bottom captions) or `template/top-captions-example.py` (top captions, Proof Desk style); shape it the way the chosen style says. Labels start on the exact word time. Read the look's pieces and their props first (`~/contentskills/library/themes/<base>/overlays/pieces/*.js`, the comment at the top of each).
   The plan (`plan.json`) must give **every beat a `piece`**, mix at least three kinds (talk, text, ui, object, demo, diagram, chart), have at least three picture beats (object, ui, demo…), never three text beats in a row, and land something new every 1 to 1.5 s. Words-only pieces (slot-word, ghost-stack) are kind `text`, not `ui`.
   Save it: `kc save <p> storyboard.json` (or `contentskills_save_storyboard` with `expectedRevision`), and fix every problem it lists.
8. **Captions and layout guard.**
   Top or mixed: keep the band just above the head free (graphics above y ~700, stickers on the wall beside the speaker), then `kc captions storyboard.json --footage take.mp4 --words words.json --top` (or `--auto`, or `--at 14.2-16.4`; `--clear` for bottom). It measures the real head top, joins short sentences, covers the start and end, and gives way where a graphic sits in the band; move that graphic up if you want captions there.
   Then `kc guard storyboard.json --footage take.mp4 --assets assets --fix`: it must end with no HIDDEN lines. Save again.
9. **Preview and look at frames.** `kc preview <p> 0-12 12-23.07` (20 s or less a piece), `kc get <p> sections/ work/prev`, then pull frames with ffmpeg (a piece file starts at the half-second before its range). Check every face, caption, sticker, emoji and label by eye; fix and re-check before asking the user.
10. **Approve and make.** Send the user the project link (`http://localhost:3000/projects/<p>`) with a short beat-by-beat summary, and wait. `kc status <p>` must say APPROVED. If the user says they approved but it does not, they pressed Approve on a page opened before the last save: ask them to reload and press again. Then `kc make <p> deliverables/<reel>/<reel>-final.mp4` (makes, downloads, tags bt709, faststart, fetches `qa.png`). Look at frames of the final, send it, keep each version (`-v2`, …) and note what changed.

## Changes after the first make: redraw only what changed
Edit the build script, rebuild, re-run captions and guard, then `kc fix <p> storyboard.json [--plan plan.json]`. It compares against the saved storyboard, saves, and previews only the changed seconds (a moved word costs about a minute). Use `--dry` first to see the plan. The change needs a fresh approval (reload first), then `kc make` reuses every unchanged half-second (about a minute).

## Sound
Voice at about -14 LUFS, true peak at -1 dBTP or lower. Sound effects only on real beats (a sticker landing, a reveal, a stamp, a tap), never on every caption. Music, if any, ducks under the voice and drops out on the key line.

## Placement (1080x1920)
| Thing | Where |
|---|---|
| Captions, bottom | style `column` or the look's own, `captionPlacement: "fixed"`, about y 1520 to 1620 |
| Captions, top | `kc captions --top` puts them about 30 px above the hair (y ~790 for a seated take with the head top at y ~870) |
| Keyword pills, stacked words (top-caption reels) | centre y 380 to 560, size 66 to 105 |
| Lists, tags, credits | top-left, y 250 to 560 |
| Stickers and emoji beside the speaker | on the empty wall side, centre about (235, 1130), 300 px; the guard lifts them clear of the head |
| Big word behind the head | y 560 to 580, size about 140, width 760 or less; the guard shrinks or lifts it per take |
| Headline (bottom-caption reels) | y 222, size 82 or less |
| Full-screen photo or clip | `cutaway: true` with the full-frame `region` |

## Known traps
- Paper Collage: the original scraps fall across the face when they leave. `kc look collage` saves versions that lift and fade; run it once on a machine that installed the look earlier. The renderer sets `life` itself, so a `life` prop changes nothing.
- Paper Collage `cta-ribbon` and `name-tag` sit at y ~1385 by default: on a close selfie that is the mouth. Give them a `y` above the head or leave them out.
- `kc frames` or `kc preview` that stops with a JSON error usually means the saved storyboard still has a problem: read the `problems` list from the save. "Nothing new lands" wants another beat in `plan.json` at that time.
- A caption that touches the chin when the head dips: if a graphic already shows that word, take the word out of the captions there.
- Grey or green skin: the colour step was missed. Check skin at three moments before the final make.
- The `captions-heard` QA check uses an English model: it FAILs on Tamil and Tanglish and the video is still made. A `face-tracking` WARN is harmless when `kc guard` passed. Small-text WARNs mean a label is under 24 px: raise it.
- SVG images (icons, emoji) render as broken pictures: always PNG.
- Pieces whose `y` is their centre (big-word, ghost-stack, slot-word, stat, fx-tap, emoji-pop) reach about half their size above and below `y`.
- The speech model's whole-take pass skips stretches and invents repeats: confirm with the piece-by-piece pass before cutting anything.
- Live SVG filters make every frame slow: bake stickers and black-and-white clips first.
- Full-screen pieces without a `region` come out tiny.
- ContentSkills runs one job per project at a time; `kc fix` and `kc preview` queue their pieces.
- A make writes `out/cut.mp4` and renames the previous one `out/cut-vN.mp4`; `kc make` always delivers the new one.
