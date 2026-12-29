#!/bin/bash
# One-time setup of Kadhai Cut on a Mac (Apple silicon or Intel, macOS 13+). Safe to run again.
#   ./setup.sh            set everything up
#   ./setup.sh --check    only report what is missing
# Everything stays in its own place, so nothing clashes with other projects:
#   this folder/.venv            the Python packages these tools use (nothing installed system-wide)
#   ~/contentskills              ContentSkills (or set CONTENTSKILLS_HOME), with the faster-renders patch
#   ~/.config/kadhai-cut/        your keys (keys.env, never in git) and the style history
#   ~/.local/bin/kc              the kc command          ~/.claude/skills/kadhai-cut   the skill (a link to skill/)
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"; CHECK=0; [ "$1" = "--check" ] && CHECK=1
CS_HOME="${CONTENTSKILLS_HOME:-$HOME/contentskills}"; CS_COMMIT=36117a0a7c0bbfbfb297c8329bbc79a20b628531
ok() { printf '  ok   %s\n' "$1"; }; miss() { printf '  MISSING  %s\n' "$1"; MISSING=1; }; MISSING=0
echo "Kadhai Cut setup ($ROOT)"

# 1. Tools from Homebrew
[ "$(uname)" = Darwin ] || { echo "Kadhai Cut's cut-out and person tools use Apple Vision: macOS only."; exit 1; }
for t in ffmpeg node python3 swiftc git; do
  if command -v $t >/dev/null; then ok "$t"; else
    case $t in swiftc) miss "swiftc (run: xcode-select --install)";; python3) miss "python3 (brew install python)";; *) miss "$t (brew install $t)";; esac
  fi
done
command -v node >/dev/null && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 22 ] && ok "node 22+" || miss "node 22 or newer (brew install node)"
command -v ffmpeg >/dev/null && (ffmpeg -hide_banner -filters 2>/dev/null | grep -q zscale && ok "ffmpeg with zscale (HDR colour fix)" || miss "ffmpeg built with zimg: brew reinstall ffmpeg")
if command -v uv >/dev/null; then ok "uv"; elif [ -d "$CS_HOME/node_modules" ]; then ok "uv not needed (ContentSkills already set up)"; else miss "uv, for ContentSkills' Python (brew install uv)"; fi
if [ $CHECK = 0 ] && [ $MISSING = 1 ] && command -v brew >/dev/null; then
  echo "Installing what is missing with Homebrew…"
  for f in ffmpeg node python git uv; do brew list --formula $f >/dev/null 2>&1 || brew install $f; done
  command -v swiftc >/dev/null || { echo "Install the Xcode command line tools (xcode-select --install), then run this again."; exit 1; }
  MISSING=0
fi

# 2. This folder's own Python
if [ -x "$ROOT/.venv/bin/python" ] && "$ROOT/.venv/bin/python" -c "import numpy, cv2, PIL" 2>/dev/null; then ok "Python packages (.venv)"
elif [ $CHECK = 1 ]; then miss "Python packages (.venv)"
else python3 -m venv "$ROOT/.venv" && "$ROOT/.venv/bin/pip" install -q --upgrade pip && "$ROOT/.venv/bin/pip" install -q -r "$ROOT/requirements.txt" && ok "Python packages installed in .venv"; fi

# 3. The Apple Vision tools
for t in cutout person_matte; do
  if [ -x "$ROOT/scripts/$t" ] && [ "$ROOT/scripts/$t" -nt "$ROOT/scripts/$t.swift" ]; then ok "$t"
  elif [ $CHECK = 1 ]; then miss "$t (built from scripts/$t.swift)"
  else swiftc -O "$ROOT/scripts/$t.swift" -o "$ROOT/scripts/$t" 2>&1 | grep -v warning || true; ok "$t built"; fi
done

