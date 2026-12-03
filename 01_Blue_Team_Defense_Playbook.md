# Blue Team Defense Playbook
## Locked Shields 2026 (Bucharest) - Defending Dual-Use Space, 5G SA and Allied C2 Infrastructure

> **Status of this document.** An independent, educational exercise-design document written against the scenario brief supplied by the project author. It is **not** an official NATO, CCDCOE or Locked Shields product, is not affiliated with or endorsed by them, and contains no classified or real-world operational data. Scenario parameters (4,000 defenders, 40+ nations, ~8,000 concurrent attacks) are taken from the brief as given. All assets, signatures and timings are fictional.

**Document type:** Blue Team Defense Playbook
**Audience:** Blue Team leads, Yellow Team (situational awareness), Legal and StratCom cells
**Design principle:** *Contain without severing.* Every containment step is chosen to keep mission-critical military and civilian communications alive.

---

## 0. Exercise Context and Roles

| Cell | Role in this playbook |
|---|---|
| **Blue Team (multinational)** | Defends its own replica infrastructure: ground segment, 5G SA core, C2 and supply chain |
| **Red Team** | Executes the three attack chains in Section 1 |
| **Green Team** | Builds and operates the exercise infrastructure; owns failover and rebuild mechanics |
| **Yellow Team** | Builds the common operational picture from Blue telemetry and feeds it back |
| **White Team** | Controls the exercise, injects, scoring and rules of engagement |
| **Legal Team** | Advises on law-of-armed-conflict and civilian-protection implications of defensive actions |
| **StratCom / Media Team** | Handles public and partner messaging, holding statements and disinformation injects |

**Key terms used throughout:** *CERT-in-the-loop*, *common operational picture (COP)*, *decision authority*, *dual-use object*, *service-preserving containment*, *Traffic Light Protocol (TLP)*, *indicators of compromise (IOC)*, *battle rhythm*.

---

## 1. Multi-Domain Attack Vectors (three simultaneous live-fire chains)

The three chains run in parallel over the same exercise window. They are described at the level of behaviour and observable telemetry (what a defender needs), not as operational attack instructions.

### 1.1 Chain A - Ground-station gateway compromise leading to orbital command spoofing

**Objective of the adversary:** reach the telemetry, tracking and command (TT&C) path and issue or replay commands to a LEO asset, or corrupt telemetry so operators lose trust in it.

| Stage | Behaviour | ATT&CK / space mapping | Blue Team observable |
|---|---|---|---|
| S1 Recon | Sweeps of gateway ports and link parameters | T1595 Active Scanning | NIDS scan signatures; RF-monitor link anomalies |
| S2 Initial access | Exploit attempt against a TT&C gateway management service | T1190 Exploit Public-Facing Application | NIDS/WAF hits; management-plane auth anomalies |
| S3 Foothold | Operator account used from an unusual network path | T1078 Valid Accounts | Auth-log geo/path anomalies; session from non-jump host |
| S4 Manipulation | Unsigned or replayed telecommand frames appear | Space command-spoofing behaviour (generic) | RF-monitor frame-counter and authentication-tag failures |
| S5 Impact | Telemetry deviates from orbit-model baseline | T1565 Data Manipulation | Telemetry-analytics integrity alarm; operator disagreement with ranging data |

**Why it is hard:** the TT&C gateway has no hot standby in this scenario, and ground stations are leased to civilian customers (dual-use), so a blunt shutdown hurts both military tasking and commercial service.

### 1.2 Chain B - Open RAN foothold leading to cross-slice movement and UPF hijack

**Objective:** move from a management-plane foothold into the 5G SA core and redirect or observe traffic from the URLLC/C2 slice.

