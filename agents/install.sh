#!/usr/bin/env bash
# agents/install.sh: link coding-agent configs (Claude Code, Codex, …)
#                    from ~/.dotfiles into the per-tool home dirs.
#
# Usage:
#   agents/install.sh            # dry-run: show what would happen
#   agents/install.sh --apply    # actually do it
#
# Skills, rules and commands come from agents.json. A real file already at a
# link target is moved to ~/.claude/backups/dotfiles-migration/<ts>/ first.

set -euo pipefail

# NOTE: with `set -e`, every function in this file MUST end with a
# non-conditional command or an explicit `return 0`. A trailing
# `[[ -f ... ]] && link ...` returns 1 when the test is false and aborts the
# whole script. We've hit this twice — don't be the third.

DOTFILES="${DOTFILES:-$HOME/.dotfiles}"
AGENTS="$DOTFILES/agents"
MANIFEST="$AGENTS/agents.json"
CLAUDE_HOME="$HOME/.claude"
CODEX_HOME="$HOME/.codex"

APPLY=0
for arg in "$@"; do
  case "$arg" in
    --apply) APPLY=1 ;;
    -h|--help)
      sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "unknown arg: $arg" >&2; exit 2 ;;
  esac
done

# ─── Logging ─────────────────────────────────────────────────────────────────
c_dim()   { printf '\033[2m%s\033[0m\n' "$*"; }
c_info()  { printf '\033[36m%s\033[0m\n' "$*"; }
c_ok()    { printf '\033[32m%s\033[0m\n' "$*"; }
c_warn()  { printf '\033[33m%s\033[0m\n' "$*"; }
c_err()   { printf '\033[31m%s\033[0m\n' "$*" >&2; }
plan()    { if [[ $APPLY -eq 1 ]]; then printf '  do  %s\n' "$*"; else printf '  would  %s\n' "$*"; fi; }
run()     { if [[ $APPLY -eq 1 ]]; then "$@"; fi; }

# ─── Preconditions ───────────────────────────────────────────────────────────
command -v jq >/dev/null || { c_err "jq required (brew install jq)"; exit 1; }
[[ -f "$MANIFEST" ]] || { c_err "manifest missing: $MANIFEST"; exit 1; }

# ─── Helpers ────────────────────────────────────────────────────────────────
ensure_parent() { mkdir -p "$(dirname "$1")"; }
already_link_to() {
  # already_link_to <link> <target>
  [[ -L "$1" ]] && [[ "$(readlink "$1")" == "$2" ]]
}

link() {
  # link <src-in-repo> <dest-in-home>
  local src="$1" dest="$2"
  if already_link_to "$dest" "$src"; then
    c_dim "  ok    $dest"
    return
  fi
  if [[ -e "$dest" || -L "$dest" ]]; then
    plan "backup $dest"
    if [[ $APPLY -eq 1 ]]; then
      local ts; ts=$(date +%Y%m%d-%H%M%S)
      local backup_dir="$CLAUDE_HOME/backups/dotfiles-migration/$ts"
      mkdir -p "$backup_dir"
      mv -- "$dest" "$backup_dir/$(basename "$dest")"
    fi
  fi
  plan "ln -s $src $dest"
  if [[ $APPLY -eq 1 ]]; then
    ensure_parent "$dest"
    ln -sf -- "$src" "$dest"
  fi
}

# ─── Reconcile: create symlinks per manifest ────────────────────────────────
link_claude_skill() { link "$AGENTS/$2" "$CLAUDE_HOME/skills/$1"; }
link_codex_skill()  { [[ -d "$CODEX_HOME" ]] && link "$AGENTS/$2" "$CODEX_HOME/skills/$1"; }
link_claude_rule()  { link "$AGENTS/$2" "$CLAUDE_HOME/rules/$(basename "$2")"; }
# Codex has no per-file rules dir; rules merge into AGENTS.md (handled separately).
link_claude_command(){ link "$AGENTS/$2" "$CLAUDE_HOME/commands/$(basename "$2")"; }

reconcile_top_level_codex_files() {
  [[ -d "$CODEX_HOME" ]] || return 0
  [[ -f "$AGENTS/codex/AGENTS.md" ]]   && link "$AGENTS/codex/AGENTS.md"   "$CODEX_HOME/AGENTS.md"
  [[ -f "$AGENTS/codex/config.toml" ]] && link "$AGENTS/codex/config.toml" "$CODEX_HOME/config.toml"
  return 0
}

