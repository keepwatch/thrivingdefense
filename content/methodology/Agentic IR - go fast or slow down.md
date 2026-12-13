---
tags:
  - author/Jordan_Anderson
  - type/article
title: Agentic IR - go fast or slow down
description: Buy incident response time with targeted containment and rate limits as AI-assisted attacks speed up
aliases:
created: 2026-12-08
draft: false
promoted: false
---
AI models with strong cybersecurity capabilities and agentic offensive frameworks (AOFs) can already outpace traditional human-led incident response. My former coworker [[Gary Portnoy|Gary]] shared a [Sygnia case study](https://www.sygnia.co/blog/inside-an-ai-assisted-cloud-attack/) that captures the problem (emphasis mine):

>Traditional incident response often relies on the assumption that attacker progression will generate enough observable signals for defenders to investigate and contain activity **before** access materially expands across the environment. The observed attack pattern challenged this assumption.

This means there are two options available for defenders: move faster or slow the attacker down.
## Respond faster

"Attackers are using AI, so defenders must as well to keep up" - this is the intuitive platitude, but attackers and defenders are playing different games. Attackers can be single-minded on their mission. They don't have to worry about keeping services online, adding CPU load when they deploy agents, or getting approval from the right business or control owner before they use a network link. They can do anything they want as long as they achieve their objective before they're evicted. If attackers move much faster than defenders, they can be noisy and still win.[^3]

Defenders have to stop the attacker and keep the business running. Imagine if the defender of a medieval castle burned all the surrounding crops as soon as they saw a plume of dust on the horizon. This is a great strategy to deny the attackers food during a protracted siege, but if the dust came from a friendly caravan, it's a great way to kill many peasants during the upcoming winter. The same trade-off applies when we isolate a service from the network or disable a service account. Defenders have blunt tools to contain attacker activity, and those tools inflict a lot of "collateral damage". As a result:

> Today's defenders (using blunt containment tools) must have a [[false positives and false negatives occur on a continuum|high, defensible degree of certainty]] that they face an imminent threat before containing a **production** host or account[^1].

### Can AI help with the accelerated acquisition of certainty?

Yes, but I don't think speeding up that process alone will solve the problem. Per Anton Chuvakin's excellent ["stop building a 2003 SOC with AI" series](https://medium.com/anton-on-security/stop-building-a-2003-soc-with-ai-local-context-failure-modes-and-your-path-part-3-bd6e7e7e8751), there's low-hanging fruit that looks very similar to what was promised during the security orchestration, automation, and response (SOAR) boom:

- Automated enrichment, correlation, and risk scoring
- Predefined playbook execution
- Targeted, easily reversible containment actions (this host, this user, this IP)

For many companies, SOAR never delivered on the promise of automated IR. What could an AI-enabled SOC do differently? AI could help analysts connect evidence faster. Eventually, it might help the SOC reach enough confidence to contain an incident automatically. I'm skeptical that today's models and, more importantly, the harnesses around them are ready to make production containment decisions on their own. See [[Outsource cognition wisely]].

## Slow the attacker down

What if we could give responders more time by slowing the attacker down?

### Deception and tarpits

A canary can alert the SOC the moment an attacker touches a decoy. The attacker may already be on to the next system by the time responders can investigate and act. To buy them time, the deception needs to slow the attacker down too.

[Scott Ponte](https://lnkd.in/p/gsBtevBM) has suggested adding tarpits to deception. Tarpits are an old idea. Here, the goal is to keep an attacking agent occupied with work that goes nowhere while the SOC investigates the canary alert and decides how to contain the activity.

Deploying, configuring, and maintaining deception takes time, and if it works, attackers may start trying harder to evade it. But any case where we can [[systematically disrupt attacker behavior|force the attacker to change their behavior]] is a good start.

- Tracebit has a [context-bomb approach](https://agentic.tracebit.com/factory/) that fills the AI's context with useless information and wastes tokens on pointless (but seemingly promising) tasks. This disrupts the AI's ability to "reason" (context management is a major outstanding challenge for LLMs) and slows the task.
- In *Co-Intelligence* (p. 76), [[Ethan Mollick]] weighs three things when deciding whether to delegate work to AI: "how long the task would take you [without AI], how likely the AI is to succeed, and how long it takes to evaluate what the AI produces." He expands on the same idea in [*Management as AI superpower*](https://www.oneusefulthing.org/p/management-as-ai-superpower). I wonder if there's a tarpit approach that can target the human attacker too, like providing a substantial cache of data that takes time to validate. We have a lot of information now about what attackers want (API keys to Bedrock models, extracting secrets/signing keys, stealing crypto, deploying malware to maintain access)[^6]. What if we could fool the agent into believing it had achieved that goal (so it stops the agent loop), leaving a human operator to spend time checking the result? More brainstorming required here!

### More precise response tooling

I mentioned earlier that the response tools available to the SOC are largely blunt instruments, like isolating a server from the network (so it can no longer talk to any of its peers) or disabling a user or service account. If we were going to design a response scalpel, what could it look like?

#### Temporary restrictions at chokepoints

Sygnia's [case study](https://www.sygnia.co/blog/inside-an-ai-assisted-cloud-attack/) recommends broad containment during an active incident. In effect, you're preparing ways to close off several key chokepoints quickly once you know you're under attack. Their recommendations cover places we often overlook in incident response:

- Identity (beyond "disabling a human account")
- Cloud control planes
- Source control
- CI/CD

As SpecterOps [expands its BloodHound OpenGraph integrations](https://specterops.io/bloodhound-integrations/), it's surfacing more of these paths. In general, the BloodHound OpenGraph data is still hard for defenders to use, short of closing high-risk paths one by one. For paths the business still needs or can't remediate quickly, I'd add a drawbridge the SOC can raise while it's still determining whether there's an attack. A temporary, narrowly scoped restriction can slow the attacker while the SOC gathers enough evidence to decide whether broader containment is warranted.

Say an integration publishes data once a week, but its connection also bridges two environments and creates a lateral movement risk. If the SOC sees suspicious activity in the source environment, it could raise the drawbridge by pausing the integration. That could delay the weekly publish if the pause overlaps with it. Responders would need advance approval and a plan to notify affected teams when they pause the connection. There's potential for AI-driven or preemptive containment in these areas as well.

Sygnia suggests several controls worth preparing in advance:

- Allow workloads, servers, and cloud resources to reach only approved internet destinations.
- Limit cloud management access to trusted corporate locations using IP allowlists.
- Apply IP restrictions to source code repositories and development platforms.
- Pause production deployments during active containment. How would we handle an urgent fix during the pause?
- Limit repository access to essential personnel. In an organization with broader access, this could be a temporary restriction.

Where enterprise-wide controls aren't feasible, temporary restrictions can give the SOC time to finish investigating before escalating containment.

### Rate limiting

Agentic AI-empowered attacks can go much faster than the pace we expected from human attackers. Remember, in the old world, after malware was running on our systems, we expected our human opponents to put their "hands on [the] keyboard" and take control - that was the scary part of the attack. The Sygnia article (and many subsequent AOF posts) shows us what AI can do instead:

- "the actor executed several hundred unique SQL queries across dozens of databases, rapidly enumerating schemas and identifying relevant data"
- "In a single observed second, four access keys from four different accounts were used from the same source"
- "What stood out was not that each technique was novel, but that so many were attempted quickly and repeatedly across newly discovered surfaces"

In many cases, we've built systems with the expectation that people would use them at human speed. Rate limiting has been a tool to preserve operational capacity. Can we build rate limits (enterprise-wide or automatically enabled) into key systems to slow down attackers?

We often think of rate limiting at the network edge, in web application firewalls and load balancers. We also need to consider where it can slow attacks inside the perimeter.
#### Rate limiting inside our networks

Identity systems come to mind as a key target - why should we let attackers quickly acquire large amounts of data (repeatedly, even) from LDAP or AD? Sure, [[attackers abuse legitimate capabilities|some applications and accounts legitimately need this]], but we could baseline those requests. On a related note, I have investigated "high-volume recon attacks" on domain controllers that turned out to be a legitimate but buggy application bombarding a domain controller with LDAP queries. Rate limiting could preserve operational capacity there. Another example is the November 13, 2026 FAA outage, when a flood of messages after a router installation disrupted communications and radar at 17 of 22 regional air traffic control centers.[^4] Rate limits could therefore be useful even across a clustered set of devices.

To find where rate limits might help, we can look at where attackers gather information, collect data, or move it out of the environment. Here are some techniques from the Discovery, Collection, and Exfiltration tactics in MITRE ATT&CK®:

- Discovery
	- T1087.002 — Account Discovery: Domain Account
	- T1087.004 — Account Discovery: Cloud Account
	- T1069.002 — Permission Groups Discovery: Domain Groups
	- T1135 — Network Share Discovery
	- T1046 — Network Service Discovery
	- T1615 — Group Policy Discovery
- Collection
	- T1039 — Data from Network Shared Drive
	- T1213.001 — Data from Information Repositories: Confluence
	- T1213.002 — Data from Information Repositories: SharePoint
	- T1530 — Data from Cloud Storage
	- T1114.002 — Email Collection: Remote Email Collection
- Exfiltration
	- T1567.002 — Exfiltration Over Web Service: Exfiltration to Cloud Storage
	- T1048.003 — Exfiltration Over Alternative Protocol: Exfiltration Over Unencrypted Non-C2 Protocol (e.g., DNS tunneling)

So here are some places where we would want to consider rate-limiting (all of these are rates, that means a certain frequency in a certain time period):
- Local file read rates
- SMB/NAS download rate per user
- SMB/NAS directories accessed per user
- Git repos cloned per user
- Attribute or object read rates in Active Directory (for example, over LDAP) or Entra ID[^5]
- DNS queries per source (I've seen legitimate DNS tunneling that needed an exception)
- Unique destination IPs contacted per host, including servers
- Number of emails downloaded from Exchange per user
- Percentage of a user's mailbox downloaded per measurement window
- SharePoint sites accessed per user
- Data volume uploaded per user
- Email attachment volume sent per user

Remember that rate-limiting is a disruptive but not breaking change, depending on how it's implemented. It can respond to requests with a specific error ("rate limit exceeded", which is a breaking change) or throttle the response (instead of returning 20 elements per "page", return 2 (or take longer to return each page)). I'm most interested in slowing responses because it gives defenders time to investigate suspicious activity before the attacker sees an error. Some legitimate applications make queries at a high rate, such as a mailbox migration tool downloading email. We could throttle the requests while we investigate and lift the limit once we understand what's happening, potentially before the business user notices the slowdown.

As a detection engineer, writing out these cases made me think, "There are some great [[Turning the TIDE with Test-Initiated Detection Engineering|detection ideas]] in here." The same activity rates can trigger alerts and give us a way to slow suspicious activity while we investigate. If the only containment tool we have is "shut down the entire account", SOCs may struggle to [[Scoping incident response with questions|gather enough evidence]] and get approval in time to contain the attack.

## Conclusion

Attackers are speeding up. We can speed up triage and build containment controls that buy us time when we're still figuring out what happened.

[^1]: Some organizations take a "contain-first" approach for end-user devices, containing while they investigate. The risk of doing that for end-user compute is generally lower than doing it for production workflows.

[^3]: Subsequent reporting on AOFs made the concern more concrete.

[^4]: FAA Administrator Bryan Bedford discussed the outage at the [December 1, 2026 House aviation subcommittee hearing](https://transportation.house.gov/calendar/eventsingle.aspx?EventID=410356). The [Associated Press's account of the hearing](https://apnews.com/article/f2aaaa3cde2fe6af57298ee59b9bd686) reports the 17 affected centers.

[^5]: Active Directory's [LDAP query policies](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-adts/3f0137a1-63df-400c-bf97-e1040f055a99) document server-side limits on operations and results. The per-identity read rates I'm proposing here are a separate control.

[^6]: Reports published from October through December 2026 documented several operator goals. Okta Threat Intelligence's *Analyzing how attackers use agentic offensive frameworks* (December 1) described objectives including unauthorized file or data access, persistent access, cryptocurrency theft, and gift-card fraud. Sophos Counter Threat Unit's *Access granted: Backstage at an ARTEX financial campaign* (December 2) documented instructions for broad service discovery and vulnerability assessment. Check Point Research's *Hacking on Autopilot: Inside ARTEX Cybercrime Campaigns* (November 5) described objectives including theft of iOS code-signing materials and cryptocurrency, and Truesec discussed the campaign in *ARTEX and the Attacks That Never Take a Weekend Off* (November 27). Those examples describe tasks operators assigned. In a separate case, Snorre Fagerland's *Inside Cairn: Open Windows into Massive AI-Driven Cyber Operations* (October 19) documented a panel that reported a successful compromise of a retail site.