| Stage | Behaviour | ATT&CK mapping | Blue Team observable |
|---|---|---|---|
| S1 Recon | Probing of O-RAN E2/O1 management interfaces | T1595 | NIDS; RIC management-interface request spikes |
| S2 Initial access | Unauthorised xApp onboarding attempt at the near-RT RIC | T1190 | RIC audit log: unsigned or unapproved xApp registration |
| S3 Lateral movement | Out-of-slice identity touches functions of another slice | T1599 Network Boundary Bridging | SBA monitor: NF-to-NF calls violating slice allow-lists |
| S4 Traffic control | PFCP/N4 session modification from a non-SMF source | T1557 Adversary-in-the-Middle | PFCP monitor: N4 messages from unexpected endpoints |
| S5 Impact | Slice SLA degradation with anomalous egress volume | T1048 Exfiltration Over Alternative Protocol | NWDAF analytics: latency/egress anomaly per slice |

**Why it is hard:** the civilian eMBB slice and the military URLLC slice share infrastructure; isolating a function can break both.

### 1.3 Chain C - Low-and-slow supply-chain API compromise reaching C2 authentication

**Objective:** use a trusted vendor path to tamper with software and obtain tokens that the C2 gateway accepts.

| Stage | Behaviour | ATT&CK mapping | Blue Team observable |
|---|---|---|---|
| S1 Recon | Password-spray pattern against the identity provider | T1110 Brute Force | IdP log: many accounts, few attempts each |
| S2 Initial access | Vendor API token used outside contracted scope | T1078 | API-gateway: scope/geography violation |
| S3 Foothold | Build artifact hash mismatch in the release pipeline | T1195.002 Compromise Software Supply Chain | SBOM/signature verifier mismatch |
| S4 Manipulation | Forged or replayed auth token accepted by the C2 gateway | T1550 Use Alternate Authentication Material | IdP-log: token without matching issuance record |
| S5 Impact | Privileged C2 API call outside the operator's role baseline | T1078 | API-gateway: role-baseline deviation |

**Why it is hard:** the activity is spread over hours, uses legitimate credentials, and the control it attacks (authentication) is the one everything else depends on.

### 1.4 Simultaneity pressure

| Pressure | Effect on defenders |
|---|---|
| ~8,000 alerts concurrently | Analysts cannot read every alert; unfiltered queues bury S3-S4 evidence |
| Three domains, three tool stacks | Different sensors, vocabularies and owners |
| Dual-use assets | Isolation decisions carry legal and civilian-service consequences |
| Shared dependencies (identity, time, certificates) | A compromise in one domain can be the enabler in another |

---

## 2. Blue Team Real-Time Triage and Containment Protocol

### 2.1 The funnel (how 8,000 alerts become a handful of decisions)

```
 Raw alerts (~8,000)
      |  Step 1  Fidelity filter     -> low-confidence alerts become counters, not tickets
      v
 Candidate alerts
      |  Step 2  Correlate by domain + time window + kill-chain stage
      v
 Incidents (a handful)
      |  Step 3  Prioritise (severity x asset criticality x fidelity)
      v
 P1 / P2 / P3
      |  Step 4  Choose the least disruptive effective action (ladder, Section 2.3)
      v
 Contain -> Verify -> Recover -> Report
```

The accompanying simulator (`src/`) implements Steps 1-4 on synthetic data so the logic can be inspected and tuned.

### 2.2 Step-by-step response protocol

