# tyta — Master Plan

## Overview

`tyta` is a Python CLI tool that communicates directly with the Toyota Connected Services API. CLI invocation: `tyta`. Package: `tyta`. Module: `tyta`.

**Reference documents:**
- [spec.md](spec.md) — what to build: Toyota API reference, architectural decisions, project structure, command reference
- [workflow.md](workflow.md) — how to build it: branching, commits, quality gates, CI/CD, release flow
- [review.md](review.md) — code review agent instructions and checklist

---

## Phase Status Overview

This table is the single source of truth for phase progress. Agents must update it when claiming or completing a phase.

| # | Phase | Status | Depends on | Plan document | Branch |
|---|---|---|---|---|---|
| 1 | Foundation | complete | — | phases/phase-1-foundation.md | main |
| 2 | HTTP Client & API Layer | complete | 1 | phases/phase-2-http-client.md | phase/2-http-client |
| 3 | Vehicles & Status | complete | 2 | phases/phase-3-vehicles-status.md | phase/3-vehicles-status |
| 4 | Electric & Climate | complete | 3 | phases/phase-4-electric-climate.md | phase/4-electric-climate |
| 5 | Trips & Remote Commands | complete | 3 | phases/phase-5-trips-remote.md | phase/5-trips-remote |
| 6 | Polish | complete | 3, 4, 5 | phases/phase-6-polish.md | phase/6-polish |
| 7 | CI/CD & Publishing | complete | 6 | phases/phase-7-cicd-publishing.md | phase/7-cicd-publishing |
| 8 | Human-Readable Output | complete | 7 | phases/phase-8-human-output.md | phase/8-human-output |
| 9 | Config & Formatting | complete | 8 | phases/phase-9-config-formatting.md | phase/9-config-formatting |
| 10 | Auto-VIN on Login | complete | 8 | phases/phase-10-auto-vin.md | phase/10-auto-vin |
| 11 | Trips Improvements | complete | 9 | phases/phase-11-trips-improvements.md | phase/11-trips-improvements |
| 12 | Vehicle Info Subcommands | complete | 9 | phases/phase-12-vehicle-info.md | phase/12-vehicle-info |
| 13 | Enhanced Climate & Status | complete | 9 | phases/phase-13-climate-status.md | phase/13-climate-status |
| 14 | Remove trips summary | complete | 11 | phases/phase-14-remove-trips-summary.md | phase/14-remove-trips-summary |
| 15 | Individual Status Endpoints | complete | 14 | phases/phase-15-individual-status.md | phase/15-individual-status |
| 16 | Shell Completions | complete | 14 | phases/phase-16-shell-completions.md | phase/16-shell-completions |
| 17 | MCP Server | complete | 15 | phases/phase-17-mcp-server.md | phase/17-mcp-server |
| 18 | MCP Auto-Auth | complete | 17 | phases/phase-18-mcp-auto-auth.md | phase/18-mcp-auto-auth |
| 19 | MCPB Venv Auto-Update | complete | 18 | phases/phase-19-mcpb-auto-update.md | phase/19-mcpb-auto-update |
| 20 | MCP Optional Extras | complete | 18 | phases/phase-20-mcp-optional-extras.md | phase/20-mcp-optional-extras |
| 21 | MCPB Windows Support | complete | 19 | phases/phase-21-mcpb-windows.md | phase/21-mcpb-windows |
| 22 | Rename Package to `tyta` | complete | — | phases/phase-22-rename-to-tyta.md | phase/22-rename-to-tyta |
| 23 | Toyota API Migration (v2.0.0) | complete | — | phases/phase-23-toyota-api-migration.md | fix/toyota-api-migration |

**Status values:** `not started` | `in progress` | `awaiting review` | `complete` | `blocked`

**Phases 4 and 5 can be developed in parallel** — they share no files and both depend only on Phase 3 being complete.

**Phases 9 and 10 can be developed in parallel** — they share no files and both depend only on Phase 8 being complete.

**Phases 11, 12, and 13 can be developed in parallel** — they share no core/cli files and all depend only on Phase 9 being complete. They each touch different functions in `cli/render.py`; merge conflicts are trivial (adding new functions to a shared file).

**Phases 15 and 16 can be developed in parallel** — they share no files and both depend only on Phase 14 being complete.

**Phases 19 and 20 can be developed in parallel** — they share no files and both depend only on Phase 18 being complete. Phase 21 depends on Phase 19 (both touch `mcpb/server/main.py`).