# 4. ContentSkills, with the faster-renders patch
PATCH="$ROOT/patches/contentskills-faster-renders.patch"
if [ -d "$CS_HOME/.git" ]; then ok "ContentSkills at $CS_HOME"
elif [ $CHECK = 1 ]; then miss "ContentSkills (would clone to $CS_HOME)"
else git clone -q https://github.com/blotato/contentskills.git "$CS_HOME" && ok "ContentSkills cloned"; fi
if [ -d "$CS_HOME/.git" ]; then
  if (cd "$CS_HOME" && git apply --reverse --check "$PATCH" 2>/dev/null); then ok "faster-renders patch applied"
  elif [ $CHECK = 1 ]; then miss "faster-renders patch"
  elif (cd "$CS_HOME" && git apply --check "$PATCH" 2>/dev/null); then (cd "$CS_HOME" && git apply "$PATCH") && ok "faster-renders patch applied"
  elif [ -z "$(cd "$CS_HOME" && git status --porcelain)" ]; then
    (cd "$CS_HOME" && git checkout -q $CS_COMMIT && git apply "$PATCH") && ok "ContentSkills pinned to the tested version and patched"
  else echo "  NOTE: ContentSkills has local changes and the patch does not apply; left as it is (renders will be slower)."; fi
  if [ $CHECK = 0 ] && [ ! -d "$CS_HOME/node_modules" ]; then echo "Setting up ContentSkills (its own setup; it may take a while)…"; (cd "$CS_HOME" && node scripts/setup.mjs) || true; fi
fi

# 5. Keys, the kc command and the skill
CFG="$HOME/.config/kadhai-cut"
if [ -f "$CFG/keys.env" ]; then ok "keys file ($CFG/keys.env)"
elif [ $CHECK = 1 ]; then miss "keys file"
else
  mkdir -p "$CFG" && chmod 700 "$CFG"
  cat > "$CFG/keys.env" <<'K'
# Free keys for photo and clip search (kc sticker, kc stock). Fill in what you have; a missing key skips that library.
# Pexels: https://www.pexels.com/api/   Unsplash: https://unsplash.com/developers   Pixabay: https://pixabay.com/api/docs/
# Groq (free speech-to-text for Tamil and other languages, kc transcribe): https://console.groq.com/keys
PEXELS_KEY=
UNSPLASH_ACCESS_KEY=
PIXABAY_KEY=
GROQ_KEY=
K
  chmod 600 "$CFG/keys.env"; echo "  made $CFG/keys.env: add your free keys there (Pexels, Unsplash, Pixabay, Groq)"
fi
if [ $CHECK = 0 ]; then
  mkdir -p "$HOME/.local/bin" "$HOME/.claude/skills"
  ln -sfn "$ROOT/bin/kc" "$HOME/.local/bin/kc"; ok "kc command (~/.local/bin/kc)"
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "  add to your shell profile: export PATH=\"\$HOME/.local/bin:\$PATH\"";; esac
  if [ -e "$HOME/.claude/skills/kadhai-cut" ] && [ ! -L "$HOME/.claude/skills/kadhai-cut" ]; then mv "$HOME/.claude/skills/kadhai-cut" "$HOME/.claude/skills/kadhai-cut.old-$(date +%s)"; fi
  ln -sfn "$ROOT/skill" "$HOME/.claude/skills/kadhai-cut"; ok "skill linked (~/.claude/skills/kadhai-cut, updates with git pull)"
else
  [ -L "$HOME/.local/bin/kc" ] && ok "kc command" || miss "kc command"
  [ -e "$HOME/.claude/skills/kadhai-cut/SKILL.md" ] && ok "skill" || miss "skill"
fi

# 6. Looks (needs ContentSkills running)
if curl -s -m 2 -o /dev/null "${CS_MCP:-http://localhost:4100/mcp}"; then
  if [ $CHECK = 0 ]; then node "$ROOT/scripts/install-theme.mjs" | tail -1; "$ROOT/bin/kc" looks; else ok "ContentSkills is running"; fi
else echo "  ContentSkills is not running: start it with 'kc start' (leave it open), then run './setup.sh' again to install the 18 looks."; fi

[ $MISSING = 0 ] && echo "Ready. In Claude Code say: kadhai cut this <your take>." || { echo "Some things are missing (see above)."; exit 1; }