reconcile_top_level_claude_files() {
  [[ -f "$AGENTS/claude/settings.json" ]] && link "$AGENTS/claude/settings.json" "$CLAUDE_HOME/settings.json"
  [[ -f "$AGENTS/claude/statusline.sh" ]] && link "$AGENTS/claude/statusline.sh" "$CLAUDE_HOME/statusline.sh"
  [[ -f "$AGENTS/claude/mcp.json" ]]      && link "$AGENTS/claude/mcp.json"      "$CLAUDE_HOME/mcp.json"
  if [[ -d "$AGENTS/claude/hooks" ]]; then
    shopt -s nullglob
    for f in "$AGENTS/claude/hooks"/*; do
      link "$f" "$CLAUDE_HOME/hooks/$(basename "$f")"
    done
    shopt -u nullglob
  fi
  if [[ -d "$AGENTS/claude/agents" ]]; then
    shopt -s nullglob
    for f in "$AGENTS/claude/agents"/*; do
      link "$f" "$CLAUDE_HOME/agents/$(basename "$f")"
    done
    shopt -u nullglob
  fi
  return 0
}

reconcile_manifest() {
  c_info "[reconcile] linking manifest entries"

  # skills
  while IFS=$'\t' read -r name path tools; do
    for tool in ${tools//,/ }; do
      case "$tool" in
        claude) link_claude_skill "$name" "$path" ;;
        codex)  link_codex_skill  "$name" "$path" ;;
      esac
    done
  done < <(jq -r '.skills[]? | "\(.name)\t\(.path)\t\(.tools | join(","))"' "$MANIFEST")

  # rules: claude only (per-file). codex consumes rules via merged AGENTS.md
  # which we deliberately do NOT generate — codex's AGENTS.md is hand-edited
  # and also written by installers (e.g. compound-engineering's tool map).
  while IFS=$'\t' read -r name path tools; do
    for tool in ${tools//,/ }; do
      case "$tool" in
        claude) link_claude_rule "$name" "$path" ;;
      esac
    done
  done < <(jq -r '.rules[]? | "\(.name)\t\(.path)\t\(.tools | join(","))"' "$MANIFEST")

  # commands
  while IFS=$'\t' read -r name path tools; do
    for tool in ${tools//,/ }; do
      case "$tool" in
        claude) link_claude_command "$name" "$path" ;;
      esac
    done
  done < <(jq -r '.commands[]? | "\(.name)\t\(.path)\t\(.tools | join(","))"' "$MANIFEST")
}

reconcile_plugins() {
  c_info "[reconcile] dispatching plugin install per manager"
  while IFS=$'\t' read -r mgr name source; do
    case "$mgr" in
      claude-marketplace)
        # settings.json declares enabledPlugins; claude reconciles on launch.
        c_dim "  marketplace plugin: $name (auto-reconciled by claude on launch)"
        ;;
      npx)
        c_dim "  npx package: $name (declarative only)"
        ;;
      brew)
        if brew list "$name" >/dev/null 2>&1; then
          c_dim "  brew: $name already installed"
        else
          plan "brew install $name"
          run brew install "$name"
        fi
        ;;
      git)
        plan "git fetch $source"
        # repo-specific install left as future extension
        ;;
      *)
        c_warn "  unknown manager: $mgr ($name)"
        ;;
    esac
  done < <(jq -r '.plugins[]? | "\(.manager)\t\(.name)\t\(.source // "")"' "$MANIFEST")
  # External CLI tools (jq, npx packages, brew installs) are handled by their
  # respective dotfiles modules (Brewfile, node/install.sh, pipx/install.sh, …).
  # No reason to duplicate them here.
}

# ─── Main ────────────────────────────────────────────────────────────────────
mode_label() { [[ $APPLY -eq 1 ]] && echo "APPLY" || echo "DRY-RUN"; }
c_info "agents/install.sh — mode: $(mode_label)"

reconcile_top_level_claude_files
reconcile_top_level_codex_files
reconcile_manifest
reconcile_plugins

c_ok "done."
if [[ $APPLY -eq 0 ]]; then
  c_dim "(re-run with --apply to make changes)"
fi
exit 0
