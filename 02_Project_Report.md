# Project Report: NATO Locked Shields 2026 - 5G & Satellite Defense

**Step-by-step analysis, results and limitations**

> **Status.** Independent educational project. It is **not** an official NATO, CCDCOE or Locked Shields product and is not affiliated with or endorsed by them. All data is synthetic; no real network, vendor or classified information is used. Scenario figures (4,000 defenders, 40+ nations, ~8,000 concurrent attacks) are taken from the project brief as given.

---

## 1. Purpose and scope

The project has two parts that support each other:

1. **A Blue Team Defense Playbook** (`01_Blue_Team_Defense_Playbook.md`) for a Locked Shields-style exercise defending dual-use space, 5G Standalone and Allied C2 infrastructure.
2. **A triage simulator** (`src/`) that turns the playbook's central idea into runnable code: *reduce about 8,000 alerts to a handful of incidents, then contain each one without severing mission-critical or civilian services.*

| Brief requirement | Where it is answered |
|---|---|
| 1. Three simultaneous attack chains (satellite ground station and command spoofing, 5G slicing / UPF hijack, C2 authentication and supply-chain API) | Playbook Section 1; `data/attack_chains.csv`; `src/config.py` |
| 2. Real-time triage and containment without severing communications | Playbook Section 2; `src/triage.py` |
| 3. Dual-use civil-military coordination | Playbook Section 3 |
| 4. Five hardening controls and telemetry lessons | Playbook Section 4 |
| Runs on all Windows platforms | `run.bat`, standard-library-only Python (Section 5 below) |

---

## 2. Method: step-by-step analysis

### Step 1 - Define the assets
Eighteen synthetic assets in three domains (SPACE, 5G, C2), each with a **mission criticality** (1-5), an optional **hot-standby peer**, and a **domain** (military, civil or dual-use). Examples: the TT&C gateway has no standby; the two C2 identity providers back each other up. See `data/scenario_assets.csv`.

### Step 2 - Define the three attack chains
Each chain has five kill-chain stages (S1 recon, S2 initial access, S3 foothold / lateral, S4 command or manipulation, S5 impact). Chains A (space) and B (5G) are **fast** (about 46 minutes end to end). Chain C (supply chain to C2) is **slow** (about 190 minutes). Detections carry MITRE ATT&CK technique references where one clearly applies. See `data/attack_chains.csv`.

### Step 3 - Generate synthetic alerts
`src/generate.py` produces 8,000 alerts across a 240-minute exercise, deterministic for a given seed:

| Component | Approximate share | Detector confidence ("fidelity") |
|---|---|---|
| Attack-chain alerts (three chains) | ~3% (about 240 alerts) | 0.50 to 0.98, rising with stage |
| Low-fidelity background noise | ~97% | 0.05 to 0.35 |
| Convincing benign look-alikes (approved scans, maintenance sessions, drills) | ~0.7% of noise | 0.55 to 0.75 |

The generator knows the truth label of every alert; the triage engine never sees it.

### Step 4 - Filter by fidelity
Alerts below fidelity 0.50 are counted but not correlated. In the default run this folds away 7,708 of 8,000 alerts.

### Step 5 - Correlate into incidents
Two passes over the remaining alerts, per domain:

| Pass | Window | Rule |
|---|---|---|
| Fast | 45 minutes | At least 3 distinct stages, one of them stage 3 or higher |
| Slow-burn | 180 minutes | At least 3 distinct stages, one of them stage 4 or higher |

The slow-burn pass demands stronger evidence because the longer window admits more coincidental alerts.

### Step 6 - Prioritise
Each alert scores `severity x asset criticality x fidelity`. An incident is **P1** if it reached stage 4 or higher and touches a criticality-5 asset, **P2** if stage 4 or higher or the score is at least 12, otherwise **P3**. Assumed decision latency before containment: 3 / 10 / 30 minutes for P1 / P2 / P3.

### Step 7 - Plan containment (the "without severing" logic)
Per affected asset (four or more alerts in the incident), the engine picks the **least disruptive effective action**:

| Condition | Action | Service kept (assumed) |
|---|---|---|
| Stage 1-2 | Monitor and block sources | 100% |
| Stage 3 | Microsegment (criticality 4+) or rate-limit | 95% / 97% |
| Stage 4+ and a healthy standby peer exists | **Fail over, then isolate** | 100% |
| Stage 4+, no healthy peer, mission-critical, civil or dual-use | **Harden in place**: signed-command-only, mutual-TLS allow-list, token revocation; link stays up | 85% |
| Stage 4+, no peer, low criticality, military only | Isolate | 0% |

Rules enforced by the tests: civil and dual-use assets are never auto-isolated, and mission-critical assets without a standby are never isolated. Harden-in-place and isolate actions are flagged **needs decision authority**. Assets with fewer than four alerts go on a monitor-only watchlist.

