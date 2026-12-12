#!/bin/sh
# uv from Astral's standalone installer instead of Homebrew. Homebrew has no
# prebuilt uv for older macOS releases and compiles it, plus Rust, from source.
# Installs uv and uvx to ~/.local/bin (already on PATH via pipx/exports.sh).
# UV_NO_MODIFY_PATH keeps the installer, and later `uv self update` runs, from
# adding lines to .zshrc. Update with: uv self update

if [ -x "$HOME/.local/bin/uv" ]; then
  echo "uv already installed: $("$HOME/.local/bin/uv" --version). Update with 'uv self update'."
else
  curl -LsSf https://astral.sh/uv/install.sh |
    env UV_INSTALL_DIR="$HOME/.local/bin" UV_NO_MODIFY_PATH=1 sh
fi
