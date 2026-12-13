# Agent Instructions

## Project structure

1. `README.md`: repository entry point.
2. `overview.md`: current project statement, problem, scope, structure, and status.
3. `roadmap.md`: agreed milestones and progress; no milestones are agreed yet.
4. `open-issues.md`: unresolved issues only, with stable `Q<n>` identifiers.
5. `inputs/`: original input artifacts, preserved unchanged after capture.
6. `decisions/`: immutable records of explicitly accepted decisions.
7. `tasks/`: reviewed, decision-linked executable instructions with no open design choices.

## Working with the project

The project is named **Integrations**. Use integration as the primary term for
an agent-facing blueprint. Both the local directory and GitHub repository are
named `integrations`; origin is `git@github.com:thinkforward-ai/integrations.git`.

1. Read the overview and relevant issues, decisions, and tasks before making changes.
2. Keep provisional ideas distinct from accepted decisions. Do not infer approval.
3. Keep the overview current when the project's understanding changes. In
   `AGENTS.md`, `overview.md`, and `README.md`, state only the current state
   and definitions, never event details such as commits, pushes, task
   provenance, validation runs, or conversation recaps. Keep historical
   context in decisions and original inputs. Current status lives only in the
   overview's status section.
4. The project is AI-driven. Advance investigation and routine work without unnecessary questions, but obtain stakeholder approval for design decisions. The integrations are hello-world, the pilot, and say; other Whisper models are on hold. Q1's design and exact skill wording are approved in `decisions/20261018-2243-skill-led-integration-design.md`. The say design is in `decisions/20261018-2322-say-integration.md`. Guided installation until the integration works is in `decisions/20261019-0014-guided-installation-until-working.md`. Agent Hub's installer adds a marked bootstrap hook to `~/.bashrc` per `decisions/20261019-0034-bootstrap-hook-in-bashrc.md`; no other startup-file edits are allowed. Both integrations are installed in the local Agent Hub home, and the user confirmed both work.
5. Keep credentials, tokens, and private configuration values out of the repository.
6. Follow the per-tool-skill and Agent Hub ownership requirements in `overview.md`.
   Each tool skill must declare a dependency array. There is no shell-only
   restriction; see `decisions/20261018-2159-dependencies-and-language-choice.md`,
   which supersedes the earlier language restriction without changing ownership.
7. Before an integration installation changes anything, describe the plan,
   highlight major or critical security risks, then ask `Allow` / `Reject`.
   Proceed only after explicit `Allow`; rejection or cancellation makes no
   installation changes. See `decisions/20261018-2204-installation-approval-gate.md`.
8. Keep shared approval rules in the installation skill, not repeated in tool
   skills. Declare all tool resources in metadata. Guide the user step by
   step until the integration works; agents run verification, and user-run
   steps are the fallback and enable use outside the agent. Describe
   project capabilities as mapped onto integrations.
9. Follow the accepted design in
   `decisions/20261018-2243-skill-led-integration-design.md` where it supersedes
   earlier proposals: sourceable bootstrap bundled with the shared skill,
   generated local shell aliases, preserved resource-relative paths, no alias
   helper, no redundant bin commands, and no maintained installed-tool inventory.
   Design approval does not authorize implementation, installation, or external
   sharing. Create executable task records only after review.

## Cross-platform and cross-harness changes

1. Implement every change for all supported operating systems (Linux, macOS,
   and Windows) and all supported agent harnesses (Factory Droid, Devin CLI,
   and Claude Code). Recording a gap is not a substitute for doing the work.
2. Each OS and harness has a validation role in the overview roster. Delegate
   the adaptation and validation for an environment to its role holder, for
   example a subagent acting as that role. Each role must confirm with live
   evidence that the change works there.
3. Each proposal and task carries a verdict from every role: no concern,
   condition, objection, or not applicable with its reason. A task closes
   only with evidence from each role. Where a role has no holder or cannot
   reach its environment, the work stays open as that owner's TODO and the
   change is not reported as supported there.
4. When a new OS or harness becomes supported, add its validation role first.
