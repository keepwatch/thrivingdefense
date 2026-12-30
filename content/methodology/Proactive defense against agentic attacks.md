---
tags:
  - author/Jordan_Anderson
  - type/article
title: Proactive defense against agentic attacks
aliases:
created: 2026-12-24
description: Why shared TRRs, validation tests, and reversible containment beat speed alone against AI attackers
draft: false
promoted: false
---
Agentic Offensive Frameworks (AOFs) are triggering a paradigm shift for enterprise cybersecurity. Current frameworks (like ARTEX and Cairn) move far faster than human-led attacks, rapidly respond to newly "learned" context, execute multiple recon/attack paths simultaneously, and manage vast quantities of data unlike any human ever could. Attacks which used to be executed in weeks or days now happen in hours or minutes. And this is true of these frameworks while using current models; either future AI models will grant superior capabilities, humans will build better harnesses to leverage existing models, or both![^6] In order to respond to the threat of AOFs, defensive organizations need to rapidly improve in several areas:

A. Respond faster
B. Detect more (depth and breadth)
## The gap

### Respond faster

I address this more extensively in [[Agentic IR - go fast or slow down]], but in short, defenders can't turn all defenses over to agentic SOC products. I visited a medieval castle this summer and observed the nested ring of defensive fortifications - a wall around the city, one around the castle courtyard, and the fortified keep. However, retreating to the keep is a cure nearly as bad as the disease - everything goes into survival mode. The only food is the stored rations, the only water from wells inside the keep. No preparation for the winter is happening, no trade to improve the kingdom's prospects for next year. Only defense against an imminent enemy matters, which is why retreating into the keep is a last resort. We cannot contain and respond in error without crippling the overall health of our organization/kingdoms.

Therefore, unless we can be completely confident that our AI returns the correct decision, we risk autonomous remediation actions incorrectly crippling key parts of our business. Interestingly, most organizations weren't willing to take this risk with deterministic code[^4] providing automated response in the SOAR 1.0 era; trusting non-deterministic and therefore unpredictable code to do this now still seems hugely risky. Read [One does not simply defend agentically | National Cyber Security Centre](https://www.ncsc.gov.uk/blogs/one-does-not-simply-defend-agentically) by Dave Chismon for more thoughts on that.

I think the solution is to slow attackers down: let agentic AI execute more precise, less-disruptive, and reversible containment actions to give humans time to review. Instead of retreating into the castle every time (containing the host, disabling the account), we need dynamically-applied rate limits, deprovisioning, or other original ideas that slow attackers without completely crippling the underlying business operation.

### Detect more (depth)

AOFs cannot be detected like previous malware frameworks because they largely lack deterministic paths and the defaults that produce consistent indicators[^1]. Eyal Sela, in his `[un]prompted` presentation on "The Death of TTPs"[^3], said as much: now every attack looks like it's happening with APT-level skills. AOFs don't learn a few techniques and use them repeatedly; instead, they vary the approach across each target (given what is available in the target environment).

This means we must detect the techniques and procedures that AOFs execute *en route* to their objectives. Despite the title of Sela's presentation, TTPs (as a method of classifying possible attacker behaviors) are not dead. What **is** dead is believing that the only TTPs we need to care about are those we've seen deployed against our environment by actors who are likely targeting us. Focusing on that subset of techniques was an approach designed to make an impossible problem (defend every part of our environment) more feasible, but it depended on limited-resource attackers "burning" techniques on one org, that attack being detected, and a threat intel or IR organization writing up the attack so other vendors and defenders could hunt for and attempt to detect it in their own environments[^8]. Now the attackers *seem* to invent new techniques on the fly, and the weeks-long cycle described above is woefully unable to keep pace. 

