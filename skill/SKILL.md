---
name: kadhai-cut
description: Edit a talking-head take (Tamil, Tanglish or any language) into a finished reel - clean raw cut approved first, then a chosen style and look (13 styles such as Kadhai Cut, Proof Desk, Daily Series, Myth Buster, Countdown, Story Time; 18 looks; eight options drawn over the take every time), full-frame speaker, real whole-subject photo stickers, words that never hide behind the head, and fixes that redraw only the changed seconds. Uses free local tools (ContentSkills, Apple Vision, ffmpeg, free photo libraries). Triggers on "kadhai cut this", "edit this reel", "make a reel from this take".
---

# Kadhai Cut

Every tool runs through `kc` (on the PATH after setup; `kc home` prints the repository folder, `kc help` lists commands).
**First time on a machine:** clone the repository and run `./setup.sh` (Homebrew tools, its own `.venv`, the Apple Vision tools, ContentSkills with the faster-renders patch, the keys file, `kc` and this skill). `kc doctor` checks a machine. Then `kc start` in a terminal left open (ContentSkills with the fast settings), and `./setup.sh` once more to install the 18 looks. Keys go in `~/.config/kadhai-cut/keys.env`.

## Rules that do not bend
1. **Never cut the face.** Hair, jaw and chin stay fully visible in every frame. No boxes around the head, no opaque panel over the chest. Remove the background if a scene needs space.
2. **The raw cut comes first and the user approves it.** No graphics until the speech cut is approved. Never decorate a cut that is still changing.
3. **Nothing important hides behind the head.** A word behind the speaker may lose at most 6% of any letter at any moment; `kc guard` checks this and moves, shrinks or brings it forward.
4. **Whole subjects only.** A sticker shows the complete object: never a half animal, a cut-off product or a head without a chin. `kc sticker` refuses those.
5. **Show the real thing.** A named object, animal, place or number appears as a photo, clip or proof on the word that names it. Plain type alone is not enough. Meaning first: the picture must match what is said, not just the keyword.
6. **A fresh look every reel.** Pick the style and look with the user from many options (`kc style sheet <kind> --take <take>`: eight pairs drawn over their own frame); never reuse the last reel's look or its signature moves.
7. **Zoom 1.05 at most** on the speaker, one accent colour, at most one effect every 4 seconds, a visual change every 2 to 4 seconds (One Breath excepted).
8. **Captions under the chin**, one line, one or two key words highlighted (bright yellow `#FFD600` or the look's accent; red only for a negative beat). Erase burned-in captions first; never hide them behind a panel.
9. **No paid service without the user's yes.** Free sources only unless they agree. Keys live in `~/.config/kadhai-cut/keys.env`, never in a project or a repository.
10. **Never use an English-only speech model on Tamil.** Use a multilingual model and correct the words by ear.

## Steps
1. **Look and fix colour.** `ffprobe` the take and make a contact sheet. Work at 1080x1920, 30 fps. Then `kc colour take.mp4 take-sdr.mp4` (HDR phone takes give grey-green skin otherwise).
2. **Raw cut, approved.**
   `kc rawcut analyse take-sdr.mp4 work/rawcut [--words words.json]` finds pauses (on by default), repeated words and stammers (from the words), and restarts (by sound, off unless very likely).
   `kc rawcut review work/rawcut` opens a page: play with the cuts, click a row to hear it, tick or untick, press M twice to mark your own cut, Save.
   `kc rawcut render work/rawcut` makes `rawcut.mp4` (cut on whole frames and samples, so lips stay in sync), `edl.json` (source to output times) and `words-rawcut.json`.
   Show the user `rawcut.mp4` and wait for "approved". Keep the deletion list with the reason for each cut.
3. **Choose the style and look: always give many options.** Run `kc style sheet <kind> --take <take.mp4>`: it lists eight fresh style + look pairs (best fits first, every look different, never the last three reels' looks) and draws them over a frame of the user's own take in `style-options.jpg`. Show the user that picture and the numbered list, every time, never just two or three. If none fits, `kc style looks --take <take.mp4>` draws all 18 looks, and `kc style list` names all 13 styles, so the user can mix any style with any look. The user picks; `kc style use <style> <look> <reel>` records it. Agree where captions go too: bottom, top (above the head) or mixed (`styles/catalog.json` → captions; each style has a default). The style sets the shape, moves and pace; the look is the ContentSkills theme (`kc-<look>`, or `kadhai-cut`; install a look once with `node scripts/install-theme.mjs --look <id>`).
4. **Clean.** Burned-in white captions: `CAPTION_ROWS=1378-1498 kc erase rawcut.mp4 clean.mp4`. Cut-out scenes for comparisons and lists: `kc scenes clean.mp4 footage.mp4 4.0-10.0,27.7-32.9`.
5. **Words.** Load `words-rawcut.json` (already shifted to the cut), check the spelling people use online (Tanglish for Tamil), one token per spoken word, and save with `contentskills_save_words`. Do not run a `cut` job on non-English speech.
6. **Pictures.** One per named thing, chosen for meaning.
   Stickers: `kc sticker "elephant" work/stk/elephant` searches Pexels, Unsplash and Wikimedia (`--sources ...,pixabay` too, when Pixabay allows downloads), cuts out every photo, rejects half subjects and tiny ones, ranks by size and clean background, and draws `sheet.jpg`. Look at the sheet, take the best, then `kc bake cut.png hero.png 560`.
   Icons: `kc sticker --icon mdi:clock-outline work/stk/icons`. Clips: `kc stock video "..."`, then `kc clips`.
   Keep a credits ledger: `candidates.json` holds each picture's page, author and licence.
7. **Storyboard.** Copy `$(kc home)/template/build_storyboard.py`; shape it the way the chosen style says. Labels start on the exact word time. Then guard the layout:
   `kc guard storyboard.json --footage footage.mp4 --assets <project assets> --fix` (person measured from the footage, five frames a second, cached). It must end with no HIDDEN lines. Save: `kc save <project> <file>`.
   **Caption position:** for "top" or "mixed", keep the band above the head free of graphics in those stretches, then `kc captions storyboard.json --footage footage.mp4 --words words.json --top` (or `--auto`, or `--at 14.2-16.4,40-44`; `--clear` puts them back). It sets the height from the real head top, changes only in pauses, and refuses stretches under 2 s or where a graphic sits.
8. **Look at frames.** `kc frames <project> 1,3,6 sheet.jpg` (12 moments at most). Check every face, caption, sticker and label by eye.
9. **Pre-draw.** `kc prerender <project> storyboard.json` (sections of 20 s or less).
10. **Make.** The user approves the storyboard in ContentSkills. Never approve it for them. Run `make`, tag the new `out/cut.mp4` with `kc colour --tag cut.mp4 final-v1.mp4`, and watch it with sound. Export versions (`-v1`, `-v2`, …) and note beside each what changed.

## Changes after the first make: redraw only what changed
Edit the storyboard, then `kc fix <project> storyboard.json [--plan plan.json]`. It compares against the saved storyboard, saves the edit, and previews only the changed seconds (a moved word costs about a minute; an untouched second costs nothing). The user approves, and `make` reuses every unchanged half-second from the cache (about a minute for 70 s). Use `--dry` to see what would change first. Run the layout guard again if anything behind the speaker moved.

## Sound
Voice at about -14 LUFS, true peak at -1 dBTP or lower. Sound effects only on real beats (a sticker landing, a reveal, a snap), never on every caption. Music, if any, ducks under the voice and drops out on the key line.

## Placement (1080x1920)
| Thing | Where |
|---|---|
| Headline | y 222, size 82 or less |
| Keyword slam | y 250, `maxSize` 140 |
| Stickers with price tags | centre y 390 to 600, label y 300; the guard lifts them clear of the head |
| Big word behind the head | starts at y 560, size 300; the guard lowers size or lifts it per take |
| Full-screen photo or clip | `cutaway: true` with the full-frame `region` |
| Captions | style `column`, `captionPlacement: "fixed"`, about y 1520 to 1620 |

## Known traps
- Check skin against the converted take at three moments before the final make. Grey or green skin means the colour step was missed.
- The `captions-heard` check uses an English model, so it fails on Tamil speech. Check captions by eye.
- Live SVG filters make every frame slow. Bake stickers and black-and-white clips first.
- Full-screen pieces without a `region` come out tiny.
- Preview files start at the half-second before the range asked for; allow for that when pulling frames.
- ContentSkills runs one job per project at a time; `kc fix` queues its pieces.
- A make writes the new video to `out/cut.mp4` and renames the previous one `out/cut-vN.mp4`: deliver `cut.mp4`.
- The `captions-heard` FAIL on a Tamil make is the English-model false alarm; the video is still made.
