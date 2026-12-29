---
tags:
  - author/Jordan_Anderson
  - type/article
title: Proactive defense against agentic attacks
aliases:
created: 2026-12-24
draft: true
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

AOFs cannot be detected like previous malware frameworks because they largely lack deterministic paths and the defaults that produce consistent indicators[^1]. Eyal Sela, in his `[un]prompted` presentation on "The Death of TTPs", said as much: now every attack looks like it's happening with APT-level skills. AOFs don't learn a few techniques and use them repeatedly; instead, they vary the approach across each target (given what is available in the target environment).

This means we must detect the techniques and procedures that AOFs execute *en route* to their objectives. Despite the title of Sela's presentation, TTPs (as a method of classifying possible attacker behaviors) are not dead. What is dead is believing that the only TTPs we need to care about are those we've seen deployed against our environment by actors who are likely targeting us. Focusing on that subset of techniques was an approach designed to make an impossible problem (defend every part of our environment) more feasible, but it depended on limited-resource attackers "burning" techniques on one org, that attack being detected, and a threat intel or IR organization writing up the attack so other vendors and defenders could hunt for and attempt to detect it in their own environments. Now the attackers *seem* to invent new techniques on the fly, and the weeks-long cycle described above is woefully unable to keep pace. 

However, many of the techniques used by AOFs are not new. [Google saw](https://cloud.google.com/blog/topics/threat-intelligence/artex-and-friends-enter-agentic-offensive-frameworks) AOFs collecting data from LDAP about the AD domain, Kerberosting, DC Sync, creating administrator accounts, pass the ticket, WinRM, Kerberos relay, and pass the hash scripts, along with many other known techniques. Detecting these paths to Domain Admin is more important than ever, because Domain Admin usually provides control of vast swaths of any given enterprise. This problem directly overlaps with my cybersecurity White Whale over the past 4 years: ==measuring detection coverage==. How **sure** are you that you'd detect an attacker (agentic or otherwise) using these techniques in your environment?

I've written a lot about this topic, but suffice to say that without [[Technique Research Report (TRR)|intentional defensive research]] to identify all the [[Defining procedure#Procedure vs Instance|procedures]] nested under each technique you care about, you cannot prove your coverage depth[^2]. In other words, right now, there are real paths an attacker can take in your environment that you've never tried to defend (either because you didn't know the path was there, or you risk accepted it as unlikely to be exercised). That approach is not going to survive AOFs that, when blocked in one area, can rapidly try a new path. 

### Detect more (breadth)

Unfortunately, the problem doesn't stop there, because attackers don't always need Domain Admin to achieve their objectives.

Eyal describes[^3] how, with control of Cloudflare, an AOF was able to read emails (by changing MX records), read passwords off the wire (by adding TLS interception components), and maintain access even when accounts started getting revoked. Have you considered how your Cloudflare configuration and account could allow your organization to be attacked? Would you detect an attacker using a privileged API key like this? 

Ever before AOFs showed up, I believed that [[Trusted Service Infrastructure (TSI)]] (the products that we use to manage our increasingly sprawling enterprises) will be a key attacker target. These products consolidate data, access, management, credentials, backups, etc., and an attacker with rights to those systems can do immense damage. Cloudflare is a great example of a TSI product. Large organizations likely have hundreds of TSI products running in their environments. Knowing how to configure them properly and detect when they are being abused is a tall task.

## The solution

Attackers are better positioned to take advantage of technology changes[^5], so the path to success will not come from competing with the attackers on speed alone. Instead, we must use GenAI to strive to understand the common components that comprise our organizations, share those findings to gain the benefits of parallelization, and determine how they are configured in each of our environments.

Modern enterprises are incredibly complex spaces, comprised of hundreds or thousands of distinct technologies assembled into org-unique configurations. That poses significant issues for defenders and attackers, though AOF-empowered attackers are able to cut through those complexities much faster than before. The complexity comes from two sources:

- Technology products (components) that offer more native features than ever before
- Unique combinations of component products in each org's environment

### Understand component architecture

While some software products (like the Windows operating system (OS) or Active Directory) have been more carefully studied by offensive and defensive researchers, the knowledge has been hard-won, acquired through careful testing and reverse engineering. Products like BloodHound seek to document and operationalize this knowledge, but it has been expensive to acquire this context. Yet most software products remain unstudied beyond vendor-provided product documentation.

Telling defenders to "deeply understand every piece of software in their environment" sounds like boiling the ocean—especially when AOFs are already moving faster than humans can respond. But that is precisely the asymmetry we have to confront: AOFs can ingest documentation, APIs, and local context at machine speed, and when one procedure is blocked, they simply try another.

Consider a concrete example. Earlier this year, MDSec red teamers showed how commonly available permissions could be used to compromise ServiceNow and shared one method for deleting audit logs. Preliminary AI-assisted [[Technique Research Report (TRR)|TRR]] research (which I explored in [[Writing TRRs for TSI]]) identified at least ten distinct procedures for that same technique on ServiceNow alone. If a defender only builds a rule for the single procedure in the red team report, they have a false sense of security against an agent that can iterate through the other nine in minutes.

The reason this work feels impossible today is that we do it in isolation and throw the context away. A senior detection engineer spends days learning how a product works, writes a rule, and moves on—while dozens of other organizations repeat the exact same research in parallel. [[Technique Research Report (TRR)|TRRs]] flip that model by documenting how a component works, what procedures implement a technique, and what telemetry or controls exist in a shared, public format. Because most enterprises are built out of the same commercial and open-source components (especially [[Trusted Service Infrastructure (TSI)|TSI]] products that ATT&CK barely covers), this research only needs to be done *once per component*, not once per organization.

GenAI makes this practical at scale. Instead of using AI only to churn out more brittle rules faster, we can use it to accelerate deep, component-level research—mapping not just individual techniques, but the standard attack paths a product enables (what an attacker can realistically do once they touch ServiceNow, Cloudflare, or your CI/CD pipeline).

### Understand our environments

Generic component knowledge is only half the equation. A TRR tells you how a product *can* be abused in general; it does not tell you which of those paths are actually open in your enterprise, or which techniques represent real chokepoints given how your systems fit together.

This is where [[Turning the TIDE with Test-Initiated Detection Engineering|validation tests]] come in. Once a TRR breaks a technique into its underlying procedures, we can pair those procedures with repeatable tests and run them in our own environments. Doing so answers two questions at once: *are we actually exposed to this path?* and *do our preventative or detective controls stop or catch it?*

In theory, attack-path graph tools like BloodHound could replace a lot of this testing for figuring out exposure—they already prove how valuable it is to map real paths inside a specific environment rather than looking at isolated techniques. The problem is breadth. BloodHound has strong coverage for core identity platforms like Active Directory and Azure, but it does not yet cover the sprawling set of TSI products, SaaS platforms, and integrations that make up a modern enterprise. Until graph-based exposure tools catch up to the full stack, TRR-backed validation tests—paired with internal agents that can compare generic TRR attack paths against our local configurations—are the most practical way to see our actual exposure across the products we run.

By the way, the next stage of this work (perhaps concurrent with the above) is understanding the custom applications in our environment. Agentic development will dramatically increase the amount of custom code that exists, and each of those products represents opportunities for attackers to find bugs and achieve their objectives. We'll need to deploy these same AI-assisted TRR approaches on custom software soon (and this work cannot be done in common so is much more expensive).

### Steward human time

The [[some techniques should only be detected opportunistically|first article I wrote on this blog]] proposed splitting detection techniques into two buckets: opportunistic and comprehensive. Instead of treating every ATT&CK technique as equally important to defend, recognize that some are more essential than others to defend every time, and spend most of your resources on those.

I now believe that principle applies even more broadly to detection rules, preventative controls, configurations, and many other defensive elements. Human time is scarce and precious, and we can easily squander it on low-return investments. We must be willing to say "no" more, or at least "we'll do the best we can here, but concentrate our efforts on this". Detection teams can more-safely hand off opportunistic work to agentic Detection Engineering products, but be careful to use that saved time on comprehensive defense. We have a lot of work to do.
## The arguments

There are several reasonable objections to this approach—starting with a question I've already asked myself: *"can't we detect AOFs today trivially? Do we really need to do all this work?"*

### Detect AOFs specifically

Most of the chatter around AOFs (and the work I've seen) is how to detect these frameworks specifically, and setting aside indicators (I already made my point about that!), we do have two good options:

- Deception
- Volume/scanning

I think these are good intermediate solutions, but both run the risk of being too short-term (and detecting only this generation of AOFs). They also each have legacy problems that still cannot be trivially overcome.

For example, deception is only effective if the attacker sees it, is fooled by it, and changes their behavior as a result (all three!). AOFs do seem more trusting than human attackers (and therefore more susceptible to deception), but the fact remains that an investment in deception has no guarantee of a return (Anton Chuvakin has a good post on that [here](https://medium.com/anton-on-security/will-deception-fizzle-a-third-time-91e05fb00ecd)). Similarly, volumetric approaches seem easy to the naive observer (with specific cases looming large in post-AOF-attack hindsight), but to plan the right monitoring in advance, defenders must narrow their focus to a given data set, select grouping fields (API failures by source IP? By user account? By ASN? By API request type? all of the above?), and maintain the baseline & ongoing comparison. Once all that is done, there's the lingering problem that "high volume deviations from the baseline are not always malicious", a truism that is likely to worsen as organizations see more authorized agentic workflows executing in their own environments. 

I personally think both of these approaches have real benefits and defenders should be actively investing in them. But they should be treated  [[some techniques should only be detected opportunistically|opportunistically]]: accept that they will not provide sufficient defense on their own and that you must carefully balance resources (human time, money, focus) invested in them. Focus on the low-hanging fruit you can extract, and move on.

### "We don't have senior engineers to apply TRRs"

This is a fair critique of how TRRs work today. The original TRR model still assumes a senior detection engineer can read a dense research report, internalize the architecture and telemetry model, and translate it into detections or controls for their specific environment. Many organizations simply do not have that level of engineering depth—especially across dozens or hundreds of TSI products.

That means TRRs have to evolve to be much easier to apply. Two things help close this gap:

1. **Ship validation tests and generic attack paths alongside the TRR.** Work is already underway to create a more standardized validation framework for TRRs ([[Andrew VanVleet]] is actively working on this). In the meantime, there are already plenty of Atomic Red Team tests linked to existing TRRs. When a TRR comes paired with runnable tests for each procedure and a map of the standard attack paths for that product, a team doesn't need a senior researcher just to learn whether they're exposed or whether their existing controls fire.
2. **Use AI to bridge the application gap.** Asking an agent to invent deep product research from scratch is risky, but giving an internal agent a structured, peer-reviewed TRR and asking it to compare those generic procedures against your local configuration—or draft environment-specific detections and tests—is a bounded task that LLMs are well suited for. Making TRRs turnkey to apply could even become a strong vendor product category on its own.

### "Won't AI make TRRs unnecessary?"

It's tempting to think that if AI can read documentation and inspect APIs on demand, we won't need formal TRRs at all—just ask an agent how to defend ServiceNow or Cloudflare when you need to.

Whether it's AIs, humans, or humans cooperating with AIs, skipping shared TRRs means the work is still being done in isolation. Every organization has to catch and correct errors individually, there is no common baseline for comparing configurations or coverage across environments, and defenders lose the ability to collaborate on and refine best practices in the open.

More importantly, writing a TRR requires a standard of rigor that you don't get from prompting a chatbot. A model left to its own devices operates on its internal training data plus whatever it can find on the public internet. In many cases, the documentation necessary to understand how a product actually behaves—and what telemetry it actually emits—is not available publicly on the internet (it's behind vendor portals, undocumented, or inconsistent across versions). A real TRR requires testing theorized procedures against a live instance, deduplicating them into a Detection Data Model, and verifying the resulting logs. AI can dramatically accelerate that process, but it doesn't remove the need for the verified artifact itself.


---

All organizations must detect the attacker before the attacker achieves their objectives. However, defensive approaches have so far been best effort and opportunistic. In an age of AI-powered attacks, agents can rapidly pursue an alternative path to reach goals when encountering a blocked path. To address this defensive depth for techniques along key attack paths is critical. Most organizations are measuring detection coverage, depth, and breadth, against a MITRE ATTCK heat map. Heat maps are best to show the breadth techniques where at least some detection capability exists, but conceal important complexities, including that the same technique can be used across different products, but must be defended completely differently. Another significant challenge is knowing how many detections must be in place for a technique to be covered to sufficient depth. The depth assessment is usually subjective because defenders lack the ability to decompose a technique into smaller detectable pieces. However, detection engineers at Edward Jones pioneered a new process in documentation format called the Technique Research Report last year. Using this approach, defenders do a deep assessment into each technique and product combination, document the findings publicly, and assess internal defensive coverage. The approach attempts to proactively identify every path an attacker could take to achieve that objective. For example, earlier this year, MDSEC Red Teamers reported that they could compromise ServiceNow using commonly available permissions, and in their report shared one method of deleting audit logs. Preliminary AI-assisted TRR research identified 10 methods or procedures that could be used for the same technique on ServiceNow alone. If defenders only build coverage for the single observed procedure, they lack key visibility for a technique that must be detected every time it's abused. Even worse, AOFs are well equipped to rapidly iterate through blocked or well-defended procedures, quickly trying new approaches when a roadblock is reached. The only way to reliably detect agentic-powered attackers is to pre-research key techniques and improve coverage there. This is far more time consuming than historical detection development work, but results in provable coverage rather than the existing standard of opportunistic detections. Our goal is to shift detection efforts to achieve comprehensive coverage where possible, and to use agentic capabilities to develop and maintain opportunistic detections otherwise. As a practical next step, DEWs the existing public TRRRRRRRRRRR repository to assess which documented techniques are relevant to us, perform a validation test to assess initial detection and hunt coverage, and schedule recurring tests to ensure that the existing coverage remains effective. Any documented gaps in coverage will be handled through existing remediation procedures.

---

While MITRE ATT&CK techniques do a good job of classifying attacker behavior, not everything that is classified is practically detectable. And even of the things that are detectable, only a subset of them can be comprehensively detected. In other words, detected in nearly every case or detected in every case at all. That means that some types of activities that attackers undertake are undetectable, others are opportunistically detectable as a best effort, and a few are comprehensively detectable.

My basic thesis is that AOFs are going to take our best-effort historical defensive strategy and shred it because AOFs can move far faster than human attackers. While human attackers were barely able to scratch the surface of complex enterprise environments, agentic attackers can very quickly acquire the context necessary to understand and map and act upon our internal networks, applications, and their relative configuration. Even worse, defenders cannot simply deploy faster AI in order to keep up, because unless we can be completely confident that our AI returns the correct decision, we risk autonomous remediation actions incorrectly crippling key parts of our business.

That means that instead of simply going faster with AI, we must use AI to be more thorough, to better understand our environments and the defensive strategies that can be deployed. In other words, we must use AI to gain more depth and to acquire provable coverage for key chokepoint techniques. 
 
This leads to another question about what a chokepoint technique actually is. It seems related to the idea of an attack path. Attackers must follow a particular path in order to achieve an objective. And so once you can see what paths attackers could take overall, perhaps the paths they could take to gain control over an Active Directory environment, and then you compare those paths to what is available in your environment, you could understand the choke points for someone to take over Active Directory. These are the ways that we must, the configurations we must leave in place in order for normal business operations to occur, and we will secure them in this way by monitoring them, by adding these preventative capabilities, and so forth. I think we err when we look at a technique individually without that kind of path-based context. I don't think we can identify it as a choke point technique unless we consider the attack path. Otherwise, you end up with this crazy metric of attack coverage, attack technique coverage, when some of those techniques may not even be relevant in your environment, depending on the configuration.

My previous efforts tried to define opportunistic and comprehensive techniques universally. That may have been an error, because while it does seem possible to intuit that PowerShell on Windows could never be comprehensively detected, perhaps future agentic capabilities would permit that. Just because the number of procedures that are likely to exist in PowerShell are in the hundreds, perhaps that is still a detectable consideration. It's beyond my comprehension, but may not be beyond an agent's context window. 

How will we measure our effectiveness in these cases? Well, the cool thing about TRRs is they are done with a generic understanding, generally, of a particular technology. So, TRRs give us a head start. Figuring out which TRRs apply to our environment is initially easy. Figuring out the technology that we're using, for example, Active Directory, perhaps ServiceNow. 

I think there's two main ways that TRRs need to expand. One is that they need to be easier to apply. The original vision of a TRR is a good one. It's that the detection engineer is building a rule, which is the output, but they're doing an immense amount of research in order to build the correct rule. They are identifying what the technology does, how it works, what kind of telemetry it might generate, how attackers might abuse it. And they throw most of that away after they create the rule. That context is lost. Even worse, that work is being done by multiple organizations around the world and is inefficient. There's no clear centralization of work there. So what if we could document that and do it in common? But it's still based on a model where a senior engineer has to take that TRR, understand it to some degree, and then build the relevant detections for their environment. I think that we can do better because not every organization has the senior engineer who can understand the TRR effectively. Perhaps AI will solve this problem. Making these TRRs easier to apply is going to be key. This could actually be a great vendor product someday. The other main thing we need is we need a generic understanding of what the attack paths might be for a particular product. Like in general, ServiceNow has several standard attack paths an attacker would want to take. Like if they see ServiceNow, they probably start thinking, oh, this could let me do X or Y or Z or alpha. So we can map those out ahead of time and start to think about what choke point techniques look like, even without knowing any target organization. And then we can compare that path to the configuration that's in a particular target organization, partially by running the validation tests that will go along with the TRRs, but also by asking internal agents with knowledge of internal configurations to compare the public mapping with the private configuration. Agents are going to be great at this. So then we can identify our coverage, which attack paths are closed off, which ones are still relevant, and be able to proceed very rapidly.


--- Response to "The death of TTPs" ---

And very interestingly, across different victims, you would see different methods of breaching the environment, because 

[00:50:43] It's based on the technological stack and the access it achieves, and not based on anything the AI or the attacker knew and advanced, and was using again and again, as humans do.

---
[00:55:02] It goes through everything, it knows everything, and it's… it finds the… Correct. 

[00:55:09] That everyone lives? 

[00:55:13] And it's very good at taking advantage of it, so think about when you get access, new access, then you get 

[00:55:21] A lot of new data in the system, you see, and also the data you may collect, and it can ingest it extremely quickly. 

[00:55:29] And all the backend work that used to take humans to do for a long time, and obviously no one, like, no one talks about it as part of the kill chain, the data processing, both the technical and business data. 

[00:55:41] It's extremely fast, so… 

[00:55:44] it's… I would call it a superpower, but it's not something a human does, even, it's just the AI, so that's what it… how it works, so… The combination of these things and a few others,

---
Kind of the problem is not detecting this type of activity, but responding to it very quickly,

This last quote is an interesting point because detecting is still a problem. Our environments are loud and anomalous already due to business activities we don't completely understand. When an attacker shows up and starts being loud, it's not evident, immediately evident, that that's an attack. You can see this by the way, that people are responding to Agentic offensive frameworks. They are detecting indicators. They're detecting user agents and intent IDs and IP addresses. They're not detecting techniques because the techniques are kind of fuzzy and they require baselining. It's back to anomaly detection and all the problems of an anomaly detection determining which anomalies are malicious and which anomalies are benign.

[^1]: Consider a rule like this, which detects how native Cobalt Strike spawns C2 beacons: [sigma/rules/windows/process_creation/proc_creation_win_hktl_cobaltstrike_process_patterns.yml at master · SigmaHQ/sigma](https://github.com/SigmaHQ/sigma/blob/master/rules/windows/process_creation/proc_creation_win_hktl_cobaltstrike_process_patterns.yml). AOFs are non-deterministic (unpredictable) and build deterministic (predicable) code on the fly, so we cannot detect them in the same way that we can detect Cobalt Strike (which is all deterministic code with a few operator-adjustable properties). While there are some indicators that can be linked to AOFs ([example](https://github.com/xqtrai/irtex)), indicators can be easily changed and produce brittle rules (see [[Summiting the Pyramid Levels]], they fall as Level 1 rules).

[^2]: See also [[Summiting the Pyramid Levels#The technique definition problem]], [[ACRE]]

[^3]: Eyal Sela, ["The Death of TTPs – Fully Autonomous Cyber Attacks in the Wild"](https://www.youtube.com/watch?v=7q7CSxntccw) at `[un]prompted II` (indexed transcript on [GrepTalks](https://greptalks.ai/c/unprompted-ii-2026/unp2-059/)).

[^4]: Meaning code that could be carefully designed and audited to provide the same result every time it was run

[^5]: Alluding to Havlar Flake's statement that "All offensive problems are technical problems, and all defensive problems are political problems” from [this BlackHat talk](https://youtu.be/PLJJY5UFtqY?t=53). It's an oversimplification, but it's safe to say attackers get the most benefit from technical improvements.

[^6]: See [ARTEX Inside the Enterprise | Less Than the Hype, a Preview of What's Coming](https://www.sentinelone.com/blog/artex-inside-the-enterprise-less-than-the-hype-a-preview-of-whats-coming) — SentinelOne and Incalmo's testing found that "the capability that matters sits in the AI models, and every new model release raises it for every attacker at once, whatever tool they use."

