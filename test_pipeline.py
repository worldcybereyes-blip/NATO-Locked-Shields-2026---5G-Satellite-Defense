"""Self-checks for the triage simulator. Run:  python -m unittest discover -s tests
(works on Windows, macOS and Linux; no third-party packages)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import config as cfg      # noqa: E402
import generate           # noqa: E402
import main as sim        # noqa: E402
import triage             # noqa: E402


class PipelineTests(unittest.TestCase):
    def test_generates_requested_volume(self):
        self.assertEqual(len(generate.generate(8000, 240, 1)), 8000)

    def test_deterministic_for_seed(self):
        a = [(x.ts, x.asset, x.signature) for x in generate.generate(2000, 240, 5)]
        b = [(x.ts, x.asset, x.signature) for x in generate.generate(2000, 240, 5)]
        self.assertEqual(a, b)

    def test_default_scenario_detects_all_chains(self):
        al = generate.generate(8000, 240, 2026)
        inc = triage.correlate(al)
        triage.enrich(inc)
        triage.plan_containment(inc)
        ev = triage.evaluate(al, inc)
        self.assertEqual(ev["chains_detected"], 3)

    def test_mission_critical_without_peer_is_never_isolated(self):
        for seed in range(1, 15):
            al = generate.generate(8000, 240, seed, stealth=0.5)
            inc = triage.correlate(al)
            triage.enrich(inc)
            for p in triage.plan_containment(inc):
                meta = cfg.ASSETS[p["asset"]]
                if meta["crit"] >= 4 and p["action"] == "ISOLATE":
                    self.fail(f"{p['asset']} isolated despite criticality {meta['crit']}")

    def test_civil_and_dual_use_assets_are_never_auto_isolated(self):
        for seed in range(1, 15):
            al = generate.generate(8000, 240, seed, stealth=0.5)
            inc = triage.correlate(al)
            triage.enrich(inc)
            for p in triage.plan_containment(inc):
                if p["domain"] in ("civil", "dual-use"):
                    self.assertNotEqual(p["action"], "ISOLATE", p["asset"])

    def test_plan_keeps_more_service_than_naive_isolation(self):
        al = generate.generate(8000, 240, 2026)
        inc = triage.correlate(al)
        triage.enrich(inc)
        sr = triage.service_retention(triage.plan_containment(inc))
        self.assertGreater(sr["retained_pct_plan"], sr["retained_pct_naive"])

    def test_outputs_are_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim.run(3000, 240, 3, True, Path(tmp))
            for name in ("alerts.csv", "containment_plan.csv", "incidents.json",
                         "summary.json", "report.html"):
                self.assertTrue((Path(tmp) / name).is_file(), name)

    def test_slow_burn_pass_is_needed_when_noise_is_clean(self):
        """With no benign look-alikes, the slow chain is found only by the slow-burn pass."""
        for seed in range(1, 6):
            al = generate.generate(8000, 240, seed, hifi_rate=0.0)
            with_pass = triage.correlate(al, slow_burn=True)
            triage.enrich(with_pass)
            self.assertEqual(triage.evaluate(al, with_pass)["chains_detected"], 3, seed)
            without = triage.correlate(al, slow_burn=False)
            triage.enrich(without)
            self.assertIn("CHAIN-C", triage.evaluate(al, without)["chains_missed"], seed)

    def test_hifi_rate_zero_removes_benign_lookalikes(self):
        al = generate.generate(8000, 240, 11, hifi_rate=0.0)
        benign_hifi = [a for a in al if a.truth == "NOISE" and a.fidelity >= cfg.FIDELITY_THRESHOLD]
        self.assertEqual(benign_hifi, [])
        self.assertEqual(len(al), 8000)

    def test_sweep_reports_expected_keys(self):
        agg = sim.sweep(3, 3000, 240, 1, True, 0.0, 0.007)
        for key in ("recall_pct", "precision_pct", "mean_time_to_detect_min",
                    "mean_service_retained_plan_pct", "slow_chain_found_by_slow_burn_pct"):
            self.assertIn(key, agg)
        self.assertEqual(agg["runs"], 3)

    def test_project_paths_are_valid_on_windows(self):
        """File and folder names must not contain characters Windows forbids, and no name may end
        in a space or dot. (Checks every path in the project folder, including the folder itself.)"""
        forbidden = set('<>:"|?*')
        names = [ROOT.name] + [p.name for p in ROOT.rglob("*") if "__pycache__" not in p.parts]
        for name in names:
            self.assertFalse(forbidden & set(name), name)
            self.assertFalse(name.endswith((" ", ".")) and name not in (".", ".."), name)

    def test_batch_launcher_uses_crlf_and_ascii(self):
        raw = (ROOT / "run.bat").read_bytes()
        raw.decode("ascii")                       # raises if any non-ASCII byte slipped in
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))


if __name__ == "__main__":
    unittest.main()