### Step 8 - Evaluate against ground truth
Because the data is synthetic, the engine can be scored: incident precision, chain recall, time to detect (from the first attack alert), time to contain, which stages started only after containment ("stages prevented"), and service retained versus a naive "isolate everything affected" baseline.

### Step 9 - Produce outputs
`output/` receives `report.html` (dashboard), `alerts.csv`, `incidents.json`, `containment_plan.csv` and `summary.json`.

---

## 3. Results

### 3.1 Default run (seed 2026, 8,000 alerts, 240 minutes)

| Metric | Result |
|---|---|
| Incidents opened | 3 (one per domain), a 99.96% reduction |
| Chains detected | 3 of 3; precision and recall 100% |
| Chain A / B detected after | 21.0 / 21.8 minutes; stages 4 and 5 prevented |
| Chain C detected after | 90.9 minutes via the fast pass (see 3.3); stages 4 and 5 prevented |
| Containment plan (12 affected assets) | 5 harden-in-place, 3 fail-over-then-isolate, 2 monitor, 1 microsegment, 1 rate-limit; plus 5 watchlist assets |
| Decisions escalated to decision authority | 5 |
| Service retained (modelled) | 95.5% with the graduated plan vs 34.2% if all affected assets were isolated |

### 3.2 Fifty-seed sweep

Run with `run.bat --sweep 50` plus the options shown (seeds 2026 to 2075, 8,000 alerts, 240 minutes).

| Setting | Recall | Precision | False-positive incidents per run | Mean time to detect (min) | Slow chain found by slow-burn pass | Service retained, plan / naive |
|---|---|---|---|---|---|---|
| Default | 100% | 100% | 0.00 | 46.5 | 2% | 95.1% / 31.0% |
| Default, slow-burn off | 100% | 100% | 0.00 | 46.8 | 0% | 95.2% / 33.2% |
| Benign look-alikes off (`--hifi-noise 0`) | 100% | 100% | 0.00 | 62.0 | 100% | 95.5% / 32.6% |
| Look-alikes off **and** slow-burn off | **66.7%** | 100% | 0.00 | 22.7* | 0% | 96.4% / 51.0% |
| Quieter adversary (`--stealth 0.5`) | 100% | 100% | 0.00 | 49.2 | 0% | 95.1% / 35.2% |
| Quieter adversary (`--stealth 0.75`) | 100% | 100% | 0.00 | 49.0 | 2% | 95.3% / 38.5% |
| More look-alikes (`--hifi-noise 0.02`) | 98.7% | 98.0% | 0.06 | 35.4 | 0% | 93.2% / 13.8% |

\*Averaged over detected chains only, so a missed chain does not lengthen it.

### 3.3 What the numbers actually say

1. **Stage correlation works in this model.** Counting distinct kill-chain stages is what separates the three chains from thousands of unrelated alerts.
2. **The slow-burn pass matters when the picture is clean.** With benign look-alikes off, disabling it drops recall to 66.7%, because the slow chain is missed entirely.
3. **Benign noise helped detection by accident.** With default noise, the fast pass caught the slow chain in 98% of runs, because unrelated benign alerts supplied the missing stage diversity. That is the engine being right for the wrong reason. In a real network the same effect can also create false positives (seen at the 2% setting).
4. **Detecting a slow campaign late costs prevention.** In the clean-noise seed-2026 run the slow chain is detected at 140.8 minutes and only Stage 5 is prevented.
5. **Graduated containment keeps far more service than blanket isolation**, within the model's assumptions (Section 6).
6. **Do not over-read the high recall.** The scenario is easy by construction (Section 6).

---

## 4. Interpretation for Blue Team practice

- Build detection around **progression across sensors and stages**, not single severity.
- Prefer **fail over, then isolate**; where no standby exists, **harden in place** and escalate the decision.
- Give slow, credential-based campaigns a **longer correlation memory** with stricter evidence.
- Correlate on **shared assets, identities or flows**, not on stage count alone (the finding in 3.3 point 3).
- Agree **decision authority for dual-use assets before** an incident (Playbook Section 3).

---

## 5. Running the project on Windows

**Requirements:** Windows 10 or 11 (older systems only if a Python 3.8 build is available for them) and **Python 3.8 or newer** from python.org or the Microsoft Store. No other software or packages are needed; the code uses only the Python standard library.

| Step | Action |
|---|---|
| 1 | Extract the folder anywhere. Spaces and `&` in the folder name are handled. |
| 2 | Double-click **`run.bat`**. It finds Python (the `py` launcher first, then `python`), rejects the Microsoft Store stub, checks the version, runs the simulator and opens `output\report.html`. |
| 3 | Optional: open Command Prompt or PowerShell in the folder and run `run.bat --seed 7 --stealth 0.5`, or `run.bat --sweep 50`. |
| 4 | Optional tests: `py -3 -m unittest discover -s tests` |

If a policy blocks `.bat` files, run `py -3 src\main.py` directly. Options: `--alerts`, `--minutes`, `--seed`, `--no-slow-burn`, `--stealth`, `--hifi-noise`, `--sweep N`, `--out`.

