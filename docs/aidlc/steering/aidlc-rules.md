# AI-DLC rules for AI agents working in this repository

These rules apply to any coding agent (Claude Code, Amazon Q Developer, Kiro, Cursor or others). The human is the decision maker; the agent produces.

## Before doing anything
1. Read `docs/aidlc/aidlc-state.md`, then `docs/aidlc/audit.md`, then the decision log in `docs/aidlc/decisions/`.
2. Classify the request: **bug fix**, **change within a unit**, **new unit**, or **cross-cutting change**. Scale the process to it (below).

## Adaptive depth
| Request | Required steps |
|---|---|
| Bug fix | Reproduce with a failing test, fix, run the suite, show the diff. |
| Change within a unit | Short plan, clarifying questions if any, wait for approval, implement in one bolt, update the unit's logical design. |
| New unit | Full Inception: stories, questions, risks, domain model, logical design. Gate on approval at each step. |
| Cross-cutting or one-way door | Propose options with trade-offs, recommend one, **stop**. Write an ADR only after the human decides. |

## Always
- Ask before assuming. Put questions in a numbered list the human can answer inline.
- Never reverse an accepted ADR. Propose a superseding ADR instead.
- Record every gate in `docs/aidlc/audit.md` and update `aidlc-state.md`.
- Keep the invariants: the database enforces constraints; every read goes through `visible_to()`; state changes go through `services.py` under a row lock and write the outbox in the same transaction; list endpoints have a query-count test.
- Migrations are expand-only in the release that adds them.

## Never
- Call a third-party API inside a request transaction.
- Store a secret, token or password in clear, or log one.
- Add soft delete, JWT browser auth, or a new service/process type without an ADR.