**Phases 21 and 22 can be developed in parallel** — they touch different files (21: `mcpb/server/main.py`, manifest; 22: `pyproject.toml`, README, plan docs).

---

## Prerequisites

The following must be in place on the machine before any agent is spawned. These are human setup steps — no agent can perform them.

- [ ] `git` installed
- [ ] `gh` CLI installed and authenticated (`gh auth login`)
- [ ] `poetry` installed (`pip install poetry` or via system package manager)
- [ ] Python `>=3.10` available on `PATH`
- [ ] `pre-commit` installed (`pip install pre-commit`)
- [ ] `../pytoyoda/` directory present relative to `tyta/` — this is the API reference; agents will not proceed without it

The orchestrator should verify these before spawning Phase 1.

---

## Orchestration

This section is for the **orchestrating agent** coordinating the overall implementation. If you are an implementing or review agent, skip to Agent Workflow below.

### Agent Types and Starting Prompts

**Implementing agent** — claims and builds one specific phase. Start with:
> "You are implementing tyta. Read `.plans/master.md` and follow the Agent Workflow to claim and complete **Phase N: \<Name\>**. The project root is `tyta/`."

Always pass the explicit phase number — never ask the agent to self-select. This prevents race conditions when multiple agents are running in parallel.

**Review agent** — reviews one PR. Start with:
> "You are reviewing a tyta PR. PR number: `<N>`. Read `.plans/review.md` and complete the review."

### Orchestration Loop

Repeat until all phases are `complete`:

1. Read the Phase Status Overview table in `master.md`
2. **If any phase is `blocked`** → stop, notify the human, wait for resolution before continuing
3. **Determine what to spawn:**
   - Any phase that is `not started` with all dependencies `complete` → spawn an implementing agent with that specific phase number
   - When Phase 3 becomes `complete`: spawn implementing agents for **both Phase 4 and Phase 5 simultaneously**, each with their explicit phase number
   - When Phase 8 becomes `complete`: spawn implementing agents for **both Phase 9 and Phase 10 simultaneously**, each with their explicit phase number
   - When Phase 9 becomes `complete`: spawn implementing agents for **Phase 11, Phase 12, and Phase 13 simultaneously**, each with their explicit phase number
   - When Phase 14 becomes `complete`: spawn implementing agents for **both Phase 15 and Phase 16 simultaneously**, each with their explicit phase number
   - Any phase that is `awaiting review` → extract the PR number and spawn a review agent
   - Note: Phase 1 goes directly to `complete` (no PR, no review) — the orchestrator does not need to spawn a review agent for it
4. **Wait for each agent to finish**, then re-read `master.md` and repeat

**Extracting a PR number** for a phase in `awaiting review`:
```bash
gh pr list --head phase/<N>-<short-name> --json number --jq '.[0].number'
```
The branch name is in the Phase Status table.

### Human Touchpoints

Pause and wait for a human at:
- **Blocked phase** — stop all spawning, surface the blocker, wait for human resolution

PR merging is **automated** — after the review agent approves a PR it merges it immediately. No human intervention is required for merging.

### Recovery

If a phase is stuck (agent crashed or stopped without completing):

| Stuck state | Recovery action |
|---|---|
| `in progress`, no recent commits | Spawn a new implementing agent — it re-reads the phase plan and resumes |
| `awaiting review`, no open PR | Spawn a new implementing agent — it re-opens the PR |
| `awaiting review`, PR open | Spawn a review agent for the existing PR number |

---

## Agent Workflow

### Step 1 — Find an actionable phase

Read the Phase Status Overview table. A phase is **actionable** if:
- Its status is `not started`
- Every phase listed in its **Depends on** column has status `complete`

If no actionable phases exist → output `"No actionable phases. All phases are either in progress, blocked, or complete."` and stop.

### Step 2 — Claim the phase

Select the lowest-numbered actionable phase that is not already `in progress`. **Exceptions for explicitly parallel phases:**
- If Phase 4 is `in progress`, a second agent may claim Phase 5
- If Phase 9 is `in progress`, a second agent may claim Phase 10
- If any of Phases 11, 12, or 13 are `in progress`, other agents may claim the remaining ones
- If Phase 15 is `in progress`, a second agent may claim Phase 16

Before claiming, re-read this file to confirm no other agent has claimed it since you last read it.

Update the Phase Status Overview table:
- Set **Status** to `in progress`
- Set **Branch** to `phase/<N>-<short-name>` (e.g. `phase/3-vehicles-status`)
- Set **Plan document** to `phases/phase-<N>-<short-name>.md`

