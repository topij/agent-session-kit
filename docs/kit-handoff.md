# agent-session-kit — Living Plan (Handoff)

> **Forward-looking handoff (Principle #1).** Read this at the start of every session
> (`/session-start`); update it on a pull request (`/wrap-up`'s handoff test) when the
> work left something to hand over. This file — not an agent's memory, not a scratch
> note — is the single source of truth for what is in progress and next.
>
> **Why `kit-*.md` and not `handoff.md`:** `docs/handoff.md` is the *skeleton shipped to
> adopters*, rendered from `docs/templates/` by `init.sh`. If this repo pointed its own
> plan at that file, every entry here would ship into adopters' repos and the unrendered
> marker would be gone. An adopter's config uses the plain names; only the template repo
> needs this indirection.
>
> **Workstreams only.** Each open line of work keeps its own entry under
> **Workstreams** — a status line, an owner pointer and its own `▶ Next:` — until the
> operator closes it. What shipped is not restated here: merged pull requests, commits
> and tracker issues record it, and `session-start` reads them first-hand.

______________________________________________________________________

> Older session entries go to [`kit-handoff-history.md`](kit-handoff-history.md).

______________________________________________________________________

## Workstreams

### Whole-kit plan

**Status:** these standing decisions apply.

- **D2, lane merges.** Issue operator-class lanes only. The operator reads and merges
  their pull requests; no session runs the self-merge wrapper.
- **D3, LOW review findings.** A first-occurrence LOW is recorded on its pull request
  and becomes a ticket only when it recurs. On a safety-critical path it is repaired in
  its pull request or ticketed. The rule is *LOW findings: delta review or ticket* in
  [`fallback-review-panel.md`](agentic-dev-kit/fallback-review-panel.md).
- **D4, new work on the full profile.** A feature, added hardening or adopter-proofing
  needs a failure that somebody saw in a repository that runs the full profile. Without
  one, do not start or file the work: name what is missing and ask the operator.
- **D5, releases.** Annotated tags on `main`, named by date. Cut one when an adopter
  upgrade is about to run and whenever a changelog fragment marked breaking lands.

**Owner:** the operator.

▶ Next: the operator selects the next step.
