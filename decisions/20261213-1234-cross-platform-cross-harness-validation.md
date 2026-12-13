# Cross-platform and cross-harness validation

**Date:** 2026-12-13

## Problem Description

The Say input guard fix was built and tested only for Factory Droid on
Ubuntu, although integrations install through Agent Hub for Linux, macOS,
and Windows, and for Factory Droid, Devin CLI, and Claude Code. The user
instructed that every change must consider all already supported operating
systems and harnesses, introducing new roles where necessary and making them
mandatory validation in the change loop. The record filename and date use UTC.

## Decision

1. Every change is implemented for all operating systems and harnesses that Agent Hub
   supports, not only recorded as a gap. The user clarified this after a first reading that only required consideration.
2. Leave solo mode. Add the stakeholder, delegated AI Linux, Factory Droid,
   Claude Code, and Devin CLI validators, and unassigned Windows and macOS
   owners as mandatory validation roles.
3. Adaptation and validation for each environment are delegated to its role holder, for example a subagent, which confirms with live evidence that the change works there. Each proposal and task needs a verdict from every validation role. A task
   closes only with evidence per role or an explicit owner TODO for an
   unreachable environment. No support is claimed without evidence.

## Consequences

1. `AGENTS.md` and the overview carry the rule and roster.
2. An integration may still be limited to some environments, such as Say's
   Ubuntu/ALSA recording, but the limitation must be stated per role.
