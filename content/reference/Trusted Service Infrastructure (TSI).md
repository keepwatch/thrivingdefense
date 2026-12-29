---
tags:
  - author/Jordan_Anderson
  - type/definition
title: Trusted Service Infrastructure (TSI)
description: An overview of the risks inherent to powerful administrative applications, including examples of technologies.
aliases:
  - TSI
created: 2026-03-07
---
Mandiant/Google started using this term in 2024 to refer to "management interfaces for platforms and technologies that provide core services for an organization". This definition was added in passing to the blog post [Defending Against UNC3944: Cybercrime Hardening Guidance from the Frontlines | Google Cloud Blog](https://cloud.google.com/blog/topics/threat-intelligence/unc3944-proactive-hardening-recommendations), because UNC3944 and its ilk focused on conducting malicious operations with minimal malware use. By stealing credentials via access brokers or social engineering, threat actors would search information repositories for secrets and eventually gain access to powerful tools (in [this case](https://cloud.google.com/blog/topics/threat-intelligence/unc3944-targets-saas-applications), the threat actor even gained access to an EDR and used it to run commands on target systems via real-time response!).

Our increasingly complex technology environments require powerful tools to monitor and manage them, but those tools come with risks. Detecting and securing TSI products is necessary to defend our organizations.

## Examples of TSI

An incomplete list is provided below.
### Asset and Patch Management Tools

Dangerous capabilities: 
- Deploying software and configurations
- Adding attacker-controlled systems into victim organizations

Example software:
- SCCM
- Intune
- JAMF
### Network Management Tools and Devices

Dangerous capabilities: 
- Deploying software and configurations
- Adding attacker-controlled systems into victim organizations

Example software:
- Solarwinds
- Nagios
### Virtualization Platforms

Dangerous capabilities: 
- Facilitating network or logon access to sensitive systems
- Adding attacker-controlled systems into victim organizations

Example software:
- VMWare Vsphere and ESXi
### Backup Technologies

Dangerous capabilities: 
- Deleting or corrupting pre-existing backups (useful before encrypting or deleting sensitive files and issuing a ransom demand)

Example software:
- Veeam
- Cohesity
- Acronis
### Security Tooling

Dangerous capabilities: 
- Executing software and deploying configurations
- Using containment features for impact, like locking out systems or user accounts

*(Note: SOAR playbooks and cross-tool orchestration fall under Digital Process Management below.)*

Example software:
- EDR (Crowdstrike, Carbon Black, Palo Alto XDR, etc)
### Privileged Access Management Systems

Dangerous capabilities: 
- Granting access to powerful or sensitive credentials
- Facilitating network or logon access to sensitive systems

Example software:
- CyberArk
- Teleport

### Digital Process Management (DPM)

Broadly covers workflow, low-code/no-code application builders, SOAR playbooks, and AI agent orchestration platforms — systems where non-developers or automated workflows can build and run actions across integrated tools using privileged credentials.

Dangerous capabilities:
- Automation (execution) across any integrated products (including SOAR playbooks and AI agent workflows)
- Granting access to powerful or sensitive credentials
- Lateral movement / bridging segregated networks

Example software:
- ServiceNow (App Engine, Flow Designer, Automation Engine / Integration Hub, SecOps SOAR playbooks, AI Agent Studio)

## Honorable Mentions (Adjacent High-Value Targets)

These categories are **not strictly TSI** under Mandiant's control-plane definition (or sit on the edge), but attackers routinely target them alongside TSI because of the data they hold, the workflows they gate, or the trust they carry.

### Knowledge / Information Repositories

Dangerous capabilities:
- Centralized access to sensitive data, including:
	- Red team reports
	- Architecture and operational documentation
	- Credentials shared in documentation

Example software:
- Atlassian Confluence
- MediaWiki
- Github Pages
- ServiceNow (Knowledge Management, depending on configuration)
- Many products have these features integrated (even if they lack the full capabilities)

### Ticketing Systems

Dangerous capabilities:
- Data theft: incident tickets, post-mortem reports, open vulnerabilities, and credentials shared during troubleshooting
- Defense evasion / impact: suppressing, downgrading, reassigning, or closing active alerts and security/incident tickets
- Internal social engineering via trusted ticket threads and approval-gate abuse (e.g., change or access requests)

Example software:
- Jira
- ServiceNow (ITSM, Security Incident Response, HRSD, CSM, depending on configuration)

### Chat Platforms

Dangerous capabilities:
- Data theft: credentials and sensitive discussions shared in chat
- Internal phishing using trusted colleague or bot identities (bypassing email gateways)
- Real-time operational awareness (e.g., monitoring `#incident-response` channels during containment)
- ChatOps / connected-bot abuse (where enabled, this blurs into DPM)

Example software:
- Slack

### Logging / SIEM Platforms

Dangerous capabilities:
- Data theft: credentials captured on logged command lines, passwords typed into username fields, and environment-wide telemetry
- Defense impairment: modifying or disabling ingestion, detection rules, or alerting

Example software:
- Splunk
- Palo Alto XSIEM
- Falcon NG-SIEM
- Falcon LogScale

### CMDBs

Passive as designed — not strictly TSI on their own — though their connectors and discovery collectors often hold credentials to pull data from integrated systems across the environment.

Dangerous capabilities:
- Authoritative discovery of hosts, cloud assets, ownership, and service dependencies for targeting and lateral-movement planning
- Potential pivot/credential exposure via integration connectors (e.g., Service Graph Connectors, MID servers)

Example software:
- ServiceNow CMDB

### GRC / Audit Systems

Dangerous capabilities:
- Access to accepted risks, audit findings, third-party/vendor weak spots, and business continuity plans (high-value targeting or extortion intelligence)

Example software:
- ServiceNow GRC / IRM

### Procurement / Finance Operations Systems

Dangerous capabilities:
- Business-logic fraud: vendor spoofing, bank-detail or invoice manipulation, and unauthorized purchasing

Example software:
- ServiceNow Source-to-Pay

