---
tags:
  - author/Jordan_Anderson
  - type/article
title: TRR Incognita
aliases:
description: An AI-assisted workflow for writing validated TRRs across products, starting with ServiceNow
created: 2026-12-29
draft: false
promoted: false
---
A few months ago, I wrote [[Writing TRRs for TSI]], talking about how an awesome Red Team writeup on ServiceNow could be turned into comprehensive defensive research in the form of TRRs. My post walked through the difference between a red team report and TRRs, and as I've started actually writing those same TRRs, I realized that [[When it Snows it Pours - Anatomy of a ServiceNow Red Team|MDSec's reporting]] had another significant gap for defenders. MDSec talked about how to use ServiceNow as a means to an end - gaining access to a hardened environment from a SaaS compromise (without deploying any malware on endpoints). But why else might an attacker want to target ServiceNow? From our [[Trusted Service Infrastructure (TSI)]] research, we know that ServiceNow spans the core Digital Process Management (DPM) category (including low-code apps, SOAR, and AI agent orchestration) as well as several adjacent systems that aren't strictly TSI control planes but are still high-value attacker targets (tracked as honorable mentions on our TSI page): information repositories, ticketing, CMDBs (an edge case), GRC/audit, and procurement. Before we can build a clear understanding of which techniques warrant comprehensive coverage [[MITRE ATT&CK® is not flat|for a given platform]], we must understand what an attacker would want to do if they encounter ServiceNow in an environment. What goals can it help the attacker serve?

Accounting for this is one of the changes that I implemented in a new approach to writing [[Technique Research Report (TRR)|TRRs]]: the ==[TRR Incognita](https://github.com/keepwatch/trr-incognita)== "harness"[^1]. Given that there's a lot of unexplored territory that we should "map" with TRRs, this is an opinionated proposal on how to conduct that mapping. Inspired by [[Andrew VanVleet|Andrew]] & [John McGuinness](https://www.linkedin.com/in/john-mcguinness89/)'s [ai-assist repo](https://github.com/vanvleeta/ai-assist), and [[Jason Vasquez]]'s [det-eng repo](https://github.com/vasquja/det-eng), this product makes a few other changes:

- As mentioned above, helps theorize attack paths against a product/platform - a combination of likely attacker goals, starting positions, and the necessary techniques they would take to go from start to finish (these techniques are where we should build our first TRRs)
- Builds and executes Atomic Red Team tests to validate theorized [[Defining procedure|procedures]] directly (this works best against SaaS software products where you can request a developer instance)
- Centralizes platform-wide information (like defensive recommendations about key telemetry), so if they change, they don't need to be updated across dozens of TRR documents

I've been using this new framework in Google Antigravity[^2], using Neon High for most of the work. It's shockingly token-efficient on my $20/month plan; I wrote 10+ TRRs and other work on a week's worth of quota. It also produces content that requires few factual corrections, but more importantly, that doesn't read like AI slop (I was unable to stomach the written content produced by other model providers). 

## TRR Incognita 1.0

I'm proud of what I have in place today:

- General threat model for ServiceNow (including what attackers are likely trying to do and what can be done to detect/prevent it)
- General defensive recommendations, including features to restrict or disable and logs to collect
- 2 TRRs for ServiceNow, covering 23 unique procedures, with 28 tests and 16 Sigma rules
- And of course, the TRR Incognita "harness", which produces surprisingly effective TRR output (and a way to push files to the upstream [TIRED Labs techniques repo](https://github.com/tired-labs/techniques))

There's plenty more to be done. My SNOW tests only ran on SNOW Brazil; I need to rerun them and document differences on SNOW Australia (the previous version). I'm newly inspired to build TRRs for other DPM and information repository products (since looking at SNOW has given me some mental context for attacker capabilities in that product class, as well as ideas on how to hunt for them). And we still need to get these TRRs into the upstream library (reviews of newly produced content still require effort, though far less than the original research).

## Takeaways

So what does this mean for you?

- If you use ServiceNow, read [ServiceNow platform overview](https://github.com/keepwatch/trr-incognita/blob/main/docs/platforms/servicenow.md) and [defensive recommendations](https://github.com/keepwatch/trr-incognita/blob/main/controls/servicenow/DEFENSIVE_RECOMMENDATIONS.md). Run the Atomic Red Team tests[^3]. Ingest the logs and deploy the Sigma rules (you'll have to do some filtering). Focus on the techniques that work in your environment (some tests will fail).
	- I'm working on a platform-specific attack map ([here's an example for Confluence](https://keepwatch.github.io/trr-incognita/platforms/confluence-attack-graph.html)) that could allow you to limit the technique coverage to the scenarios you're specifically worried about (given the known objectives of the threat actors targeting you)
- If you're a detection engineer, try writing a TRR with [TRR Incognita](https://github.com/keepwatch/trr-incognita). If you're looking for a starting place, I'm creating a [TRR backlog](https://github.com/keepwatch/trr-incognita/blob/main/research/README.md) that I'm working to burn down, and I could desperately use your help!
- If you're a junior detection engineer, do the same as above, but far more carefully. Be aware of [[Outsource cognition wisely|cognitive surrender]], where your brain will attempt to [[Clarity is not enough|convince you that this well-written document is therefore correct]], even if you don't completely understand it. Do not be deceived - if you don't understand something, ask the AI to explain it to you until you understand. (Antigravity has a cool feature where you can add a comment to a line of a Markdown document to make it easier to pinpoint your questions to specific claims[^4]). 

[^1]: I am ashamed to call this a harness, but I think it fits the technical definition. If someone has a better name for it, please tell me!

[^2]: Protip: Google Antigravity is not the same as Google Antigravity IDE (the latter is more like VS Code + Antigravity). I've been using the first one and finding it more than sufficient for my TRR-writing needs.

[^3]: The Atomic Red Team-compatible tests live under [`atomics/`](https://github.com/keepwatch/trr-incognita/tree/main/atomics) in the `trr-incognita` repo (organized by ATT&CK technique ID, with `supported_platforms: [saas]` and `bash`/`curl` executors). Run them only against an authorized non-production instance such as a ServiceNow Personal Developer Instance: create one admin account, an `x-sn-apikey` Inbound Authentication Profile, and a REST API Access Policy on the Table API; save `SNOW_INSTANCE_URL` and `SNOW_ADMIN_API_KEY` in the gitignored `env/snow.env`; and run `python3 tools/snow_bootstrap.py --setup` (use `--teardown` afterward to clean up created records). Then execute the test commands from the technique YAML (exporting `SNOW_API_KEY` for REST tests or `SNOW_COOKIE` for legacy `*.do`/SOAP tests) and note the UTC start/end timestamps so you can pull matching entries from `syslog_transaction`, `sysevent`, `kb_use`, `sys_export_history`, and `syslog`. See [`docs/platforms/servicenow.md`](https://github.com/keepwatch/trr-incognita/blob/main/docs/platforms/servicenow.md#atomic-red-team-authoring-conventions-for-servicenow) for full conventions.

[^4]: ![[antigravity-comment.png]]