The folder name uses a hyphen instead of the colon in "NATO Locked Shields 2026: 5G & Satellite Defense", because Windows does not allow `:` in file or folder names.

---

## 6. Limitations

Please read these before reusing any number from this project.

### 6.1 Data and realism
- **Everything is synthetic and hand-authored.** No real telemetry, exercise data or vendor behaviour is used, and nothing is validated against real Locked Shields data (which is not public).
- **The scenario is easy by construction.** Later-stage attack alerts are high fidelity and clearly separated from noise. The "stealth" option only reduces alert counts and confidence, and even at 0.75 recall stays near 100%. Real adversaries blend in, and real false-positive rates are far higher.
- **Evaluation is partly circular.** The author wrote both the generator and the detector; the 0.50 fidelity threshold sits between noise ranges the author chose. Results show the logic is self-consistent, not that it would generalise.
- **Single generator, 50 seeds, no confidence intervals.** Variance and statistical significance are not reported.

### 6.2 Detection method
- **Stage counting ignores relationships.** The engine does not check whether alerts share assets, identities, flows or network paths. Benign alerts can complete or substitute for a pattern (observed in 3.3).
- **Fixed windows.** 45 and 180 minutes are tuned to a 240-minute exercise; a longer campaign would need different values.
- **No topology or identity graph, no threat intelligence, no learning.**

### 6.3 Containment and service model
- **Service-retained percentages are assumptions** (the `RETAINED` table in `src/config.py`), not measurements. The "isolate everything" baseline is a deliberately blunt comparison.
- **No capacity, latency, routing, RF link-budget or SLA modelling.** Fail-over assumes the standby is identical, healthy and ready.
- **"Stages prevented" is optimistic.** It assumes containment works fully after a fixed decision delay, ignores adversary re-entry and persistence, and has no adaptive Red Team.
- **Decision latencies (3 / 10 / 30 minutes) are guesses.** Human factors, multinational approval chains, language, fatigue and tool friction are not modelled.

### 6.4 Domain coverage
- **Space:** no orbital mechanics, pass windows, RF physics or link cryptography. Space-specific behaviour is labelled generically rather than with a framework ID.
- **5G / Open RAN:** names are generic; no real 3GPP signalling or O-RAN stack is simulated.
- **Technique references** (MITRE ATT&CK IDs) are for orientation and the mapping is approximate.
- **Attack descriptions are deliberately high level.** They describe behaviour and observables, with no exploit detail, which limits their value for Red Team emulation.

### 6.5 Legal, organisational and scale
- **The legal section of the playbook is not legal advice.** Dual-use authority, law-of-armed-conflict questions and data-protection duties vary by nation and need qualified counsel.
- **Scale is simulated as alert volume only.** Nothing models 4,000 defenders, team structure, workload or integration with a real SIEM or SOAR platform.
- **Not an official product** and not endorsed by any NATO body.

### 6.6 Platform testing
- **Developed and tested on Linux with Python 3.13** (12 unit tests pass). The Windows launcher is written to handle the `py` launcher, the Microsoft Store stub and Python version checks, and the Python code uses only portable libraries and UTF-8 file handling, but **it has not been executed on a physical Windows machine** in this project. Treat the Windows claim as "designed for", and report any problem.
- Very old Windows versions (7, 8) depend on which Python builds exist for them.

---

## 7. Suggested next steps

| Idea | Benefit |
|---|---|
| Correlate on shared assets, identities and flows (graph-based) | Removes the "right for the wrong reason" effect |
| Add an adaptive attacker that changes tempo when contained | Tests re-entry and persistence |
| Replace assumed service percentages with measured fail-over drills | Grounds the service numbers |
| Feed real, sanitised exercise logs through the same pipeline | Real validation |
| Add a human-decision latency model and role workloads | Closer to real operations |

---

## 8. Folder contents and reproducibility

| Path | Contents |
|---|---|
| `run.bat` | One-click Windows launcher |
| `src/` | `config.py`, `generate.py`, `triage.py`, `report.py`, `main.py` |
| `tests/test_pipeline.py` | Unit tests |
| `data/` | `scenario_assets.csv`, `attack_chains.csv` |
| `docs/` | Playbook and this report (Markdown and Word) |
| `output/` | Results from the default run (regenerated on every run) |
| `README.md`, `GITHUB_PROFILE_README.md` | Project README and a copy-paste GitHub profile block |

Reproduce the headline run with `run.bat` (seed 2026) and the sweep table with `run.bat --sweep 50` and the options listed in Section 3.2.

## 9. Reference frameworks

MITRE ATT&CK (technique references); Aerospace Corporation SPARTA (space threat taxonomy, used for orientation only); 3GPP TS 33.501 (5G security architecture); CCSDS Space Data Link Security; SLSA and in-toto (software supply-chain assurance); NIST SP 800-61 (incident handling).
