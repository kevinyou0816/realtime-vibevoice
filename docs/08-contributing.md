# 08. Contribution Guide

## Branch Strategy (Recommended)

- Feature: `feature/<short-name>`
- Bugfix: `fix/<short-name>`
- Docs: `docs/<short-name>`

## Commit Messages (Recommended)

- `feat: ...`
- `fix: ...`
- `docs: ...`
- `refactor: ...`

Example:

```text
docs: add development documentation index and runbook
```

## Code Change Principles

- Keep changes small and clear
- Ensure the cause and fix are evident from the code
- For high-regression areas (real-time/queue/worker), include logs or verification evidence

## PR Checklist

- [ ] Is the purpose of the change clear?
- [ ] Are run/verification steps described in the PR description?
- [ ] Is documentation up to date?
- [ ] Is debug code removed when unnecessary?
