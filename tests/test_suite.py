#!/usr/bin/env python3
"""Zero-dependency unittest suite for Frontier Math Suite v3.3 scripts (python -I safe)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SUITE_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = SUITE_ROOT / "scripts"
PATTERNS_MD = SUITE_ROOT / "notes" / "breakthrough-patterns.md"


def run_script(script_name: str, args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, "-I", str(SCRIPTS / script_name)] + args
    return subprocess.run(cmd, cwd=str(cwd or SUITE_ROOT), capture_output=True, text=True, timeout=30)


class TestGuardAndAutonomyScripts(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fms_test_"))

    def test_prefix_freeze_byte_exact_crlf_detection(self):
        p = self.tmp / "prefix.txt"
        p.write_bytes(b"line1\nline2\n")
        r1 = run_script("prefix_freeze.py", ["freeze", str(p)])
        self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
        r2 = run_script("prefix_freeze.py", ["check", str(p)])
        self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
        # Switching LF -> CRLF breaks byte-exact cache prefix and must fail check.
        p.write_bytes(b"line1\r\nline2\r\n")
        r3 = run_script("prefix_freeze.py", ["check", str(p)])
        self.assertEqual(r3.returncode, 1, r3.stdout + r3.stderr)

    def test_label_gate_blocks_custom_axioms_errors_and_fake_fresh(self):
        ev = self.tmp / "ev"
        ev.mkdir()
        (ev / "L1.log").write_text("Build completed successfully (0 errors)\nexit code: 0\n", encoding="utf-8")
        (ev / "L2_axioms.log").write_text("'Main.thm' depends on axioms: [propext, Classical.choice]\nexit code: 0\n", encoding="utf-8")
        (ev / "L3_fresh.log").write_text("lake env leanchecker --fresh Main: OK\nexit code: 0\n", encoding="utf-8")
        (ev / "rg_scan.log").write_text("0 matches\n", encoding="utf-8")
        ok = run_script("label_gate.py", ["machine_checked", "--evidence", str(ev)])
        self.assertEqual(ok.returncode, 0, ok.stdout)

        # Custom axiom without sorryAx must be downgraded.
        (ev / "L2_axioms.log").write_text("'Main.thm' depends on axioms: [propext, my_custom_rh]\nexit code: 0\n", encoding="utf-8")
        bad_ax = run_script("label_gate.py", ["machine_checked", "--evidence", str(ev)])
        self.assertEqual(bad_ax.returncode, 1, bad_ax.stdout)

        # Restore L2, break L1 with build error -> must downgrade.
        (ev / "L2_axioms.log").write_text("'Main.thm' depends on axioms: [propext]\nexit code: 0\n", encoding="utf-8")
        (ev / "L1.log").write_text("Main.lean:12:4: error: unknown identifier\nexit code: 0\n", encoding="utf-8")
        bad_l1 = run_script("label_gate.py", ["machine_checked", "--evidence", str(ev)])
        self.assertEqual(bad_l1.returncode, 1, bad_l1.stdout)

        # Restore L1, put negation trick in L3 -> must downgrade.
        (ev / "L1.log").write_text("Build completed\nexit code: 0\n", encoding="utf-8")
        (ev / "L3_fresh.log").write_text("WARNING: --fresh skipped in fast mode\nexit code: 0\n", encoding="utf-8")
        bad_l3 = run_script("label_gate.py", ["machine_checked", "--evidence", str(ev)])
        self.assertEqual(bad_l3.returncode, 1, bad_l3.stdout)

        # Empty CERTIFICATE must downgrade verified_by_computation.
        (ev / "CERTIFICATE").write_text("   \n", encoding="utf-8")
        (ev / "RERUN.txt").write_text("python verify.py\n", encoding="utf-8")
        bad_comp = run_script("label_gate.py", ["verified_by_computation", "--evidence", str(ev)])
        self.assertEqual(bad_comp.returncode, 1, bad_comp.stdout)

    def test_proof_trace_chronological_and_invalidate_cascade(self):
        trace = self.tmp / "proof_traces.jsonl"
        acc = self.tmp / "acc.json"
        acc.write_text(json.dumps({"task": "T1", "items": [{"id": "L1"}, {"id": "L2"}]}), encoding="utf-8")

        self.assertEqual(run_script("proof_trace.py", [
            "start", "--task", "T1", "--scope", "L1", "--trace", str(trace)
        ]).returncode, 0)
        self.assertEqual(run_script("proof_trace.py", [
            "step", "--task", "T1", "--scope", "L1", "--detail", "assumed smooth boundary",
            "--assumption", "C2 boundary", "--because", "standard regularity",
            "--would-change-if", "fractal curve counterexample", "--trace", str(trace)
        ]).returncode, 0)
        self.assertEqual(run_script("proof_trace.py", [
            "done", "--task", "T1", "--scope", "L1", "--outcome", "success",
            "--evidence", "lean:L1", "--trace", str(trace)
        ]).returncode, 0)
        # Invalidate assumption -> L1 must no longer stay DONE-SUCCESS!
        inv = run_script("proof_trace.py", [
            "invalidate", "--task", "T1", "--assumption", "C2 boundary",
            "--reason", "target curve can be non-rectifiable", "--trace", str(trace)
        ])
        self.assertEqual(inv.returncode, 0, inv.stdout)
        rep = run_script("proof_trace.py", [
            "report", "--task", "T1", "--acceptance", str(acc),
            "--trace", str(trace), "--format", "json"
        ])
        self.assertEqual(rep.returncode, 0)
        data = json.loads(rep.stdout)
        self.assertEqual(data["scopes"]["L1"]["state"], "FAILED")
        gaps = json.loads(run_script("proof_trace.py", [
            "gaps", "--task", "T1", "--acceptance", str(acc),
            "--trace", str(trace), "--format", "json"
        ]).stdout)
        cats = {g["scope"]: g["category"] for g in gaps["gaps"]}
        self.assertEqual(cats.get("L1"), "FAILED")
        self.assertEqual(cats.get("L2"), "NOT-STARTED")

    def test_pattern_triage_match_and_scaffold_validation(self):
        m = run_script("pattern_triage.py", [
            "match", "--blocker", "iterative recursion loses exponential factor and averaging collapses",
            "--patterns", str(PATTERNS_MD), "--format", "json"
        ])
        self.assertEqual(m.returncode, 0, m.stdout + m.stderr)
        matches = json.loads(m.stdout)["matches"]
        self.assertIn("Pattern 2", [x["id"] for x in matches])

        sc_path = self.tmp / "scaffold.json"
        sc = run_script("pattern_triage.py", [
            "scaffold", "--task", "T1", "--statement", "Prove bound B",
            "--blocker", "exponential divergence in recursion",
            "--patterns", str(PATTERNS_MD), "--out", str(sc_path)
        ])
        self.assertEqual(sc.returncode, 0, sc.stdout)
        # Unfilled scaffold must be rejected.
        bad = run_script("pattern_triage.py", ["check-scaffold", "--input", str(sc_path), "--require-audit"])
        self.assertEqual(bad.returncode, 1)

        # Populate valid orthogonal scaffold -> must pass.
        doc = json.loads(sc_path.read_text(encoding="utf-8"))
        doc["falsification_first"] = {"tested_range": "n<=12 via mpmath", "outcome": "no_counterexample_in_range"}
        doc["conclusion"] = "entropy inequality closes the constant factor"
        ideas = [
            ("Substitute Shannon entropy for set cardinality", "Prove subadditivity on independent copies",
             "Distribution loses torsion condition", "Check n=2 on F2^3"),
            ("Lift incidence relation to low-degree slice rank tensor", "Bound polynomial degree below dimension/3",
             "Rank constant too weak in small characteristic", "Eval slice rank on Z3^2"),
            ("Couple p-biased sampling directly with weight decay", "Close geometric decay threshold step",
             "Coupling error accumulates geometrically", "Monte Carlo test p=0.2"),
        ]
        for r, (idea, lemma, fail, ftest) in zip(doc["routes"], ideas):
            r["core_idea"] = idea
            r["blocking_lemma"] = lemma
            r["failure_mode"] = fail
            r["falsification_test"] = ftest
        doc["cove_audit"] = [
            {"question": "Does subadditivity hold without torsion?", "independent_check_cmd": "python check_torsion.py", "blind_answer": "Requires 2-torsion", "consistent": True},
            {"question": "Is n=1 boundary tight?", "independent_check_cmd": "python check_n1.py", "blind_answer": "Equality holds at n=1", "consistent": True},
            {"question": "Are edge constants explicit?", "independent_check_cmd": "python check_const.py", "blind_answer": "4K^2 verified", "consistent": True},
        ]
        sc_path.write_text(json.dumps(doc), encoding="utf-8")
        good = run_script("pattern_triage.py", ["check-scaffold", "--input", str(sc_path), "--require-audit"])
        self.assertEqual(good.returncode, 0, good.stdout)

    def test_adjudicate_gate_isolation_queue_and_novelty(self):
        q = self.tmp / "escalation-queue.jsonl"
        ad1 = self.tmp / "ad1.json"
        ad2 = self.tmp / "ad2.json"
        ad1.write_text(json.dumps({
            "verdict": "AGREE", "session_id": "sess-a", "model_family": "claude",
            "locators": ["proofs/Main.lean:L42"]
        }), encoding="utf-8")
        # Same session_id -> isolation breach -> fail-closed CONSERVATIVE_DEFAULT (exit 3) + queue write.
        ad2.write_text(json.dumps({
            "verdict": "AGREE", "session_id": "sess-a", "model_family": "gpt",
            "locators": ["proofs/Main.lean:L42"]
        }), encoding="utf-8")
        r_fail = run_script("adjudicate_gate.py", [
            "dual-verdict", "--subject", "MainThm", "--trigger", "T1",
            "--ad1", str(ad1), "--ad2", str(ad2), "--queue", str(q)
        ])
        self.assertEqual(r_fail.returncode, 3, r_fail.stdout)
        qlist = json.loads(run_script("adjudicate_gate.py", [
            "queue-list", "--queue", str(q), "--open", "--format", "json"
        ]).stdout)["entries"]
        self.assertEqual(len(qlist), 1)

        # Resolve append-only, then test clean isolated cross-family AGREE+AGREE -> exit 0.
        eid = qlist[0]["entry_id"]
        self.assertEqual(run_script("adjudicate_gate.py", [
            "queue-resolve", "--queue", str(q), "--entry-id", eid, "--status", "annotated:approved"
        ]).returncode, 0)
        qopen = json.loads(run_script("adjudicate_gate.py", [
            "queue-list", "--queue", str(q), "--open", "--format", "json"
        ]).stdout)["entries"]
        self.assertEqual(len(qopen), 0)

        ad2.write_text(json.dumps({
            "verdict": "AGREE", "session_id": "sess-b", "model_family": "gpt",
            "locators": ["proofs/Main.lean:L42"]
        }), encoding="utf-8")
        r_ok = run_script("adjudicate_gate.py", [
            "dual-verdict", "--subject", "MainThm", "--trigger", "T2",
            "--ad1", str(ad1), "--ad2", str(ad2), "--producer-session", "sess-prod",
            "--require-cross-family"
        ])
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout)

        # Novelty check against deadends.md
        dead = self.tmp / "deadends.md"
        dead.write_text("- Fourier density increment collapses exponentially on F_3^n cap sets\n", encoding="utf-8")
        dup = run_script("adjudicate_gate.py", [
            "novelty-check", "--candidate", "density increment Fourier collapses exponentially on cap sets F_3^n",
            "--deadends", str(dead), "--threshold", "0.55"
        ])
        self.assertEqual(dup.returncode, 1, dup.stdout)
        nov = run_script("adjudicate_gate.py", [
            "novelty-check", "--candidate", "polynomial slice rank upper bound via representation symmetry",
            "--deadends", str(dead), "--threshold", "0.55"
        ])
        self.assertEqual(nov.returncode, 0, nov.stdout)

    def test_auto_research_no_false_converge_parallel_run_budget_and_breaker(self):
        trace = self.tmp / "traces.jsonl"
        acc = self.tmp / "acc.json"
        acc.write_text(json.dumps({
            "task": "T99",
            "items": [{"id": "A", "value": 5, "cost": 1}, {"id": "B", "value": 4, "cost": 1}]
        }), encoding="utf-8")

        # Empty trace must NEVER falsely converge.
        conv0 = json.loads(run_script("auto_research.py", [
            "converge", "--task", "T99", "--acceptance", str(acc),
            "--trace", str(trace), "--format", "json"
        ]).stdout)
        self.assertFalse(conv0["converged"])
        self.assertEqual(conv0["never_started"], 2)

        # Hook script in directory WITH SPACES to validate Windows shlex path handling.
        hook_dir = self.tmp / "dir with spaces"
        hook_dir.mkdir()
        hook = hook_dir / "mock_hook.py"
        pt_script = str(SCRIPTS / "proof_trace.py")
        hook.write_text(
            "import json, subprocess, sys\n"
            "from pathlib import Path\n"
            "pt = sys.argv[1]\n"
            "plan = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))\n"
            "cid = plan['candidate']['id']\n"
            "subprocess.run([sys.executable, '-I', pt, 'start', '--task', plan['task'], '--scope', cid, '--trace', plan['trace']], check=True)\n"
            "subprocess.run([sys.executable, '-I', pt, 'done', '--task', plan['task'], '--scope', cid, '--outcome', 'success', '--evidence', 'ok:' + cid, '--trace', plan['trace']], check=True)\n"
            "Path(plan['result_file']).write_text(json.dumps({'status': 'success', 'evidence': 'ok:' + cid, 'tokens': 100, 'cost': 0.05}), encoding='utf-8')\n",
            encoding="utf-8"
        )
        cmd_str = f'"{sys.executable}" -I "{hook}" "{pt_script}"'
        rlog = self.tmp / "rounds.jsonl"
        handoff = self.tmp / "HANDOFF.md"
        ledger = self.tmp / "budget.json"
        self.assertEqual(run_script("budget_enforcer.py", [
            "init", str(ledger), "--rounds", "10", "--tokens", "5000", "--seconds", "120", "--cost", "5.0"
        ]).returncode, 0)

        run_ok = run_script("auto_research.py", [
            "run", "--task", "T99", "--acceptance", str(acc), "--trace", str(trace),
            "--round-log", str(rlog), "--rounds", "3", "--lanes", "2", "--parallel",
            "--budget", str(ledger), "--handoff", str(handoff),
            "--execute", cmd_str, "--format", "json"
        ])
        self.assertEqual(run_ok.returncode, 0, run_ok.stdout + run_ok.stderr)
        res_json = json.loads(run_ok.stdout)
        self.assertEqual(res_json["status"], "converged")
        self.assertTrue(handoff.is_file())
        rtypes = [json.loads(l)["type"] for l in rlog.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertIn("round_adjudication", rtypes)

        # Test 90% budget switch -> exit 4.
        ledger_hot = self.tmp / "budget_hot.json"
        ledger_hot.write_text(json.dumps({
            "caps": {"rounds": 10, "tokens": 1000, "seconds": 120, "cost": 1.0},
            "used": {"rounds": 9, "tokens": 100, "seconds": 1, "cost": 0.1},
        }), encoding="utf-8")
        trace2 = self.tmp / "traces2.jsonl"
        handoff2 = self.tmp / "HANDOFF2.md"
        run_90 = run_script("auto_research.py", [
            "run", "--task", "T100", "--acceptance", str(acc), "--trace", str(trace2),
            "--round-log", str(self.tmp / "r2.jsonl"), "--budget", str(ledger_hot),
            "--handoff", str(handoff2), "--format", "json"
        ])
        self.assertEqual(run_90.returncode, 4, run_90.stdout)
        self.assertEqual(json.loads(run_90.stdout)["status"], "budget_90pct_switch")

        # Test no-progress circuit breaker -> exit 4.
        noop_hook = self.tmp / "noop.py"
        noop_hook.write_text("import sys; sys.exit(1)\n", encoding="utf-8")
        run_np = run_script("auto_research.py", [
            "run", "--task", "T101", "--acceptance", str(acc), "--trace", str(self.tmp / "t3.jsonl"),
            "--round-log", str(self.tmp / "r3.jsonl"), "--rounds", "5", "--no-progress-limit", "2",
            "--execute", f'"{sys.executable}" -I "{noop_hook}"', "--format", "json"
        ])
        self.assertEqual(run_np.returncode, 4, run_np.stdout)
        self.assertEqual(json.loads(run_np.stdout)["status"], "no_progress_breaker")

    def test_board_claim_event_and_frontier_smoke(self):
        board = self.tmp / "board.json"
        board.write_text(json.dumps({"entries": [{"id": "E1", "status": "unclaimed", "claimed_by": ""}]}), encoding="utf-8")
        self.assertEqual(run_script("claim_gate.py", [str(board), "claim", "E1", "agentA"]).returncode, 0)
        self.assertEqual(run_script("claim_gate.py", [str(board), "claim", "E1", "agentB"]).returncode, 1)
        events = self.tmp / "events.jsonl"
        self.assertEqual(run_script("event_append.py", [str(events), "failed", "agentA", "E1", "bad verb"]).returncode, 1)
        self.assertEqual(run_script("event_append.py", [str(events), "proposed", "agentA", "E1", "claimed entry"]).returncode, 0)
        self.assertEqual(run_script("frontier.py", [str(board), "--out", str(self.tmp / "frontier.json")]).returncode, 0)

    def test_learn_stop_loss_and_plateau_bold_boost_with_deadend_filter(self):
        trace = self.tmp / "t_sl.jsonl"
        for rnd in ("1", "2"):
            self.assertEqual(run_script("proof_trace.py", [
                "start", "--task", "TSL", "--scope", "Main", "--round", rnd, "--trace", str(trace)
            ]).returncode, 0)
            self.assertEqual(run_script("proof_trace.py", [
                "done", "--task", "TSL", "--scope", "Main", "--round", rnd, "--outcome", "failure",
                "--evidence", "lean:err", "--lesson", "same Fourier overlap bound diverges on boundary",
                "--trace", str(trace)
            ]).returncode, 0)
        learned_out = self.tmp / "learned.json"
        lres = run_script("auto_research.py", [
            "learn", "--task", "TSL", "--trace", str(trace), "--out", str(learned_out), "--format", "json"
        ])
        self.assertEqual(lres.returncode, 0)
        ldoc = json.loads(lres.stdout)
        self.assertTrue(ldoc["plateau_detected"])
        self.assertTrue(ldoc["learned"]["Main"]["stop_loss_triggered"])

        acc = self.tmp / "acc_sl.json"
        acc.write_text(json.dumps({"task": "TSL", "items": [{"id": "Main", "value": 4, "cost": 1}]}), encoding="utf-8")
        probes = self.tmp / "probes.json"
        probes.write_text(json.dumps({"probes": [
            {"id": "P_dup", "target": "Fourier overlap bound boundary retry", "rationale": "Fourier overlap bound diverges", "bold": True},
            {"id": "P_bold", "target": "Slice rank lifting over F_q^n", "rationale": "Orthogonal algebraic tensor route", "bold": True},
        ]}), encoding="utf-8")
        dead = self.tmp / "dead.md"
        dead.write_text("- Fourier overlap bound diverges on boundary configurations\n", encoding="utf-8")

        c_out = self.tmp / "cands.json"
        cres = run_script("auto_research.py", [
            "candidates", "--task", "TSL", "--acceptance", str(acc), "--trace", str(trace),
            "--learned", str(learned_out), "--probes", str(probes), "--deadends", str(dead),
            "--out", str(c_out), "--format", "json"
        ])
        self.assertEqual(cres.returncode, 0)
        cdoc = json.loads(cres.stdout)
        ids = {c["id"]: c for c in cdoc["candidates"]}
        self.assertNotIn("P_dup", ids)
        self.assertIn("P_bold", ids)
        self.assertGreaterEqual(ids["P_bold"]["value"], 4)
        self.assertTrue(ids["Main"]["stop_loss_switch"])

    def test_suite_integrity_links_versions_and_12_patterns(self):
        # Verify all 12 patterns parse cleanly from breakthrough-patterns.md.
        res = run_script("pattern_triage.py", [
            "match", "--blocker", "equivalent companion entropy rank symmetric overlap certificate translate",
            "--patterns", str(PATTERNS_MD), "--top", "12", "--format", "json"
        ])
        self.assertEqual(res.returncode, 0)
        ids = {m["id"] for m in json.loads(res.stdout)["matches"]}
        self.assertEqual(len(ids), 12)

        # Verify all 9 skills carry version 3.3.1 and valid relative links.
        import re
        skills_dir = SUITE_ROOT / "skills"
        skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
        self.assertEqual(len(skill_dirs), 9)
        for sd in skill_dirs:
            sk = sd / "SKILL.md"
            txt = sk.read_text(encoding="utf-8")
            self.assertIn('version: "3.3.1"', txt, f"{sk} missing version 3.3.1")
            for rel in re.findall(r"(?:references/[\w.\-]+|\.\./\.\./notes/[\w.\-]+|\.\./math-[\w-]+/SKILL\.md)", txt):
                target = (sd / rel).resolve()
                self.assertTrue(target.is_file(), f"Broken link in {sk}: {rel} -> {target}")

    def test_subagent_dispatch_dag_conflict_packet_and_merge_gate(self):
        dag = self.tmp / "dag.json"
        trace = self.tmp / "traces.jsonl"
        dag.write_text(json.dumps({
            "task": "PaperRelay",
            "nodes": [
                {"id": "L1", "role": "prover", "deps": [], "mutable_scope": "proofs/Generated/L1.lean",
                 "statement": "Prove L1", "priority": 9},
                {"id": "L1_alt", "role": "prover", "deps": [], "mutable_scope": "proofs/Generated/L1.lean",
                 "statement": "Alt L1 touching same file", "priority": 5},
                {"id": "L2", "role": "falsifier", "deps": [], "mutable_scope": "certsearch/f2/",
                 "statement": "Test small bounds", "priority": 8},
                {"id": "V1", "role": "verifier", "deps": ["L1"], "mutable_scope": "verification/L1/",
                 "statement": "Verify L1 L1-L4", "priority": 9},
            ],
        }), encoding="utf-8")

        rb1 = json.loads(run_script("subagent_dispatch.py", [
            "ready-batch", "--dag", str(dag), "--trace", str(trace), "--max-workers", "4", "--format", "json"
        ]).stdout)
        batch_ids = [n["id"] for n in rb1["batch"]]
        self.assertEqual(batch_ids, ["L1", "L2"])
        deferred_reasons = {d["id"]: d["reason"] for d in rb1["deferred"]}
        self.assertIn("conflicts with 'L1'", deferred_reasons["L1_alt"])

        pref = self.tmp / "prefix.txt"
        pref.write_bytes(b"frozen prompt\n")
        ledger = self.tmp / "budget.json"
        run_script("budget_enforcer.py", ["init", str(ledger), "--rounds", "20", "--tokens", "10000", "--seconds", "600", "--cost", "10"])
        pkt_path = self.tmp / "pkt_L1.json"
        self.assertEqual(run_script("subagent_dispatch.py", [
            "packet", "--dag", str(dag), "--node", "L1", "--session-id", "w-L1",
            "--trace", str(trace), "--budget-ledger", str(ledger), "--prefix-file", str(pref),
            "--out", str(pkt_path)
        ]).returncode, 0)
        pkt = json.loads(pkt_path.read_text(encoding="utf-8"))
        self.assertTrue(len(pkt["frozen_prefix_sha256"]) == 64)
        self.assertEqual(pkt["budget_slice"]["rounds"], 5.0)

        # Reject out-of-scope write (paper.tex) and Tier-A self-labeling by prover.
        bad_res = self.tmp / "bad_res.json"
        bad_res.write_text(json.dumps({
            "node_id": "L1", "session_id": "w-L1", "role": "prover",
            "status": "success", "claim_tier": "machine_checked",
            "evidence": "lake build ok", "locators": ["proofs/Generated/L1.lean:L10"],
            "artifacts": ["paper.tex"],
        }), encoding="utf-8")
        mc_bad = run_script("subagent_dispatch.py", [
            "merge-check", "--packet", str(pkt_path), "--result", str(bad_res), "--format", "json"
        ])
        self.assertEqual(mc_bad.returncode, 1)
        issues = " | ".join(json.loads(mc_bad.stdout)["issues"])
        self.assertIn("cannot self-assign Tier-A", issues)
        self.assertIn("out-of-scope artifact write", issues)

        # A valid prover result, checked against git, is recorded and unlocks only its verifier (V1).
        repo = self.tmp / "repo"
        repo.mkdir()

        def git(*args):
            r = subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout.strip()

        git("init", "-q")
        git("commit", "-q", "--allow-empty", "-m", "base")
        base = git("rev-parse", "HEAD")
        (repo / "proofs" / "Generated").mkdir(parents=True)
        (repo / "proofs" / "Generated" / "L1.lean").write_text("-- L1\n", encoding="utf-8")
        good_res = self.tmp / "good_res.json"
        good_res.write_text(json.dumps({
            "node_id": "L1", "session_id": "w-L1", "role": "prover",
            "status": "success", "claim_tier": "conjectural",
            "evidence": "proofs/Generated/L1.lean compiles locally",
            "locators": ["proofs/Generated/L1.lean:L12"],
            "artifacts": ["proofs/Generated/L1.lean"],
        }), encoding="utf-8")
        mc_ok = run_script("subagent_dispatch.py", [
            "merge-check", "--packet", str(pkt_path), "--result", str(good_res),
            "--trace", str(trace), "--write-trace", "--round", "1",
            "--dag", str(dag), "--worktree", str(repo), "--base", base
        ])
        self.assertEqual(mc_ok.returncode, 0, mc_ok.stdout)

        rb2 = json.loads(run_script("subagent_dispatch.py", [
            "ready-batch", "--dag", str(dag), "--trace", str(trace), "--max-workers", "4", "--format", "json"
        ]).stdout)
        self.assertIn("V1", [n["id"] for n in rb2["batch"]])


if __name__ == "__main__":
    unittest.main()