However, many of the techniques used by AOFs are not new. [Google saw](https://cloud.google.com/blog/topics/threat-intelligence/artex-and-friends-enter-agentic-offensive-frameworks) AOFs collecting data from LDAP about the AD domain, Kerberoasting, DCSync, creating administrator accounts, pass the ticket, WinRM, Kerberos relay, and pass the hash scripts, along with many other known techniques. Detecting these paths to Domain Admin is more important than ever, because Domain Admin usually provides control of vast swaths of any given enterprise. This problem directly overlaps with my cybersecurity White Whale over the past 4 years: ==measuring detection coverage==. How **sure** are you that you'd detect an attacker (agentic or otherwise) using these techniques in your environment?

I've written a lot about this topic, but suffice to say that without [[Technique Research Report (TRR)|intentional defensive research]] to identify all the [[Defining procedure#Procedure vs Instance|procedures]] nested under each technique you care about, you cannot prove your coverage depth[^2]. In other words, right now, there are real paths an attacker can take in your environment that you've never tried to defend (either because you didn't know the path was there, or you risk accepted it as unlikely to be exercised). That approach is not going to survive AOFs that, when blocked in one area, can rapidly try a new path. 

### Detect more (breadth)

Unfortunately, the problem doesn't stop there, because attackers don't always need Domain Admin to achieve their objectives.

Eyal describes[^3] how, with control of Cloudflare, an AOF was able to read emails (by changing MX records), read passwords off the wire (by adding TLS interception components), and maintain access even when accounts started getting revoked. Have you considered how your Cloudflare configuration and account could allow your organization to be attacked? Would you detect an attacker using a privileged API key like this? 

Even before AOFs showed up, I believed that [[Trusted Service Infrastructure (TSI)]] (the products that we use to manage our increasingly sprawling enterprises) will be a key attacker target. These products consolidate data, access, management, credentials, backups, etc., and an attacker with rights to those systems can do immense damage. Cloudflare is a great example of a TSI product. Large organizations likely have hundreds of TSI products running in their environments. Knowing how to configure them properly and detect when they are being abused is a tall task.

## The solution

Attackers are better positioned to take advantage of technology changes[^5], so the path to success will not come from competing with the attackers on speed alone. Instead, we must use GenAI to strive to understand the common components that comprise our organizations, share those findings to gain the benefits of parallelization, and determine how they are configured in each of our environments.

Modern enterprises are incredibly complex spaces, comprised of hundreds or thousands of distinct technologies assembled into org-unique configurations. That poses significant issues for defenders and attackers, though AOF-empowered attackers are able to cut through those complexities much faster than before. The complexity comes from two sources:

- Technology products (components) that offer more native features than ever before
- Unique combinations of component products in each org's environment

### Understand component architecture

While some software products (like the Windows operating system (OS) or Active Directory) have been more carefully studied by offensive and defensive researchers, the knowledge has been hard-won, acquired through careful testing and reverse engineering. Products like BloodHound seek to document and operationalize this knowledge, but it has been expensive to acquire this context. Yet most software products remain unstudied beyond vendor-provided product documentation.

Telling defenders to "deeply understand every piece of software in their environment" sounds like boiling the ocean—especially when AOFs are already moving faster than humans can respond. But that is precisely the asymmetry we have to confront: AOFs can ingest documentation, APIs, and local context at machine speed, and when one procedure is blocked, they simply try another.

Consider a concrete example. Earlier this year, MDSec red teamers showed how commonly available permissions could be used to compromise ServiceNow and shared one method for deleting audit logs. Preliminary AI-assisted [[Technique Research Report (TRR)|TRR]] research (which I explored in [[Writing TRRs for TSI]]) identified at least ten distinct procedures for that same technique on ServiceNow alone. If a defender only builds a rule for the single procedure in the red team report, they have a false sense of security against an agent that can iterate through the other nine in minutes.

The reason this work feels impossible today is that we do it in isolation and throw the context away. A senior detection engineer spends days learning how a product works, writes a rule, and moves on—while dozens of other organizations repeat the exact same research in parallel. [[Technique Research Report (TRR)|TRRs]] flip that model by documenting how a component works, what procedures implement a technique, and what telemetry or controls exist in a shared, public format. Because most enterprises are built out of the same commercial and open-source components (especially [[Trusted Service Infrastructure (TSI)|TSI]] products that [[MITRE ATT&CK® is not flat|ATT&CK barely covers]]), this research only needs to be done *once per component*, not once per organization.

GenAI makes this practical at scale. Instead of using AI only to churn out more brittle rules faster, we can use it to accelerate deep, component-level research—mapping not just individual techniques, but the standard attack paths a product enables (what an attacker can realistically do once they touch ServiceNow, Cloudflare, or your CI/CD pipeline).

### Understand our environments

Generic component knowledge is only half the equation. A TRR tells you how a product *can* be abused in general; it does not tell you which of those paths are actually open in your enterprise, or which techniques represent real chokepoints given how your systems fit together.

This is where [[Turning the TIDE with Test-Initiated Detection Engineering|validation tests]] come in. Once a TRR breaks a technique into its underlying procedures, we can pair those procedures with repeatable tests and run them in our own environments. Doing so answers two questions at once: *are we actually exposed to this path?* and *do our preventative or detective controls stop or catch it?*

In theory, attack-path graph tools like BloodHound could replace a lot of this testing for figuring out exposure—they already prove how valuable it is to map real paths inside a specific environment rather than looking at isolated techniques. The problem is breadth. BloodHound has strong coverage for core identity platforms like Active Directory and Azure, but it does not yet cover the sprawling set of TSI products, SaaS platforms, and integrations that make up a modern enterprise. Until graph-based exposure tools catch up to the full stack, TRR-backed validation tests—paired with internal agents that can compare generic TRR attack paths against our local configurations—are the most practical way to see our actual exposure across the products we run.

By the way, the next stage of this work (perhaps concurrent with the above) is understanding the custom applications in our environment. Agentic development will dramatically increase the amount of custom code that exists, and each of those products represents opportunities for attackers to find bugs and achieve their objectives. We'll need to deploy these same AI-assisted TRR approaches on custom software soon (and this work cannot be done across organizations, so it is much more expensive).

### Steward human time

The [[some techniques should only be detected opportunistically|first article I wrote on this blog]] proposed splitting detection techniques into two buckets: opportunistic and comprehensive. Instead of treating every ATT&CK technique as equally important to defend, recognize that some are more essential than others to defend every time, and spend most of your resources on those.

I now believe that principle applies even more broadly to detection rules, preventative controls, configurations, and many other defensive elements. Human time is scarce and precious, and we can easily squander it on low-return investments. We must be willing to say "no" more, or at least "we'll do the best we can over here, but concentrate more of our efforts on ***this***". Detection teams can more safely hand off opportunistic work to agentic Detection Engineering products, but be careful to use that saved time on [[Opportunistic vs comprehensive detection|Comprehensive detection]]. We still have a lot of work to do.
## The arguments

There are several reasonable objections to this approach—starting with a question I've already asked myself: *"can't we detect AOFs today trivially? Do we really need to do all this work?"*

### Detect AOFs specifically

Most of the chatter around AOFs (and the work I've seen) is how to detect these frameworks specifically, and setting aside indicators (I already made my point about that!), we do have two good options:

- Deception
- Volume/scanning

I think these are good intermediate solutions, but both run the risk of being too short-term (and detecting only this generation of AOFs). They also each have legacy problems that still cannot be trivially overcome.

For example, deception is only effective if the attacker sees it, is fooled by it, and changes their behavior as a result (all three!). AOFs do seem more trusting than human attackers (and therefore more susceptible to deception), but the fact remains that an investment in deception has no guarantee of a return (Anton Chuvakin has a good post on that [here](https://medium.com/anton-on-security/will-deception-fizzle-a-third-time-91e05fb00ecd)). Similarly, volumetric approaches seem easy to the naive observer (with specific cases looming large in post-AOF-attack hindsight), but to plan the right monitoring in advance, defenders must narrow their focus to a given data set, select grouping fields (API failures by source IP? By user account? By ASN? By API request type? All of the above?), and maintain the baseline & ongoing comparison. Once all that is done, there's the lingering problem that "high volume deviations from the baseline are not always malicious", a truism that is likely to worsen as organizations see more authorized agentic workflows executing in their own environments. 

I personally think both of these approaches have real benefits and defenders should be actively investing in them. But they should be treated [[some techniques should only be detected opportunistically|opportunistically]]: accept that they will not provide sufficient defense on their own and that you must carefully balance resources (human time, money, focus) invested in them. Focus on the low-hanging fruit you can extract, and move on.

### Applying TRRs is hard

This is a fair critique of how TRRs work today. The original TRR model still assumes a senior detection engineer will read a dense research report, internalize the knowledge of architecture and telemetry, and translate it into log ingestion, detections, and controls for their specific environment. Many organizations simply do not have that level of detection engineering depth.

That means TRRs have to evolve to be much easier to apply. Two things help close this gap:

1. **Ship validation tests and generic attack paths alongside the TRR.** Work is already underway to create a more standardized validation framework for TRRs ([[Andrew VanVleet]] is actively working on this). In the meantime, there are already plenty of Atomic Red Team tests linked to existing TRRs. When a TRR comes paired with runnable tests for each procedure and a map of the standard attack paths for that product, a team doesn't need a senior researcher just to learn whether they're exposed or whether their existing controls fire; they can get that knowledge from running the existing tests.
2. **Use AI to bridge the application gap.** Asking an agent to invent deep product research from scratch is risky, but giving an internal agent a structured, peer-reviewed TRR and asking it to compare those generic procedures against your local configuration—or draft environment-specific detections and tests—is a bounded task that LLMs are well suited for. Making TRRs easy to apply is a natural fit for AI-supported detection engineering implementations (native or vendor).

### Smart AI can replace TRRs

It's tempting to think that if AI can read documentation and inspect APIs on demand, we won't need formal TRRs at all—just ask an agent how to defend ServiceNow or Cloudflare when you need to.

Whether it's AIs, humans, or humans cooperating with AIs, skipping shared TRRs means the work is still being done in isolation. Every organization has to catch and correct errors individually, there is no common baseline for comparing configurations or coverage across environments, and defenders lose the ability to collaborate on and refine best practices in the open.

More importantly, writing a TRR requires a standard of rigor that you don't get from prompting a chatbot or agent. A model left to its own devices operates on its internal training data plus whatever it can find on the public internet. In many cases, the documentation necessary to understand how a product actually behaves—and what telemetry it actually emits—is not available publicly on the internet (it's behind vendor portals, undocumented, or inconsistent across versions). A real TRR requires testing theorized procedures against a live instance, deduplicating them into a Detection Data Model, and verifying the resulting logs. AI can dramatically accelerate that process, but it doesn't remove the need for the verified artifact itself.

## Conclusion

Recently, I read a post that suggested the field of Detection Engineering will be imminently replaced by AI agents - it is a "solved problem". Unfortunately, for years, DE has actually meant "Detection Operations", with the folks in this field experts in writing rules, tuning them intuitively, and keeping up with the work of [[detection libraries must be repeatedly validated|maintaining a detection library]]. **That** job can be replaced by AI now, but the absence of operations demand forces us to confront difficult questions, like: "Will we be able to detect ARTEX (or any other threat)?" The only way to answer that (coverage) question[^7] is to spend our newly available human time understanding complex products and environments, sharing the results where they are generally applicable, and thinking strategically about how to apply the findings. 

If you're interested in answering these difficult problems together, what can be done? The most obvious answer is to [write and submit TRRs to the upstream repo](https://github.com/tired-labs/techniques/blob/main/docs/CONTRIBUTING.md). I'm contributing via [[TRR Incognita]], my harness to do AI-assisted research-, test-, and TRR-writing. If you're not sure what to research, I am creating [a backlog](https://github.com/keepwatch/trr-incognita/blob/main/research/README.md)! If you're not sure how to get involved, [[Jordan Anderson|send me a message]] and I'd be happy to talk it out.

[^1]: Consider a rule like this, which detects how native Cobalt Strike spawns C2 beacons: [sigma/rules/windows/process_creation/proc_creation_win_hktl_cobaltstrike_process_patterns.yml at master · SigmaHQ/sigma](https://github.com/SigmaHQ/sigma/blob/master/rules/windows/process_creation/proc_creation_win_hktl_cobaltstrike_process_patterns.yml). AOFs are non-deterministic (unpredictable) and build deterministic (predictable) code on the fly, so we cannot detect them in the same way that we can detect Cobalt Strike (which is all deterministic code with a few operator-adjustable properties). While there are some indicators that can be linked to AOFs ([example](https://github.com/xqtrai/irtex)), indicators can be easily changed and produce brittle rules (see [[Summiting the Pyramid Levels]], they fall as Level 1 rules).

[^2]: See also [[Summiting the Pyramid Levels#The technique definition problem]], [[ACRE]]

[^3]: Eyal Sela, ["The Death of TTPs – Fully Autonomous Cyber Attacks in the Wild"](https://www.youtube.com/watch?v=7q7CSxntccw) at `[un]prompted II` (indexed transcript on [GrepTalks](https://greptalks.ai/c/unprompted-ii-2026/unp2-059/)).

[^4]: Meaning code that could be carefully designed and audited to provide the same result every time it was run.

[^5]: Alluding to Halvar Flake's statement that "All offensive problems are technical problems, and all defensive problems are political problems" from [this BlackHat talk](https://youtu.be/PLJJY5UFtqY?t=53). It's an oversimplification, but it's safe to say attackers get the most benefit from technical improvements.

[^6]: See [ARTEX Inside the Enterprise | Less Than the Hype, a Preview of What's Coming](https://www.sentinelone.com/blog/artex-inside-the-enterprise-less-than-the-hype-a-preview-of-whats-coming) — SentinelOne and Incalmo's testing found that "the capability that matters sits in the AI models, and every new model release raises it for every attacker at once, whatever tool they use."

[^7]: This is a really hard question to answer, and all of the coverage approaches I've seen have punted it. You can't just look at past techniques to predict future behavior, and build your defenses around those (aka [[detections based on threat intelligence are always opportunistic]]); you must understand the paths an attacker could take and defend **there** ([[Detection coverage is a shared responsibility#Collective burden of detection coverage|example]]).

[^8]: [[detections based on threat intelligence are always opportunistic]]