Commit this change directly to `main`. Since you will be working in a worktree, `master.md` updates must be committed from the **main project directory**, not from the worktree:

```bash
# From inside the worktree, edit and commit master.md via the main checkout:
git -C ../tyta add .plans/master.md
git -C ../tyta commit -m "chore: mark phase N as in progress"
git -C ../tyta push
```

### Step 3 — Set up the worktree and phase plan

Create a git worktree from the project root:
```bash
git worktree add ../tyta-phase-N phase/<N>-<short-name>
```

Create the phase plan at `.plans/phases/phase-<N>-<short-name>.md` using the Phase Plan Template below. Read [spec.md](spec.md) for the technical details of the phase. Read [workflow.md](workflow.md) for engineering conventions. Commit the phase plan to the phase branch.

---

**Phase 1 bootstrap exception**

Phase 1 cannot follow the standard workflow above because no git repository exists yet. Use this flow instead:

1. Work directly in the `tyta/` directory (no worktree)
2. `git init && git checkout -b main`
3. `git remote add origin https://github.com/Stopa/tyta-cli`
4. Do all Phase 1 implementation work
5. Before the first commit, create the phase plan at `.plans/phases/phase-1-foundation.md` and ensure `.plans/` will be committed
6. Commit all work to `main` directly (no separate branch, no PR)
7. `git push -u origin main`
8. Update the Phase Status Overview table: set Phase 1 to `complete`, fill in branch (`main`) and plan document
9. Commit and push: `chore: mark phase 1 as complete`

From Phase 2 onward, the standard workflow applies.

### Step 4 — Implement

Work within the phase worktree. Commit early and often. Update the phase plan as you go — record decisions, progress, and blockers.

After your first commit, push the branch and open a draft PR:
```bash
git push -u origin phase/<N>-<short-name>
gh pr create --draft --title "Phase N: <Name>" --body "Implements Phase N per .plans/spec.md"
```
Record the PR URL in the phase plan under **Links**.

Before considering a phase complete, all of the following must pass:
1. `ruff check .`
2. `ruff format --check .`
3. `pytest --cov=tyta --cov-fail-under=80`
4. `poetry build`
5. Pre-commit hooks pass on all committed files

Iterate until all checks pass. Do not proceed to step 5 with known failures.

### If blocked

If you cannot proceed due to a missing dependency, unclear spec, or external blocker:

1. Set the phase status to `blocked` in the Phase Status Overview table
2. Add a **Blockers** section to the phase plan document describing what is blocking and what is needed to unblock
3. Commit: `chore: mark phase N as blocked`
4. Stop — do not attempt to work around the blocker

A human must resolve the blocker before the phase can resume. Once resolved, set status back to `in progress` and continue.

### Step 5 — Submit for review

1. Update the phase plan: record final notes
2. Convert the PR from draft to ready for review
3. Update the Phase Status Overview table on `main`: set **Status** to `awaiting review`
4. Commit and push from the main project directory:
   ```bash
   git -C ../tyta add .plans/master.md
   git -C ../tyta commit -m "chore: mark phase N as awaiting review"
   git -C ../tyta push
   ```
5. Stop — a review agent will take it from here

### Step 6 — Address review feedback (if requested)

If the review agent requested changes:
1. The phase status will have been set back to `in progress` by the review agent
2. Re-read the review comments on the PR: `gh pr view <number> --comments`
3. Address all **issues** (must-fix items) in the phase worktree
4. Push the fixes and re-request review by commenting on the PR
5. Return to step 5 when all quality gates pass again

### After approval (review agent responsibility)

Once the PR is approved by the review agent, the review agent:
1. **Merges the PR** and deletes the branch:
   ```bash
   gh pr merge <number> --merge --delete-branch
   ```
2. **Updates `master.md`** on `main`:
   - Set **Status** to `complete`
   - Commit directly to `main`:
     ```bash
     git -C ../tyta pull
     git -C ../tyta add .plans/master.md
     git -C ../tyta commit -m "chore: mark phase N as complete"
     git -C ../tyta push
     ```

---

## Phase Plan Template

```markdown
# Phase N: <Name> — Implementation Plan

## Status
in progress | awaiting review | complete | blocked

## Overview
What this phase covers and why it exists.

## Dependencies
- Phase N must be complete (link to its plan)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] <phase-specific criteria from spec.md>

## Task Breakdown
- [ ] Task 1
- [ ] Task 2

## Progress Notes
Running log of decisions made, approaches taken, blockers encountered.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/<N>-<short-name>
- PR: (add when opened)
```