| # | Step | Time box | Owner | Output |
|---|---|---|---|---|
| 1 | **Fold** low-fidelity alerts into per-sensor counters; keep them searchable | continuous | SOC automation | Reduced queue |
| 2 | **Correlate** remaining alerts per domain: at least 3 distinct kill-chain stages, one at S3+ or higher, within a rolling window | continuous | Triage analysts | Incident candidates |
| 3 | **Open an incident**, name an incident commander, snapshot affected assets and dependencies | 5 min | Blue Team lead | Incident record |
| 4 | **Prioritise**: P1 if stage 4+ touches a criticality-5 asset; P2 if stage 4+ or high score; else P3 | 5 min | Incident commander | Priority |
| 5 | **Take no-regret actions** that cost no service: block scan sources, raise logging, snapshot evidence, freeze risky changes | 10 min | Domain engineers | Reduced attack surface |
| 6 | **Select containment from the ladder** (Section 2.3) using the asset's peer, criticality and dual-use status | by priority latency | Incident commander + domain lead | Containment order |
| 7 | **Obtain decision authority** for any action that reduces service or touches civilian/dual-use assets | in parallel with 6 | Decision authority + Legal | Approval record |
| 8 | **Execute and verify**: confirm the adversary lost the path and the service KPIs held | 15 min | Domain engineers | Verification note |
| 9 | **Hunt** for the same behaviour on sibling assets in the other domains | 30 min | Threat hunters | Scope confirmation |
| 10 | **Recover and harden**: rebuild, rotate secrets, remove temporary controls in order | per plan | Green Team + Blue | Recovery report |
| 11 | **Report** to the COP and White Team; share IOCs under TLP | each battle-rhythm cycle | Yellow Team liaison | Updated COP |

### 2.3 Containment ladder (least disruptive effective action first)

| Level | Action | Typical service kept | Use when |
|---|---|---|---|
| L0 | **Monitor** + block sources + enhanced logging | 100% | Stage 1-2 activity |
| L1 | **Rate-limit** management and command interfaces | ~97% | Stage 3, lower-criticality asset |
| L2 | **Microsegment**: restrict east-west paths, require step-up authentication | ~95% | Stage 3, criticality 4+ |
| L3 | **Fail over, then isolate**: move traffic to a healthy peer first | ~100% | Stage 4+ and a healthy standby exists |
| L4 | **Harden in place**: keep the service up under stricter rules | ~85% | Stage 4+, no healthy peer, mission-critical or dual-use |
| L5 | **Isolate** | 0% on that asset | Low criticality, military-only, approved |

*Percentages are modelling assumptions used by the simulator, not measured values.*

### 2.4 Domain playbooks: isolation without service loss

| Domain | Pattern | Concrete move |
|---|---|---|
| **Space** | Authenticated-command-only mode | Reject any telecommand lacking a valid authentication tag and counter; tighten the replay window; require two-person release; shift tasking to the standby ground station before isolating the suspect one |
| **Space** | Telemetry trust | Cross-check telemetry against orbit-model and independent ranging; flag divergence to the operator |
| **5G** | Slice re-pinning | Move the affected slice's sessions to the standby UPF, then isolate the suspect UPF |
| **5G** | Control-plane lock-down | Restrict N4/PFCP to an mTLS allow-list of known SMF identities; quarantine unapproved xApps; rotate NF certificates |
| **C2** | Identity continuity | Fail authentication over to the secondary identity provider, then rebuild the primary |
| **C2** | Token reset | Revoke vendor tokens, re-issue with narrower scope, rotate signing keys, enforce phishing-resistant MFA; keep the gateway serving |
| **C2** | Pipeline freeze | Freeze releases, quarantine suspect artifacts, run on the last verified release |

### 2.5 Worked example from the simulator (synthetic, seed 2026)

| Item | Result |
|---|---|
| Alerts ingested | 8,000 |
| Folded below fidelity threshold | 7,708 |
| Incidents opened | 3 (one per domain) |
| Chain A / B detected after | 21.0 / 21.8 minutes (before S4 and S5 began) |
| Chain C detected after | 90.9 minutes via the fast pass, helped by benign look-alike alerts that supplied part of the stage evidence (see below) |
| Containment plan (12 affected assets) | 5 harden-in-place, 3 fail-over-then-isolate, 2 monitor, 1 microsegment, 1 rate-limit; plus 5 watchlist assets (monitor only) |
| Decisions needing the decision authority | 5 (every harden-in-place action) |
| Service retained | 95.5% with the graduated plan vs 34.2% if every affected asset were isolated |

