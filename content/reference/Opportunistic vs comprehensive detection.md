---
tags:
  - author/Jordan_Anderson
  - author/AI
  - type/article
  - theme/coverage
title: Opportunistic vs comprehensive detection
description: Concise definitions and examples contrasting opportunistic (best-effort) detection with comprehensive (procedure-complete) detection.
aliases:
  - Opportunistic detection
  - Comprehensive detection
created: 2026-12-26
draft: true
promoted: false
---
A concise reference defining **opportunistic** and **comprehensive** detection, complementing the more personal discussion in [[some techniques should only be detected opportunistically]].

## Definitions

### Comprehensive detection
Coverage that attempts to detect **every known [[Defining procedure#Procedure vs Instance|procedure]]** (execution path) for a scoped technique × platform pair. Comprehensive coverage is typically reserved for narrow, high-value "chokepoint" techniques and validated with [[Technique Research Report (TRR)|TRR]]-backed tests.

Whether a technique *should* be detected comprehensively often overlaps with a separate, related principle: [[only detect techniques where intent can be identified]]. Even when intent is not obvious from telemetry alone, defenders can sometimes determine it through other methods (such as asking the user directly).

Because comprehensive detections form the core of a defensive strategy, they should be tuned cautiously to avoid false negatives (see [[Aggressively tune rules linked to yielded techniques]]).

### Opportunistic detection
Best-effort coverage that captures **known suspicious [[Defining procedure#Procedure vs Instance|instances]]** or partial signals without claiming completeness. Opportunistic detection is appropriate for [[Techniques that should always be yielded|yielded techniques]] — techniques that are too broad, too noisy, or where intent cannot be reliably determined without asking the user.

Opportunistic detections still catch real malice and belong in a detection library, but they should not be treated as the foundation of defensive coverage and can be tuned more aggressively to protect analyst time.

## Examples

### Comprehensive detection examples
- **`T1003.006 — DCSync` on Active Directory**: Narrowly scoped with a single documented procedure in a [TIRED Labs TRR](https://github.com/tired-labs/techniques/blob/main/reports/trr0011/ad/README.md), making it practical to prove coverage across the entire technique.

### Opportunistic detection examples
- **`T1059.001 — PowerShell` on Windows**: Vast, effectively unbounded set of legitimate and malicious uses; defenders can detect known suspicious instances, but cannot realistically claim complete coverage.
- **Threat intelligence indicators**: [[detections based on threat intelligence are always opportunistic|Detections based on threat intelligence]] capture previously observed activity rather than all possible paths.
- **Weak signals**: Low-confidence clues or subtle artifacts that are not decisive on their own, used in threat hunting and layered triage. See [Hunting with weak signals](https://stairwell.com/resources/hunting-with-weak-signals/) by Stairwell.

## Related content

- [[some techniques should only be detected opportunistically]]
- [[Techniques that should always be yielded]]
- [[Do not require comprehensive coverage for yielded techniques]]
- [[Aggressively tune rules linked to yielded techniques]]
- [[comprehensively detect the middle of the attack]]
