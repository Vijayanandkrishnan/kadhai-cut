# Instructions for AI agents

These are for an AI coding agent (Claude Code, Codex, Cursor, Gemini CLI or similar) working with this repository. People should start with [README.md](README.md).

## "Set up" / "set me up" / "set up https://github.com/Vijayanandkrishnan/kadhai-cut"

1. **Check the machine.** This needs macOS 13+ (Apple Vision). On Windows or Linux, say it is not supported and stop. Check that Homebrew is installed (`command -v brew`). If not, give the user the one-line install from https://brew.sh and wait. Never run it for them, because it asks for their password.
2. **Get the repository.** If you are not already inside it: `git clone https://github.com/Vijayanandkrishnan/kadhai-cut.git ~/kadhai-cut`. If `~/kadhai-cut` already exists, `cd` there and `git pull` instead.
3. **Run `./setup.sh`** from the repository folder. It may take 5 to 15 minutes.
   - If it stops because `swiftc` is missing, ask the user to run `xcode-select --install` and finish the dialog that opens, then run `./setup.sh` again.
   - If it says `~/.local/bin` is not on the PATH, add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc`. Tell the user you did, and use the full path `~/.local/bin/kc` for the rest of this session.
4. **Start ContentSkills** in the background and leave it running: `~/.local/bin/kc start`. Wait until `http://localhost:4100/mcp` answers (`curl -s -m 2 -o /dev/null http://localhost:4100/mcp`). The first start can take several minutes. If ports 3000, 4000 or 4100 are already used by another ContentSkills, use that one.
5. **Run `./setup.sh` again.** With ContentSkills up, it installs the Kadhai Cut theme and the 18 looks, and ends with `Ready.`
6. **Check with `~/.local/bin/kc doctor`** and report each line that is not `ok`.
7. **Keys.** Tell the user where the keys file is (`~/.config/kadhai-cut/keys.env`) and where to get free keys (Pexels, Unsplash, and optionally Pixabay; links are in the file and the README). Ask the user to paste the keys into the file themselves. Never ask for keys in chat, never type keys into any file or form, and never print the file's contents.
8. **Finish** by telling the user: open `http://localhost:3000`, keep the ContentSkills window open while editing, and say "kadhai cut this <path to take>" to make a reel.

## Editing a reel

Follow [skill/SKILL.md](skill/SKILL.md) exactly. When setup has run, it is also installed as the `kadhai-cut` skill. The rules that matter most:

- **The raw cut first.** The user approves the clean raw cut (`kc rawcut review`) before any graphics.
- **Let the user choose.** Offer `kc style suggest <kind>` and let them pick a style, a look and where captions go. Never reuse the last reel's look.
- **Never cut, box or cover the speaker's face.** Run `kc guard` on every storyboard, and only whole subjects as stickers (`kc sticker`).
- **Never approve a storyboard in ContentSkills for the user.** They approve it in the app.
- **Corrections go through `kc fix`,** which redraws only the changed seconds, never a full re-render.
- **No paid services or credits without the user's explicit yes.** Everything here is free.
- **Keys stay out of the repository.** Never commit footage, photos of people or keys.

## Working on this repository

- Python tools run with the repository's own `.venv` (through `kc`). Add new Python dependencies to `requirements.txt`.
- New tools go in `scripts/`, with a `kc` subcommand in `bin/kc` and a step in `skill/SKILL.md`.
- Before you push, check that no key values, personal paths, footage or photos are in the diff.
