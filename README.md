NATO Locked Shields 2026: 5G & Satellite Defense

A Blue Team defense playbook and alert-triage simulator for dual-use space, 5G Standalone and Allied C2 infrastructure

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![Tests](https://img.shields.io/badge/unit%20tests-12-success)
![Data](https://img.shields.io/badge/data-100%25%20synthetic-lightgrey)
![Focus](https://img.shields.io/badge/focus-Blue%20Team%20%2F%20SOC-1f6feb)

</div>

> Independent educational project. Not affiliated with, endorsed by, or an official product of NATO, the CCDCOE or Locked Shields. It contains no classified, real-world operational or exploit information. Scenario figures (4,000 defenders, 40+ nations, ~8,000 concurrent attacks) come from the project brief.

---

 Table of contents

1. [Overview](#overview)
2. [Key results](#key-results)
3. [System architecture and data flow](#system-architecture-and-data-flow)
4. [The three attack chains](#the-three-attack-chains)
5. [Triage funnel](#triage-funnel)
6. [Containment decision logic](#containment-decision-logic)
7. [Escalation flow for dual-use assets](#escalation-flow-for-dual-use-assets)
8. [Quick start](#quick-start)
9. [Command-line options](#command-line-options)
10. [Repository structure](#repository-structure)
11. [Five hardening controls](#five-hardening-controls)
12. [Limitations](#limitations)
13. [Roadmap](#roadmap)
14. [Documentation](#documentation)
15. [Disclaimer](#disclaimer)

---

 Overview

Locked Shields-style exercises put thousands of defenders against thousands of simultaneous attacks. The hard part is not seeing alerts; it is deciding what to do about them without breaking the services you are defending, especially when assets are shared between military and civilian users.

This project addresses that with two parts that reinforce each other:

| Part | What it is |
|---|---|
| Blue Team Defense Playbook | Three simultaneous attack chains (satellite ground station and command spoofing, 5G cross-slice and UPF hijack, C2 authentication and supply-chain API compromise), a step-by-step triage and containment protocol, civil-military coordination, and five architectural hardening controls. |
| Triage simulator | A Python program (standard library only) that generates about 8,000 synthetic alerts, correlates them into incidents, prioritises them, and plans service-preserving containment, then scores itself against hidden ground truth. |

Design principle: contain without severing. Prefer fail over, then isolate* or harden in place to blunt isolation, and never auto-isolate a civilian or dual-use asset.

---

 Key results

Default run: seed 2026, 8,000 alerts over 240 minutes, synthetic data.

| Metric | Result |
|---|---|
| Alerts in, incidents out | 8,000 alerts reduced to 3 incidents (99.96% reduction) |
| Attack chains detected | 3 of 3; precision 100%, recall 100% |
| Fast chains (space, 5G) | Detected after about 21 minutes; stages 4 and 5 prevented in the model |
| Slow chain (C2 supply chain) | Detected after about 91 minutes; stages 4 and 5 prevented in the model |
| Containment plan (12 affected assets) | 5 harden-in-place, 3 fail-over-then-isolate, 2 monitor, 1 microsegment, 1 rate-limit; plus 5 watchlist assets |
| Service retained (modelled) | 95.5% with graduated containment vs 34.2% if every affected asset were isolated |

> Read this before quoting the numbers. The data is synthetic and the scenario is easy by construction. In testing, benign look-alike alerts often supplied the missing stage evidence for the slow chain, so it was caught by the fast pass for partly the wrong reason. With those look-alikes switched off (`--hifi-noise 0`), the slow-burn pass was what found it, and disabling that pass cut recall to 66.7% over 50 seeds. See [Limitations](#limitations).

---

 System architecture and data flow

All scenario definitions live in `src/config.py`. `src/main.py` orchestrates the pipeline and `src/report.py` writes the outputs.

```mermaid
flowchart LR
    subgraph CFG["Scenario definition"]
        C["config.py<br/>18 assets, 15 signatures,<br/>3 attack chains, policy"]
        CLI["CLI options<br/>seed, stealth, hifi-noise,<br/>slow-burn on/off"]
    end

    subgraph GEN["1. Generate"]
        G["generate.py<br/>8,000 synthetic alerts<br/>+ hidden ground-truth label"]
    end

    subgraph TRI["2. Triage engine (triage.py)"]
        F["Fidelity filter<br/>keep fidelity >= 0.50"]
        COR["Correlate<br/>fast pass 45 min<br/>slow-burn pass 180 min"]
        PRI["Enrich and prioritise<br/>P1 / P2 / P3"]
        PLAN["Plan containment<br/>per affected asset"]
        EVAL["Evaluate vs ground truth<br/>precision, recall,<br/>time to detect and contain"]
    end

    subgraph OUT["3. Outputs (output/)"]
        R1["report.html<br/>dashboard"]
        R2["alerts.csv"]
        R3["incidents.json"]
        R4["containment_plan.csv"]
        R5["summary.json"]
    end

    C --> G
    CLI --> G
    G -->|"alert stream<br/>(truth label hidden<br/>from engine)"| F
    F --> COR --> PRI --> PLAN --> EVAL
    PLAN --> R4
    EVAL --> R1
    EVAL --> R5
    COR --> R3
    G --> R2
```

Key point: the triage engine never sees the ground-truth label. It is used only by `evaluate()` after the fact, which is what makes precision and recall meaningful (within the limits of a self-authored generator).

---

 The three attack chains

The chains run simultaneously over the same exercise window. They are described at the level of behaviour and Blue Team observables, with MITRE ATT&CK references where one clearly applies. There is no exploit code.

```mermaid
flowchart LR
    subgraph C["Chain C: Allied C2 (slow, ~190 min)"]
        direction LR
        C1["S1 Recon<br/>password spray at IdP"] --> C2["S2 Initial access<br/>vendor API token out of scope"]
        C2 --> C3["S3 Foothold<br/>build artifact hash mismatch"]
        C3 --> C4["S4 Manipulation<br/>forged or replayed auth token"]
        C4 --> C5["S5 Impact<br/>privileged API call outside role"]
    end

    subgraph B["Chain B: 5G SA / Open RAN (fast, ~46 min)"]
        direction LR
        B1["S1 Recon<br/>E2/O1 interface probing"] --> B2["S2 Initial access<br/>unapproved xApp at near-RT RIC"]
        B2 --> B3["S3 Lateral movement<br/>cross-slice access"]
        B3 --> B4["S4 Traffic control<br/>PFCP/N4 from non-SMF source"]
        B4 --> B5["S5 Impact<br/>slice SLA drop, anomalous egress"]
    end

    subgraph A["Chain A: SPACE (fast, ~46 min)"]
        direction LR
        A1["S1 Recon<br/>gateway and link sweeps"] --> A2["S2 Initial access<br/>TT&C gateway exploit attempt"]
        A2 --> A3["S3 Foothold<br/>operator account, unusual path"]
        A3 --> A4["S4 Manipulation<br/>unsigned or replayed telecommands"]
        A4 --> A5["S5 Impact<br/>telemetry integrity deviation"]
    end
```

| Chain | Domain | Why it is hard to contain |
|---|---|---|
| A | Space | The TT&C gateway has no hot standby, and ground stations are leased to civilian customers. |
| B | 5G SA | Civilian eMBB and military URLLC slices share infrastructure; isolating a function can break both. |
| C | Allied C2 | Slow, uses legitimate credentials, and attacks authentication, which everything else depends on. |

---

 Triage funnel

How roughly 8,000 alerts become a handful of decisions (counts are from the default seed-2026 run).

```mermaid
flowchart TD
    A["8,000 alerts ingested"] --> B{"Fidelity >= 0.50?"}
    B -->|"No: 7,708 alerts"| C["Counted and folded,<br/>not correlated"]
    B -->|"Yes: 292 alerts"| D["Correlate per domain<br/>>= 3 distinct kill-chain stages<br/>within the window"]
    D --> E["3 incidents<br/>241 alerts, one per domain"]
    E --> F["Prioritise: P1 / P2 / P3"]
    F --> G["12 affected assets<br/>(>= 4 alerts in the incident)"]
    F --> H["5 watchlist assets<br/>(monitor only)"]
    G --> I["Graduated containment plan<br/>5 harden-in-place, 3 fail-over-then-isolate,<br/>2 monitor, 1 microsegment, 1 rate-limit"]
```

Correlation uses two passes per domain:

| Pass | Window | Rule |
|---|---|---|
| Fast | 45 minutes | At least 3 distinct stages, one of them stage 3 or higher |
| Slow-burn | 180 minutes | At least 3 distinct stages, one of them stage 4 or higher (stricter, because the longer window admits more coincidences) |

Priority: P1 if the incident reached stage 4 or higher and touches a criticality-5 asset; P2 if stage 4 or higher or the alert score is at least 12; otherwise P3. Assumed decision latency before containment: 3, 10 and 30 minutes.

---

 Containment decision logic

For every affected asset the engine selects the least disruptive effective action. Civilian and dual-use assets are never auto-isolated, and mission-critical assets without a standby are never isolated.

```mermaid
flowchart TD
    S["Affected asset"] --> Q1{"Highest stage<br/>on this asset"}
    Q1 -->|"Stage 1-2"| M["MONITOR<br/>raise logging, block sources<br/>service kept: 100%"]
    Q1 -->|"Stage 3"| Q2{"Criticality >= 4?"}
    Q2 -->|"Yes"| MS["MICROSEGMENT<br/>restrict lateral paths<br/>service kept: 95%"]
    Q2 -->|"No"| RL["RATE-LIMIT<br/>service kept: 97%"]
    Q1 -->|"Stage 4-5"| Q3{"Healthy standby<br/>peer available?"}
    Q3 -->|"Yes"| FO["FAIL OVER, THEN ISOLATE<br/>service kept: 100%"]
    Q3 -->|"No"| Q4{"Criticality >= 4<br/>or civil / dual-use?"}
    Q4 -->|"Yes"| HP["HARDEN IN PLACE<br/>signed-command-only, mTLS allow-list,<br/>token revocation; link stays up<br/>service kept: 85%<br/>REQUIRES DECISION AUTHORITY"]
    Q4 -->|"No (military, low criticality)"| IS["ISOLATE<br/>service kept: 0%<br/>REQUIRES DECISION AUTHORITY"]
```

> The service-kept percentages are modelling assumptions (the `RETAINED` table in `src/config.py`), not measurements.

---

 Escalation flow for dual-use assets

Any `HARDEN_IN_PLACE` or `ISOLATE` action is flagged `needs_decision_authority` in `containment_plan.csv`. The diagram below is a simplified view of the decision-authority matrix in the playbook (Section 3.2), which has more rows, including public statements and attribution.

```mermaid
sequenceDiagram
    autonumber
    participant T as Triage engine
    participant IC as Incident commander
    participant D as Domain lead
    participant CP as Civilian operator
    participant DA as Decision authority
    participant L as Legal
    participant X as Execution team

    T->>IC: Incident + proposed containment action
    alt Monitor, block scan sources, raise logging
        IC->>X: Decide and execute (no prior approval)
    else Rate-limit, microsegment or fail-over
        IC->>D: Route to domain lead
        opt Dual-use or civilian-serving asset
            D->>CP: Notify (civilian operator decides a civilian fail-over)
            Note over CP,L: Legal is informed of a civilian fail-over
        end
        D->>X: Decide and execute
    else Harden in place or isolate
        IC->>DA: Escalate with impact and standby status
        DA->>L: Consult legal
        opt Isolating a dual-use or civilian-serving asset
            DA->>CP: Obtain civil partner approval
            L-->>DA: Legal approval required
        end
        DA->>X: Order containment
    end
    X-->>IC: Result and service-level check
    IC-->>T: Feedback for the next correlation cycle
```

---

 Quick start

Requirement: Python 3.8 or newer from [python.org](https://www.python.org/downloads/) (tick Add python.exe to PATH). No packages to install.

Windows

1. Download or clone this repository and open the folder.
2. Double-click `run.bat`. A console summary appears and `output\report.html` opens in your browser.

```bat
run.bat
run.bat --seed 7 --stealth 0.5
run.bat --hifi-noise 0 --no-slow-burn
run.bat --sweep 50
py -3 -m unittest discover -s tests
```

If `.bat` files are blocked by policy, run `py -3 src\main.py` directly.

macOS / Linux

```bash
python3 src/main.py
python3 src/main.py --sweep 50
python3 -m unittest discover -s tests
```

---

 Command-line options

| Option | Meaning | Default |
|---|---|---|
| `--alerts N` | Total alerts to generate (minimum 500) | `8000` |
| `--minutes N` | Exercise duration in minutes (minimum 180) | `240` |
| `--seed N` | Random seed; runs are deterministic per seed | `2026` |
| `--no-slow-burn` | Disable the slow-burn correlation pass | off |
| `--stealth F` | 0 to 1; quieter adversary (fewer, lower-confidence attack alerts) | `0` |
| `--hifi-noise F` | Share of noise that looks convincing but is benign (0 to 0.05) | `0.007` |
| `--sweep N` | Run N consecutive seeds and print aggregate metrics instead of one report | off |
| `--out PATH` | Output folder | `output/` |

---

 Repository structure

```text
NATO Locked Shields 2026 - 5G & Satellite Defense/
├── run.bat                               One-click Windows launcher
├── README.md
├── GITHUB_PROFILE_README.md              Copy-paste block for a GitHub profile page
├── src/
│   ├── config.py                         Assets, signatures, attack chains, policy constants
│   ├── generate.py                       Synthetic alert generator (deterministic per seed)
│   ├── triage.py                         Correlation, prioritisation, containment, evaluation
│   ├── report.py                         CSV, JSON and HTML writers
│   └── main.py                           CLI and pipeline orchestration
├── tests/
│   └── test_pipeline.py                  12 unit tests
├── data/
│   ├── scenario_assets.csv               Reference export of the asset model
│   └── attack_chains.csv                 Reference export of the chain definitions
├── docs/
│   ├── 01_Blue_Team_Defense_Playbook.md  (+ .docx)
│   └── 02_Project_Report.md              (+ .docx) Method, results, limitations
└── output/                               Sample results (regenerated on every run)
    ├── report.html
    ├── alerts.csv
    ├── incidents.json
    ├── containment_plan.csv
    └── summary.json
```

> The CSV files in `data/` are reference exports. The code reads its scenario from `src/config.py`.

---

 Five hardening controls

| # | Control | Breaks chain |
|---|---|---|
| 1 | **Zero Trust 5G SA core**: mutual TLS and token-based authorisation between network functions, slice-bound identities, protected N4/PFCP, signed and sandboxed xApps | B |
| 2 | **Cryptographically authenticated telecommands**: authentication and anti-replay on the space data link, keys in hardware security modules, two-person release | A |
| 3 | **Phishing-resistant, short-lived identity**: hardware-bound MFA, client-bound tokens, scoped vendor credentials | A, C |
| 4 | **Verified software supply chain**: signed artifacts and provenance, SBOM verification at deploy, least-privilege vendor API gateway | C |
| 5 | **Service-preserving resilience**: hot standbys, out-of-band management, pre-approved isolation runbooks, dual-use asset register | A, B, C |

Each control lists how to validate it in the playbook, Section 4.2.

---

 Limitations

The full list is in [`docs/02_Project_Report.md`](docs/02_Project_Report.md), Section 6. The ones that matter most:

- Synthetic and easy by construction. Attack alerts at later stages are high fidelity and well separated from noise. Near-100% recall is not a real-world claim.
- Partly circular evaluation. The same author wrote the generator and the detector, so results show internal consistency, not generalisation. 50 seeds, no confidence intervals.
- Stage counting ignores relationships. The engine does not check shared assets, identities or flows, so benign alerts can complete or substitute for a pattern.
- Assumed numbers. Service-retained percentages and decision latencies are modelling assumptions. "Stages prevented" assumes containment works fully and the adversary does not re-enter.
- Shallow domain modelling. No orbital mechanics, RF physics, or real 3GPP / O-RAN signalling. Attack descriptions are deliberately high level.
- Not legal advice. The playbook's legal considerations are prompts for qualified counsel.
- Platform testing. Developed and tested on Linux with Python 3.13. The Windows launcher is designed for Windows (Python launcher detection, Microsoft Store stub rejection, version check), but it has not been run on a physical Windows machine.

---

 Roadmap

| Idea | Benefit |
|---|---|
| Correlate on shared assets, identities and flows (graph-based) | Removes the "right for the wrong reason" effect |
| Adaptive attacker that changes tempo when contained | Tests re-entry and persistence |
| Replace assumed service percentages with measured fail-over drills | Grounds the service numbers |
| Feed sanitised real exercise logs through the pipeline | Real validation |
| Human-decision latency and role-workload model | Closer to real operations |

---

 Documentation

| Document | Contents |
|---|---|
| [`docs/01_Blue_Team_Defense_Playbook.md`](docs/01_Blue_Team_Defense_Playbook.md) | Attack chains, triage protocol, civil-military coordination, hardening and lessons |
| [`docs/02_Project_Report.md`](docs/02_Project_Report.md) | Step-by-step method, results, 50-seed sweep, limitations, next steps |

Reference frameworks: MITRE ATT&CK, 3GPP TS 33.501, CCSDS Space Data Link Security, SLSA and in-toto, NIST SP 800-61.

---

 Disclaimer

For education and defensive training only. This is an independent project and not an official NATO, CCDCOE or Locked Shields product. All assets, signatures, timings and results are fictional or synthetic.
