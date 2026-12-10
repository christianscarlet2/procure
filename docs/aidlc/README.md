# AI-DLC context documents

This folder is the persistent context for Procure under the [AI-Driven Development Lifecycle](https://aws.amazon.com/blogs/devops/ai-driven-development-life-cycle/). AI models do not remember yesterday's session, so every plan, answer and decision lives here, beside the code. Humans read it to understand why the system is shaped the way it is; AI agents read it before they touch anything.

| Path | What it holds |
|---|---|
| [aidlc-state.md](aidlc-state.md) | Where the project is: phases, units, bolts, what is next |
| [audit.md](audit.md) | Every human gate in order: what the AI proposed, what was decided |
| [inception/](inception/) | Intent, requirements and stories, Mob Elaboration questions, units of work, risks |
| [construction/](construction/) | Per-unit domain models and logical designs, the bolt log |
| [operations/](operations/) | Deployment, SLOs, runbooks, incident reviews |
| [decisions/](decisions/) | 15 ADRs (9 overrode the AI), index and template |
| [steering/aidlc-rules.md](steering/aidlc-rules.md) | Rules any AI coding agent must follow in this repo |

## The three phases, as run here

1. **Inception (Day 1-2):** the AI turned one sentence of intent into stories, 23 questions, six units of work and a risk register. Mob Elaboration with the product owner answered and pruned them.
2. **Construction (Day 3-9):** each unit went domain model → logical design → code → tests in bolts of 5-10 hours. Mob Construction gates chose between the AI's options.
3. **Operations (Day 10-12):** Terraform for ECS, the release procedure, SLOs, and a staging incident scenario turned into permanent CI guardrails. The AWS design has not been applied; a single-server public demo runs at https://procure.scarletbeast.com.
