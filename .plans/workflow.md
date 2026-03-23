# mytoyota-cli — Development Workflow

## Repository Setup

- GitHub remote: `https://github.com/Stopa/mytoyota-cli` (already created)
- `main` is the stable branch — only receives merges from completed, tested phase branches
- All development happens in **separate git worktrees on separate branches**, one per phase

---

## Branching & Worktree Strategy

Each phase maps to one branch and one worktree:

```bash
git worktree add ../mytoyota-cli-phase-1 phase/1-foundation
git worktree add ../mytoyota-cli-phase-2 phase/2-http-client
# etc.
```

**Branch naming:**
- Phases: `phase/<number>-<short-description>`
- Bug fixes: `fix/<short-description>`

Phases 4 and 5 may be developed in parallel in separate worktrees — they share no files and both depend only on Phase 3.

---

## Commit Convention

Use **Conventional Commits**:

```
feat: add toyota auth login command
fix: handle expired refresh token gracefully
chore: add ruff pre-commit hook
test: add VIN resolution order tests
docs: update command reference in README
```

Commit early and often — every independently working piece should be its own commit. These checkpoints make rollback easy during development.

---

## Pre-Commit Hooks

`.pre-commit-config.yaml` is set up in Phase 1 and active from the first commit onward. Two hooks run on every commit:

| Hook | Purpose |
|---|---|
| `ruff` | Lint and format |
| `codespell` | Spell checking |

All hooks must pass before a commit is accepted. **Never bypass hooks with `--no-verify`.**

---

## Quality Gate

All five checks must pass before merging any phase branch to `main`:

1. `ruff check .` — no lint errors
2. `ruff format --check .` — no formatting violations
3. `pytest --cov=mytoyota --cov-fail-under=80` — all tests passing, ≥80% coverage
4. `poetry build` — package builds without errors
5. Pre-commit hooks pass on all committed files

Iterate on failures until all checks pass. Do not merge with known failures.

---

## PR & Merge Strategy

- Open a PR for each phase branch when development is complete and all quality gates pass
- Use **regular merges** (not squash) to preserve the checkpoint commit history on `main`
- CI (`ci.yml`) must be green before merging
- Push and open a draft PR at the end of your first working session; convert to ready when all quality gates pass
- Coordinate with `master.md` status updates: mark `in progress` before starting, `complete` after merging

---

## Testing Strategy

Tests mock at the **HTTP boundary** using `respx` (httpx request mocking). The test suite focuses on:

- Auth flow steps and token persistence
- Token resolution order (all four paths)
- `ToyotaClient` header generation and request construction
- VIN resolution order (all four paths)
- Output envelope correctness for each command
- Error handling and exit codes
- Auth file / config file path precedence
- `--debug` flag behavior

Each phase's tests live in `tests/test_<module>.py`. A shared `conftest.py` provides fixtures for common setup (mock token file, mock config file, mock HTTP responses).

---

## CI/CD

### `ci.yml` — triggered on every PR and push to `main`

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - run: pip install poetry
      - run: poetry install --with dev
      - run: ruff check .
      - run: ruff format --check .
      - run: pytest --cov=mytoyota --cov-fail-under=80
```

### `publish.yml` — triggered on GitHub Release creation

```yaml
name: Publish
on:
  release:
    types: [published]

permissions:
  id-token: write   # Required for OIDC Trusted Publishing

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install poetry
      - run: poetry install --with dev
      - run: pytest          # Never publish broken code
      - run: poetry build
      - uses: pypa/gh-action-pypi-publish@release/v1
        # Reads from dist/, handles OIDC handshake automatically
```

---

## Packaging & Distribution

- Managed with **Poetry**
- Primary install method: **pipx** (`pipx install mytoyota-cli`)
- Development install: `pipx install --editable .`
- Entry point in `pyproject.toml`:
  ```toml
  [project.scripts]
  toyota = "mytoyota.cli.main:app"
  ```
- Python: `>=3.10,<4.0`

---

## Release Flow

1. Ensure `main` is green (CI passing)
2. `poetry version patch|minor|major` — bump version
3. Commit: `chore: bump version to x.y.z`
4. Push to `main`
5. Create a GitHub Release with tag `vx.y.z` (e.g., `v0.1.0`); write release notes summarising what changed — GitHub Releases serve as the changelog
6. `publish.yml` triggers automatically and publishes to PyPI

**Trusted Publishing setup (one-time manual steps, done before first release):**
1. Create PyPI account and enable 2FA
2. Reserve the `mytoyota-cli` package name on PyPI (publish a `0.0.1` placeholder if needed)
3. On PyPI: package → Publishing → Add trusted publisher → enter GitHub org/repo and workflow filename (`publish.yml`)

PyPI version is tied to GitHub Releases, giving a clear changelog and download history in one place.

---

## Future: MCP Server

`core/` is intentionally decoupled from `cli/` so that a future `mytoyota/mcp/` module can expose the same operations as MCP tools without duplicating business logic. No action required now — just avoid putting CLI-specific concerns in `core/`.
