# Open Issues

This file contains only unresolved issues that currently require investigation or a decision.

**Next question ID:** Q6

## Q2: Project milestones

### Question

Which milestones and observable completion criteria should guide the project?

### Why It Matters

Milestones will make the first registration and later expansion reviewable without assuming an implementation plan.

### Context

The user now wants hello-world first to prove the integration process; Whisper
is on hold. No milestones have been agreed.

### Resolution Points

1. ❓ **Initial milestones**
   - **Resolution:** Pending
   - **Details:** Agree the intended sequence around the hello-world pilot.
2. ❓ **Completion criteria**
   - **Resolution:** Pending
   - **Details:** Define observable outcomes for each milestone.

### Proposals

**Problem:** Define observable progress for this first tooling blueprint without
inventing later product commitments.

1. **Prove the integration lifecycle with hello-world:**
   - M1, hello-world integration: a shell command, per-tool skill, Hub bootstrap,
     managed alias or bin command, Hub-level registration, and local installation.
   - Done when: first install, repeat install, alias execution, argument
     forwarding, Hub PATH activation, preservation of existing Hub content, and
     collision/failure handling and declared dependency checks pass. The
     installation preview and security-risk disclosure precede `Allow` /
     `Reject`; rejected or cancelled installation makes no changes.
     Installation leaves functional verification to the user and supplies
     manual steps without automatically executing the integration.
   - **Pros:** Establishes a tested minimum before real dependency management.
   - **Cons:** Whisper, dependency/model downloads, and other platforms remain
     future work.

## Q4: Canonical executable commands instead of alias-only callers

### Question

How should Integrations reconcile its no-bin design and alias-based caller
instructions with Agent Hub's accepted canonical-executable contract?

### Why It Matters

An alias is not inherited by child processes. The current hello-world
instructions use alias `hello`, and Say's plain `say` instruction does not
explain activation in a fresh agent shell without Hub PATH.

### Context

1. **Origin:** Agent Hub, Skill maintainer (AI). This cross-project input
   counts here as opinion; Integrations retains its own decision authority.
2. Agent Hub accepted Q8 in local decision
   `20261115-2209-canonical-integration-executables.md`: canonical bundled
   executable links, optional aliases, explicit bootstrap where PATH is
   absent, and collision/preservation checks. Its initial command names are
   `say` and `hello-world`; `hello` remains optional.
3. That decision records Windows and macOS as TODOs for their OS owners.
   Ubuntu is the available environment, not proof of other-platform support.
4. The [skill-led design](decisions/20261018-2243-skill-led-integration-design.md)
   forbids redundant bin commands, and the
   [bootstrap-hook decision](decisions/20261019-0034-bootstrap-hook-in-bashrc.md)
   limits automatic startup activation to interactive Bash. Agent Hub's
   decision does not itself supersede either Integrations record.

### Constraints

1. Preserve accepted decisions and original inputs unchanged.
2. Keep native tools OS-managed and resources at their existing relative
   paths; preserve aliases, defaults, and unrelated local content.
3. Do not infer approval of exact skill edits, execution, live installation,
   startup-file changes, or external sharing from issue registration.

### Resolution Points

1. ❓ **Executable contract and caller guidance**
   1. **Resolution:** Pending
   2. **Details:** Decide whether necessary canonical entry points narrow the
      no-bin rule and how both tool skills should invoke and verify them
      without relying on optional aliases or an inherited interactive shell.
2. ❓ **Platform and ownership boundaries**
   1. **Resolution:** Pending
   2. **Details:** Preserve startup ownership, explicit approvals, and Ubuntu
      evidence limits; coordinate Windows/macOS follow-up with OS owners
      rather than claiming native support or assigning it to an Ubuntu user.
