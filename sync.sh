#!/usr/bin/env bash
# sync-tools.sh — Pull updates from GitHub and sync to ~/.claude/skills/
# Usage: bash ~/my-agent-tools/sync.sh
# Run this on any device to get the latest skills and commands.

set -e
shopt -s nullglob

# Resolve the repo directory from this script's own location, so sync.sh
# works regardless of where the repo is cloned (no hardcoded path).
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="$HOME/.claude/skills"

echo "Pulling latest from GitHub..."
cd "$REPO_DIR" && git pull

echo "Syncing skills to $SKILLS_DIR ..."
for skill_dir in "$REPO_DIR/skills/"/*/; do
  skill_name=$(basename "$skill_dir")
  dest="$SKILLS_DIR/$skill_name"

  # No-clobber list: these user-extensible files are preserved during sync.
  # pitfalls.md, examples.md, and verification-issue-ledger.md are protected.
  # All other files (SKILL.md, references/*, etc.) are overwritten by the
  # repo version. If you customise other files locally, back them up
  # before running sync.sh.
  pitfalls_backup=""
  examples_backup=""
  ledger_backup=""
  if [[ -f "$dest/pitfalls.md" ]]; then
    pitfalls_backup=$(mktemp)
    cp "$dest/pitfalls.md" "$pitfalls_backup"
  fi
  if [[ -f "$dest/examples.md" ]]; then
    examples_backup=$(mktemp)
    cp "$dest/examples.md" "$examples_backup"
  fi
  if [[ -f "$dest/verification-issue-ledger.md" ]]; then
    ledger_backup=$(mktemp)
    cp "$dest/verification-issue-ledger.md" "$ledger_backup"
  fi

  # Trap lifecycle: defined per-iteration so $dest and *_backup variables
  # still hold their current-iteration values when the trap fires. Cleared
  # at the end of each iteration (trap - EXIT INT TERM) so the previous
  # skill's cleanup function does not fire when the next skill is processed.
  cleanup() {
    [[ -n "$pitfalls_backup" && -f "$pitfalls_backup" ]] && mv "$pitfalls_backup" "$dest/pitfalls.md" 2>/dev/null || true
    [[ -n "$examples_backup" && -f "$examples_backup" ]] && mv "$examples_backup" "$dest/examples.md" 2>/dev/null || true
    [[ -n "$ledger_backup" && -f "$ledger_backup" ]] && mv "$ledger_backup" "$dest/verification-issue-ledger.md" 2>/dev/null || true
  }
  trap cleanup EXIT INT TERM

  # Full recursive copy (handles flat and nested skill layouts)
  mkdir -p "$dest"
  cp -r "$skill_dir/." "$dest/"

  # Restore user-maintained files (overrides repo templates just copied)
  # Clear each backup var after restore so the trap handler won't re-attempt
  if [[ -n "$pitfalls_backup" ]]; then
    mv "$pitfalls_backup" "$dest/pitfalls.md"
    pitfalls_backup=""
    echo "  ⏭ $skill_name/pitfalls.md (user file preserved)"
  fi
  if [[ -n "$examples_backup" ]]; then
    mv "$examples_backup" "$dest/examples.md"
    examples_backup=""
    echo "  ⏭ $skill_name/examples.md (user file preserved)"
  fi
  if [[ -n "$ledger_backup" ]]; then
    mv "$ledger_backup" "$dest/verification-issue-ledger.md"
    ledger_backup=""
    echo "  ⏭ $skill_name/verification-issue-ledger.md (user file preserved)"
  fi

  trap - EXIT INT TERM  # Clear trap after successful restore

  echo "  ✓ $skill_name"
done

# ── Commands ──────────────────────────────────────────────
# All commands use 'description:' frontmatter → installed to ~/.claude/commands/<name>.md
# Hybrid routing (fallback): if a command file has 'name:' in frontmatter,
# it is routed to ~/.claude/skills/<name>/SKILL.md instead (currently unused).
echo "Syncing commands to $HOME/.claude/ ..."
for cmd_file in "$REPO_DIR/commands/"*.md; do
  [[ -f "$cmd_file" ]] || continue
  cmd_name=$(basename "$cmd_file" .md)
  if head -20 "$cmd_file" | grep -q '^name:'; then
    # Skill-type: install to skills dir as SKILL.md
    dest="$SKILLS_DIR/$cmd_name"
    mkdir -p "$dest"
    # No-clobber: skip if local SKILL.md already exists (user may have customizations)
    if [[ -f "$dest/SKILL.md" ]]; then
      echo "  ⊘ $cmd_name — skipped (local SKILL.md exists; delete to re-sync)"
    else
      cp "$cmd_file" "$dest/SKILL.md"
      echo "  ✓ $cmd_name (→ skills/$cmd_name/SKILL.md)"
    fi
  else
    # Regular command: install to commands dir (always overwritten — local
    # customizations, if any, will be replaced by the repo version)
    mkdir -p "$HOME/.claude/commands"
    cp "$cmd_file" "$HOME/.claude/commands/$cmd_name.md"
    echo "  ✓ $cmd_name (→ commands/$cmd_name.md)"
  fi
done

# ── Reference files ───────────────────────────────────────
# Commands read these at run time by their installed path, ~/.claude/references/<name>
# (e.g. /auto-run reads auto-run-detail.md). Always overwritten, like the commands,
# because a command and its reference file belong to the same version.
REFERENCES_DIR="$HOME/.claude/references"
echo "Syncing reference files to $REFERENCES_DIR ..."
for reference_file in "$REPO_DIR/references/"*.md; do
  [[ -f "$reference_file" ]] || continue
  mkdir -p "$REFERENCES_DIR"
  cp "$reference_file" "$REFERENCES_DIR/$(basename "$reference_file")"
  echo "  ✓ $(basename "$reference_file")"
done

# ── Helper scripts ────────────────────────────────────────
# Skills call these by their installed path, ~/.claude/scripts/<name>
# (e.g. qc's --sub runs `python ~/.claude/scripts/qc_sub_rotate.py <id>`).
# No-clobber: an existing file that differs from the repo copy is left alone
# (you may have your own version); delete it to re-sync.
SCRIPTS_DIR="$HOME/.claude/scripts"
echo "Syncing helper scripts to $SCRIPTS_DIR ..."
for script_file in "$REPO_DIR/scripts/"*; do
  [[ -f "$script_file" ]] || continue
  script_name=$(basename "$script_file")
  dest="$SCRIPTS_DIR/$script_name"
  mkdir -p "$SCRIPTS_DIR"
  if [[ ! -e "$dest" ]]; then
    cp "$script_file" "$dest"
    echo "  ✓ $script_name"
  elif cmp -s "$script_file" "$dest"; then
    echo "  = $script_name (unchanged)"
  else
    echo "  ⊘ $script_name — skipped (local copy differs; delete it to re-sync)"
  fi
done

echo "Done."
