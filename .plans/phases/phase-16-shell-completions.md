# Phase 16: Shell Completions — Implementation Plan

## Status
in progress

## Overview
Enable Typer's built-in shell completion support so users can tab-complete `tyta` commands, subcommands, and flags in bash, zsh, and fish. This is a small quality-of-life improvement with no API or business logic changes.

## Dependencies
- Phase 14 must be complete (link: phases/phase-14-remove-trips-summary.md) — ensures the command set is stable before generating completions

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `tyta --install-completion` installs the completion script for the current shell
- [ ] `tyta --show-completion` prints the raw completion script
- [ ] Tab completion works for top-level commands (`auth`, `vehicles`, `trips`, `electric`, `climate`, `remote`, `status`, `config`)
- [ ] Tab completion works for subcommands (e.g. `tyta auth <TAB>` → `login`, `logout`, `status`)
- [ ] Tab completion works for flags (e.g. `tyta trips list --<TAB>` → `--from`, `--to`, `--limit`, `--page`, `--route`, `--vin`)
- [ ] README documents how to install completions (one-liner per shell)

## Task Breakdown
- [ ] Verify Typer's completion feature is active — Typer enables `--install-completion` / `--show-completion` by default when `add_completion=True` (the default); confirm it is not disabled in `cli/main.py`
- [ ] If disabled, re-enable it (remove `add_completion=False` if present)
- [ ] Test completion scripts manually in bash and zsh
- [ ] Update README with a "Shell Completions" section showing install commands for bash, zsh, and fish

## Progress Notes
Typer generates completions automatically from the command tree. No custom completion logic should be needed — this phase is primarily enabling the feature and documenting it.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/16-shell-completions
- PR: (add when opened)