**Same scenario with benign look-alike alerts switched off (`--hifi-noise 0`).** Chains A and B are unchanged. Chain C is no longer helped by noise, so the fast pass misses it and the slow-burn pass detects it after 140.8 minutes. Only Stage 5 is then prevented, because Stage 4 had already begun. Over 50 seeds with noise off, disabling the slow-burn pass cut recall from 100% to 66.7%; with default noise the slow-burn pass was needed in only 2% of runs. Both results come from the simulator's `--sweep` option and describe the synthetic model only.

These numbers describe a deliberately simple synthetic generator and should not be read as expected real-world performance (see the Project Report, Section 6).

### 2.6 Anti-patterns to avoid

| Anti-pattern | Why it hurts | Instead |
|---|---|---|
| "Isolate everything touched" | Takes down mission and civilian services; may breach legal constraints | Use the ladder |
| Treating every alert as equal | Analyst saturation | Fidelity filter and correlation |
| Rebuilding before preserving evidence | Loses forensic value and IOCs | Snapshot first |
| Acting in one domain only | Shared identity or certificates re-infect | Hunt across all three domains |
| Public statements before verification | Loses credibility, may expose tradecraft | Route through StratCom with holding lines |

---

## 3. Dual-Use Civil-Military Coordination

### 3.1 Coordination cells and responsibilities

| Function | Military cyber operators | Civilian telecom/satellite engineers | Legal advisors | StratCom |
|---|---|---|---|---|
| Detection and triage | **R** | C (provide network knowledge) | I | I |
| Choosing containment | **A** | **R** (they operate the service) | C | I |
| Isolating a dual-use asset | A | R | **C (approval input)** | I |
| Evidence handling | R | C | **A** | I |
| External messaging | C | C | C | **R/A** |
| Information sharing (IOCs) | R | R | C | I |

*R = responsible, A = accountable, C = consulted, I = informed.*

### 3.2 Decision-authority matrix

| Decision | Decided by | Needs prior approval from |
|---|---|---|
| Monitor, block scan sources, raise logging | Incident commander | None |
| Rate-limit or microsegment a military-only asset | Domain lead | None |
| Rate-limit or microsegment a dual-use asset | Domain lead + civilian operator | Civilian operator notified |
| Fail over a civilian service | Civilian operator | Legal informed |
| Harden in place with user-visible impact | Decision authority | Legal consulted |
| Isolate a dual-use or civilian-serving asset | Decision authority | **Legal and civil partner approval** |
| Public statement or attribution | National authority via StratCom | Legal and decision authority |

The simulator mirrors this: civilian and dual-use assets are never auto-isolated, and any harden-in-place or isolate action is flagged `needs_decision_authority`.

### 3.3 Battle rhythm under pressure

| Cadence | Event | Participants | Output |
|---|---|---|---|
| Every 15 min | Tactical sync | Domain leads, incident commanders | Priority changes, blockers |
| Every 30 min | COP update | Yellow Team, Blue leads | Shared picture, IOC list (TLP-marked) |
| Every 60 min | Civil-military decision board | Military leads, civilian operators, Legal | Approvals for service-affecting actions |
| On trigger | Legal consult | Legal + incident commander | Written advice on isolation or evidence |
| On trigger | StratCom brief | StratCom + decision authority | Holding statement or correction |

### 3.4 Legal considerations (for Legal Team input, not legal advice)

| Topic | Practical question for the cell |
|---|---|
| Dual-use objects | Does the asset serve civilians as well as the military? Would isolating it affect civilians? |
| Proportionality of defensive actions | Is the least disruptive effective option being used? |
| Evidence and attribution | Is evidence preserved with chain of custody? Attribution is a national, political decision, not a Blue Team one |
| Cross-border data and partners | Which nations' data and which civil partners are affected? |
| Reference material | Tallinn Manual 2.0 and national guidance are common starting points for discussion |

### 3.5 Information sharing and messaging

