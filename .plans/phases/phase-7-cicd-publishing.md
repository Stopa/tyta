# Phase 7: CI/CD & Publishing — Implementation Plan

## Status
in progress

## Overview
Adds GitHub Actions workflows for continuous integration and PyPI publishing.
CI runs on every PR and push to main, testing against Python 3.10, 3.11, and 3.12.
Publishing triggers on GitHub Release creation using OIDC Trusted Publishing to PyPI.

## Dependencies
- Phase 6 must be complete: phases/phase-6-polish.md

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `.github/workflows/ci.yml` exists and matches the spec in workflow.md
- [ ] `.github/workflows/publish.yml` exists and matches the spec in workflow.md
- [ ] PyPI Trusted Publishing setup steps are documented in this plan
- [ ] CI passes on a test PR

## Task Breakdown
- [x] Create `.github/workflows/ci.yml` — lint + test matrix (Python 3.10, 3.11, 3.12)
- [x] Create `.github/workflows/publish.yml` — test + build + PyPI publish on GitHub Release
- [x] Create phase plan document
- [ ] Run all quality gates locally
- [ ] Push branch and open draft PR
- [ ] Mark PR ready for review

## PyPI Trusted Publishing Setup (manual one-time steps)
These steps must be completed by a human before the first release:

1. Create a PyPI account at https://pypi.org and enable 2FA
2. Reserve the `mytoyota-cli` package name on PyPI (publish a `0.0.1` placeholder if needed)
3. On PyPI: navigate to the `mytoyota-cli` package → Publishing → Add trusted publisher
   - Provider: GitHub Actions
   - GitHub org/user: `Stopa`
   - Repository: `mytoyota-cli`
   - Workflow filename: `publish.yml`
   - Environment name: (leave blank)
4. The `publish.yml` workflow will then be able to publish to PyPI without storing any API tokens

## Progress Notes
- Created both workflow files matching the exact YAML from workflow.md
- No secrets or stored credentials needed — OIDC Trusted Publishing handles auth automatically

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/7-cicd-publishing
- PR: (add when opened)
