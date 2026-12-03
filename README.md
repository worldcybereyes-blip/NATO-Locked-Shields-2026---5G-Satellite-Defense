Featured project: NATO Locked Shields 2026 - 5G & Satellite Defense

Show Image Show Image Show Image Show Image

A Blue Team Defense Playbook plus a runnable alert-triage simulator for a Locked Shields-style exercise defending dual-use LEO satellite ground stations, a 5G Standalone tactical core and Allied C2 / supply-chain APIs.

Independent educational project. Not affiliated with, endorsed by, or an official product of NATO, the CCDCOE or Locked Shields. All data is synthetic.

Core idea: contain without severing. Reduce ~8,000 alerts to a handful of incidents, then choose the least disruptive effective action so containment does not become an outage.

What it covers
Area	Highlights
Attack chains	Ground-station gateway compromise leading to command spoofing; Open RAN foothold to cross-slice movement and UPF hijack; low-and-slow supply-chain API compromise reaching C2 authentication
Triage and containment	Fidelity filter, two-pass kill-chain correlation (fast and slow-burn), P1-P3 prioritisation, "fail over, then isolate" or "harden in place"
Dual-use coordination	Decision-authority matrix across military operators, civilian engineers, legal and StratCom
Hardening	Zero Trust 5G core, signed and anti-replay telecommands, phishing-resistant identity, verified supply chain, standby resilience
Engineering	Python, standard library only, 12 unit tests, one-click run.bat, HTML dashboard, CSV and JSON outputs
Sample result (synthetic, seed 2026)
8,000 alerts reduced to 3 incidents; all 3 attack chains detected
Fast chains detected in about 21 minutes, before the manipulation and impact stages (in the model)
95.5% of modelled service retained with graduated containment vs 34.2% if every affected asset were isolated
Run it on Windows
Install Python 3.8+ from python.org (tick "Add python.exe to PATH").
Download the repository, open the folder and double-click run.bat.
bat
run.bat --seed 7 --stealth 0.5
run.bat --sweep 50
Honest limitations

All data is synthetic and the scenario is easy by construction, so the near-perfect detection is not a real-world claim. Service-retention numbers are modelling assumptions, and the Windows launcher has not been run on a physical Windows machine. The full list is in the project report (docs/02_Project_Report.md, Section 6).

Repository: github.com/YOUR-USERNAME/NATO-Locked-Shields-2026-5G-Satellite-Defense

Tools and topics: Python, SOC operations, SIEM-style triage, MITRE ATT&CK, incident response, 5G security, satellite and space cybersecurity, Zero Trust, software supply-chain security.