| Practice | Detail |
|---|---|
| Marking | Use Traffic Light Protocol (TLP) on every shared IOC |
| Formats | Structured sharing (for example STIX/TAXII or MISP) so multiple nations can ingest |
| Single voice | Only StratCom speaks externally; engineers provide facts, not wording |
| Holding statement | "We are aware of an incident affecting [service], are working with partners, and will update as verified information becomes available." |
| Disinformation | StratCom and Yellow Team verify claims against telemetry before any response |

---

## 4. Defensive Telemetry and Hardening Lessons

### 4.1 Telemetry that made detection possible

| Domain | Sensor | What it caught |
|---|---|---|
| Space | RF-monitor frame authentication and counter checks | Unsigned or replayed telecommands |
| Space | Telemetry-analytics vs orbit-model baseline | Integrity deviation |
| 5G | RIC audit log | Unapproved xApp onboarding |
| 5G | SBA monitor and PFCP monitor | Cross-slice calls and non-SMF N4 messages |
| 5G | NWDAF | Per-slice latency and egress anomaly |
| C2 | IdP log and API-gateway log | Spray patterns, token misuse, role deviation |
| Supply chain | SBOM/signature verifier | Artifact tampering |

**Lesson:** detection came from *stage diversity across sensors*, not from any single high-severity alert.

### 4.2 Five architectural hardening controls

| # | Control | Chain(s) it breaks | How it breaks them | Validate by |
|---|---|---|---|---|
| **1** | **Zero Trust 5G SA core** - mutual TLS and token-based authorisation between all network functions (as supported by 3GPP TS 33.501), slice-bound identities, N4/PFCP protection, signed and sandboxed xApps in the Open RAN near-RT RIC | B | Removes implicit trust that enabled cross-slice movement and UPF/N4 manipulation | Red-team cross-slice attempts must fail at authorisation, not at detection |
| **2** | **Cryptographically authenticated telecommands** - authentication and anti-replay on the space data link (for example CCSDS Space Data Link Security), keys in hardware security modules, two-person command release, separate command and telemetry authorities | A | Spoofed or replayed commands are rejected by the spacecraft/ground chain even if the gateway is compromised | Replay and forged-frame tests must be rejected and logged |
| **3** | **Phishing-resistant, short-lived identity** - hardware-bound MFA for operators, short-lived workload tokens bound to the client, break-glass accounts under dual control, geography/scope-bound vendor tokens | A, C | Stolen or sprayed credentials have little value and expire quickly | Token replay from a different host must fail |
| **4** | **Verified software supply chain** - signed build artifacts and provenance (for example SLSA levels, in-toto/Sigstore-style attestations), SBOM verification at deploy time, vendor API gateway with least-privilege scopes and egress allow-lists | C | A tampered artifact or abused vendor token cannot reach production unnoticed | Deploy of an unsigned or altered artifact must be blocked |
| **5** | **Service-preserving resilience architecture** - hot-standby peers for gateways, UPFs and identity providers; out-of-band management network; pre-approved isolation runbooks; dual-use asset register with civilian-impact notes | A, B, C | Makes "fail over, then isolate" possible, so containment does not become an outage | Quarterly failover drills with service-level measurements |

### 4.3 Lessons learned summary

| Lesson | Practical consequence |
|---|---|
| Correlate across stages, not alerts | Build detection around kill-chain progression |
| Identity is the shared dependency | Protect it first and keep a second provider ready |
| Standby capacity is a security control | Fund redundancy as part of defence |
| Dual-use needs pre-agreed rules | Agree decision authority before the incident |
| Slow campaigns need a longer memory | Keep correlation windows of hours, not minutes, for high-stage evidence |
| Stage counting alone can be fooled | Benign look-alike alerts can complete a kill-chain pattern (or hide a missing stage); weight correlation by shared assets, identities and flows, not by stage count alone |
| Keep humans on the decision, machines on the filter | Automate triage, not authority |

---

*End of playbook. See `02_Project_Report.md` for the simulator method, results and limitations.*
