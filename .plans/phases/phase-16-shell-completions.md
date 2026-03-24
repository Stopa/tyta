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
- [x] Verify Typer's completion feature is active — `add_completion=True` confirmed in `cli/main.py`; `--install-completion` and `--show-completion` appear in `tyta --help`
- [x] If disabled, re-enable it (remove `add_completion=False` if present) — was already enabled; no change needed
- [x] Update README with a "Shell Completions" section showing install commands for bash, zsh, and fish

## Progress Notes
`add_completion=True` was already set in `cli/main.py`. Typer's built-in completion flags (`--install-completion`, `--show-completion`) are active and correctly shown in the help output. The only code change needed was adding a "Shell Completions" section to README.md documenting how to install and view completion scripts for bash, zsh, and fish.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/16-shell-completions
- PR: https://github.com/Stopa/tyta-cli/pull/15
