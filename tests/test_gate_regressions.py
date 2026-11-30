#!/usr/bin/env python3
"""Regression tests for guard failures (stdlib + git only, python -I safe).

Each test states the unsafe behavior it blocks. Guards must fail closed.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SUITE_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = SUITE_ROOT / "scripts"


def run_script(name: str, args: list, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(SCRIPTS / name)] + [str(a) for a in args],
                          cwd=str(cwd or SUITE_ROOT), capture_output=True, text=True,
                          encoding="utf-8", timeout=60,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def write_json(path: Path, obj) -> Path:
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    return path


class Base(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory(prefix="fms_reg_")
        self.addCleanup(self._td.cleanup)
        self.tmp = Path(self._td.name)

    def need(self, make, *args):
        """Create something that not every file system supports, or skip the test."""
        try:
            make(*args)
        except OSError as exc:
            self.skipTest(f"not supported by this file system: {exc}")

    def assertNoTraceback(self, proc):
        self.assertNotIn("Traceback", proc.stderr, proc.stderr)


class LabelBase(Base):
    def evidence(self, scan: str) -> Path:
        ev = self.tmp / "ev"
        ev.mkdir(exist_ok=True)
        (ev / "L1.log").write_text("Build completed\nexit code: 0\n", encoding="utf-8")
        (ev / "L2_axioms.log").write_text("'T' depends on axioms: [propext]\nexit code: 0\n", encoding="utf-8")
        (ev / "L3_fresh.log").write_text("leanchecker --fresh Main: OK\nexit code: 0\n", encoding="utf-8")
        (ev / "rg_scan.log").write_text(scan, encoding="utf-8")
        return ev

    def grade(self, scan: str) -> int:
        return run_script("label_gate.py", ["machine_checked", "--evidence", self.evidence(scan)]).returncode


class TestLabelGate(LabelBase):
    def test_nonzero_or_unclear_scans_are_refused(self):
        for scan in ("10 matches\n", "120 hits\n", "3 matches\n", "Main.lean:4: sorry (tree not clean)\n",
                     "", "0 matches\nMain.lean:4: sorry\n", "0 matches\n2 matches\n",
                     "no exemption was requested\n5 hits\n"):
            with self.subTest(scan=scan):
                self.assertEqual(self.grade(scan), 1)

    def test_explicit_zero_is_accepted(self):
        for scan in ("0 matches\n", "0 hits\n", "total: 0 matches\n"):
            with self.subTest(scan=scan):
                self.assertEqual(self.grade(scan), 0)

    def test_every_hit_needs_its_own_exemption(self):
        one = "EXEMPT: Main.lean:4 comment text only, no axiom\n"
        two = "EXEMPT: Main.lean:9 string literal in a test\n"
        self.assertEqual(self.grade("2 matches\n" + one + two), 0)
        self.assertEqual(self.grade("2 matches\n" + one), 1)
        self.assertEqual(self.grade("2 matches\n" + one + one), 1)
        self.assertEqual(self.grade("1 matches\nEXEMPT: Main.lean:4 ok\n"), 1)

    def test_unknown_label_is_not_granted(self):
        r = run_script("label_gate.py", ["Machine_Checked", "--evidence", self.evidence("0 matches\n")])
        self.assertEqual(r.returncode, 2, r.stdout)
        r = run_script("label_gate.py", ["machine_checked", "--evidence"])
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertNoTraceback(r)


class DispatchBase(Base):
    def setUp(self):
        super().setUp()
        self.new_repo()

    def new_repo(self):
        """Start again with an empty trace and a repository that has one commit."""
        self.n = getattr(self, "n", 0) + 1
        self.trace = self.tmp / f"traces{self.n}.jsonl"
        self.repo = self.tmp / f"repo{self.n}"
        self.repo.mkdir()
        self.git("init", "-q")
        (self.repo / "CLAUDE.md").write_text("rules\n", encoding="utf-8")
        (self.repo / ".gitignore").write_text("*.o\nbuild/\n", encoding="utf-8")
        self.save("base")

    def save(self, msg: str) -> None:
        self.git("add", "-A")
        self.commit(msg)
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args) -> str:
        r = subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def commit(self, msg: str) -> None:
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-q", "-m", msg)

    def dag(self, nodes) -> Path:
        return write_json(self.tmp / "dag.json", {"task": "T", "nodes": nodes})

    def batch(self, dag: Path, *extra) -> list:
        r = run_script("subagent_dispatch.py", ["ready-batch", "--dag", dag, "--trace", self.trace,
                                                "--format", "json", *extra])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return [n["id"] for n in json.loads(r.stdout)["batch"]]

    def packet(self, dag: Path, node: str, sid: str, ok: bool = True):
        out = self.tmp / f"pkt_{node}_{sid}.json"
        r = run_script("subagent_dispatch.py", ["packet", "--dag", dag, "--node", node, "--session-id", sid,
                                                "--trace", self.trace, "--out", out])
        self.assertNoTraceback(r)
        if not ok:
            self.assertNotEqual(r.returncode, 0, r.stdout)
            return None
        self.assertEqual(r.returncode, 0, r.stdout)
        return out

    def merge(self, pkt: Path, result: dict, *, write: bool = True, worktree: bool = True):
        res = write_json(self.tmp / "res.json", result)
        args = ["merge-check", "--packet", pkt, "--result", res, "--trace", self.trace, "--format", "json"]
        if worktree:
            args += ["--worktree", self.repo, "--base", self.base]
        if write:
            args += ["--write-trace", "--dag", self.tmp / "dag.json"]
        r = run_script("subagent_dispatch.py", args)
        self.assertNoTraceback(r)
        return r

    def result(self, node, sid, artifacts, **kw) -> dict:
        return {"node_id": node, "session_id": sid, "status": "success", "claim_tier": "conjectural",
                "evidence": "log", "locators": ["x:1"], "artifacts": artifacts, **kw}

    NODES = [
        {"id": "L1", "role": "prover", "deps": [], "mutable_scope": "proofs/L1/", "statement": "L1"},
        {"id": "L2", "role": "prover", "deps": ["L1"], "mutable_scope": "proofs/L2/", "statement": "L2"},
        {"id": "A1", "role": "auditor", "deps": ["L1"], "mutable_scope": "audits/L1/", "statement": "audit L1"},
    ]

    def prove_l1(self, dag, sid="w-L1"):
        pkt = self.packet(dag, "L1", sid)
        p = self.repo / "proofs" / "L1"
        p.mkdir(parents=True, exist_ok=True)
        (p / "a.lean").write_text(f"-- {sid}\n", encoding="utf-8")
        r = self.merge(pkt, self.result("L1", sid, ["proofs/L1/a.lean"]))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.git("add", ".")
        self.commit("L1")
        self.base = self.git("rev-parse", "HEAD").strip()

    def audit_l1(self, dag, verdict, sid="aud"):
        pkt = self.packet(dag, "A1", sid)
        d = self.repo / "audits" / "L1"
        d.mkdir(parents=True, exist_ok=True)
        (d / "r.md").write_text(verdict, encoding="utf-8")
        return self.merge(pkt, self.result("A1", sid, ["audits/L1/r.md"], audit_verdicts={"L1": verdict}))

    def submit(self, dag, node, sid, path, pkt=None, **kw):
        pkt = pkt or self.packet(dag, node, sid)
        f = self.repo / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(sid + node, encoding="utf-8")
        r = self.merge(pkt, self.result(node, sid, [path], **kw))
        if r.returncode == 0:
            self.save(node)
        return r

    def invalidate(self, scope, reason="a counterexample was found"):
        r = run_script("proof_trace.py", ["invalidate", "--task", "T", "--scope", scope,
                                          "--reason", reason, "--trace", self.trace])
        self.assertEqual(r.returncode, 0, r.stdout)


class TestDispatch(DispatchBase):
    def test_unaudited_proof_never_unlocks_a_dependent_proof(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        self.assertEqual(self.batch(dag), ["A1"])
        self.packet(dag, "L2", "w-L2", ok=False)

    def test_independent_audit_unlocks_and_is_listed_as_verified(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        r = self.audit_l1(dag, "PASSED")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.batch(dag), ["L2"])
        pkt = json.loads(self.packet(dag, "L2", "w-L2").read_text(encoding="utf-8"))
        self.assertEqual(list(pkt["upstream_verified_deps"]), ["L1"])

    def test_producer_cannot_audit_itself(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag, sid="same")
        self.packet(dag, "A1", "same", ok=False)

    def test_missing_or_invalid_audit_verdict_is_refused(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        for verdict in ("MAYBE", ""):
            self.assertEqual(self.audit_l1(dag, verdict).returncode, 1)
        self.assertNotIn("L2", self.batch(dag))

    def test_failed_audit_reopens_the_proof(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        self.assertEqual(self.audit_l1(dag, "FAILED").returncode, 0)
        self.assertIn("L1", self.batch(dag))
        self.assertNotIn("L2", self.batch(dag))
        rep = json.loads(run_script("proof_trace.py", ["report", "--task", "T", "--trace", self.trace,
                                                       "--format", "json"]).stdout)
        self.assertEqual(rep["scopes"]["L1"]["state"], "FAILED")

    def test_audit_of_an_older_version_does_not_count(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        pkt = self.packet(dag, "A1", "aud")
        self.prove_l1(dag, sid="w-L1-v2")
        d = self.repo / "audits" / "L1"
        d.mkdir(parents=True, exist_ok=True)
        (d / "r.md").write_text("x", encoding="utf-8")
        r = self.merge(pkt, self.result("A1", "aud", ["audits/L1/r.md"], audit_verdicts={"L1": "PASSED"}))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertNotIn("L2", self.batch(dag))

    CHAIN = DispatchBase.NODES + [
        {"id": "A2", "role": "auditor", "deps": ["L2"], "mutable_scope": "audits/L2/", "statement": "audit L2"},
        {"id": "L3", "role": "prover", "deps": ["L2"], "mutable_scope": "proofs/L3/", "statement": "L3"},
    ]

    def test_changed_upstream_proof_makes_verified_results_stale(self):
        dag = self.dag(self.CHAIN)
        self.prove_l1(dag)
        self.assertEqual(self.submit(dag, "A1", "a1", "audits/L1/r.md", audit_verdicts={"L1": "PASSED"}).returncode, 0)
        self.assertEqual(self.submit(dag, "L2", "w2", "proofs/L2/a.lean").returncode, 0)
        self.assertEqual(self.submit(dag, "A2", "a2", "audits/L2/r.md", audit_verdicts={"L2": "PASSED"}).returncode, 0)
        self.assertEqual(self.batch(dag), ["L3"])
        self.invalidate("L1")
        self.assertNotIn("L3", self.batch(dag))
        self.packet(dag, "L3", "w3", ok=False)
        # Even a new, audited L1 does not revive an L2 that used the old one.
        self.prove_l1(dag, sid="w-L1-v2")
        self.assertIn("A1", self.batch(dag))  # the new version needs a new audit
        self.assertEqual(self.submit(dag, "A1", "a1b", "audits/L1/r.md", audit_verdicts={"L1": "PASSED"}).returncode, 0)
        batch = self.batch(dag)
        self.assertNotIn("L3", batch)
        self.assertIn("L2", batch)

    def test_dependency_changed_after_packet_is_refused_at_merge(self):
        dag = self.dag(self.CHAIN)
        self.prove_l1(dag)
        self.assertEqual(self.submit(dag, "A1", "a1", "audits/L1/r.md", audit_verdicts={"L1": "PASSED"}).returncode, 0)
        pkt = self.packet(dag, "L2", "w2")
        self.invalidate("L1")
        self.assertEqual(self.submit(dag, "L2", "w2", "proofs/L2/a.lean", pkt=pkt).returncode, 1)

    def test_active_claim_scope_blocks_overlap(self):
        dag = self.dag([
            {"id": "L1", "role": "prover", "mutable_scope": "proofs/L1.lean"},
            {"id": "ALT", "role": "prover", "mutable_scope": "proofs/L1.lean"},
            {"id": "FREE", "role": "prover", "mutable_scope": "proofs/Free.lean"},
        ])
        board = write_json(self.tmp / "board.json",
                           {"entries": [{"id": "L1", "status": "claimed", "claimed_by": "w1"}]})
        self.assertEqual(self.batch(dag, "--board", board), ["FREE"])
        # A claim whose scope is unknown may overlap anything, so nothing is dispatched.
        board = write_json(self.tmp / "board.json",
                           {"entries": [{"id": "OTHER", "status": "claimed", "claimed_by": "w1"}]})
        self.assertEqual(self.batch(dag, "--board", board), [])

    def test_scope_escape_paths_are_refused(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        for art in ("proofs/L1/../../CLAUDE.md", "/etc/passwd", "C:/x", "C:\\x", "..", "proofs/L1x/a", "\\\\host\\x"):
            with self.subTest(art=art):
                r = self.merge(pkt, self.result("L1", "w", [art]), write=False, worktree=False)
                self.assertEqual(r.returncode, 1, r.stdout)

    def test_bad_mutable_scope_is_never_dispatched(self):
        for scope in ("../x", ".", "/abs", "a/../../b"):
            with self.subTest(scope=scope):
                dag = self.dag([{"id": "X", "role": "prover", "mutable_scope": scope}])
                self.assertEqual(self.batch(dag), [])
                self.packet(dag, "X", "w", ok=False)

    def test_unreported_changes_are_found_with_git(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        (self.repo / "CLAUDE.md").write_text("changed\n", encoding="utf-8")
        self.assertEqual(self.merge(pkt, self.result("L1", "w", [])).returncode, 1)
        # Committing the change, or leaving it untracked, must not hide it.
        self.git("add", ".")
        self.commit("sneaky")
        self.assertEqual(self.merge(pkt, self.result("L1", "w", [])).returncode, 1)
        self.git("reset", "-q", "--hard", self.base)
        (self.repo / "new.txt").write_text("x", encoding="utf-8")
        self.assertEqual(self.merge(pkt, self.result("L1", "w", [])).returncode, 1)
        self.assertFalse(self.trace.exists())

    def test_in_scope_but_undeclared_change_is_refused(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        p = self.repo / "proofs" / "L1"
        p.mkdir(parents=True)
        (p / "a.lean").write_text("x", encoding="utf-8")
        self.assertEqual(self.merge(pkt, self.result("L1", "w", [])).returncode, 1)

    def test_write_trace_needs_a_worktree_check(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        r = self.merge(pkt, self.result("L1", "w", []), worktree=False)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertFalse(self.trace.exists())

    @unittest.skipUnless(hasattr(os, "symlink") and os.name != "nt", "needs POSIX symlinks")
    def test_symlink_out_of_scope_is_refused(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        p = self.repo / "proofs" / "L1"
        p.mkdir(parents=True)
        self.need(os.symlink, "../../CLAUDE.md", p / "link.md")
        r = self.merge(pkt, self.result("L1", "w", ["proofs/L1/link.md"]))
        self.assertEqual(r.returncode, 1, r.stdout)


class AutoBase(Base):
    def run_hook(self, body: str, *extra, items=None):
        acc = write_json(self.tmp / "acc.json", {"items": items or [{"id": "A", "value": 5}]})
        hook = self.tmp / "hook.py"
        hook.write_text(body, encoding="utf-8")
        self.trace = self.tmp / "t.jsonl"
        self.rlog = self.tmp / "r.jsonl"
        return run_script("auto_research.py", [
            "run", "--task", "T", "--acceptance", acc, "--trace", self.trace, "--round-log", self.rlog,
            "--execute", f'"{sys.executable}" -I "{hook}"', "--format", "json", *extra])

    def rounds(self):
        return [json.loads(x) for x in self.rlog.read_text(encoding="utf-8").splitlines()]


class TestAutoResearch(AutoBase):
    def test_nonzero_exit_overrides_reported_success(self):
        for report in ("pathlib.Path(p['result_file']).write_text(r)", "print(r)"):
            with self.subTest(report=report):
                r = self.run_hook(
                    "import json,pathlib,sys\n"
                    "p=json.loads(pathlib.Path(sys.argv[1]).read_text())\n"
                    "r=json.dumps({'status':'success','evidence':'ok'})\n"
                    f"{report}\nsys.exit(1)\n", "--rounds", "1")
                self.assertNoTraceback(r)
                adj = [x for x in self.rounds() if x["type"] == "round_adjudication"][-1]
                self.assertIsNone(adj["winner"])
                self.assertEqual(adj["lanes"][0]["status"], "failure")

    def test_missing_executable_is_a_recorded_failure(self):
        acc = write_json(self.tmp / "acc.json", {"items": [{"id": "A"}]})
        rlog = self.tmp / "r.jsonl"
        r = run_script("auto_research.py", ["run", "--task", "T", "--acceptance", acc, "--trace",
                                            self.tmp / "t.jsonl", "--round-log", rlog, "--rounds", "1",
                                            "--execute", "no_such_program_xyz", "--format", "json"])
        self.assertNoTraceback(r)
        self.assertIn("failure", rlog.read_text(encoding="utf-8"))

    FAIL_HOOK = (
        "import json,pathlib,sys\n"
        "p=json.loads(pathlib.Path(sys.argv[1]).read_text())\n"
        "b={'task':p['task'],'scope':p['candidate']['id'],'round':str(p['round'])}\n"
        "with open(p['trace'],'a') as f:\n"
        "  f.write(json.dumps({**b,'event':'trace_start'})+'\\n')\n"
        "  f.write(json.dumps({**b,'event':'trace_done','outcome':'failure','evidence':'e',"
        "'lesson':'unrelated lesson number %d alpha%d' % (p['round'],p['round'])})+'\\n')\n"
        "sys.exit(1)\n")

    def test_recorded_failures_do_not_reset_the_no_progress_breaker(self):
        r = self.run_hook(self.FAIL_HOOK, "--rounds", "6", "--no-progress-limit", "2")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertEqual(json.loads(r.stdout)["status"], "no_progress_breaker")

    def test_stop_loss_removes_the_candidate(self):
        r = self.run_hook(self.FAIL_HOOK, "--rounds", "9", "--no-progress-limit", "0")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        fails = self.trace.read_text(encoding="utf-8").count('"failure"')
        self.assertLessEqual(fails, 3)

    def test_stop_loss_override_needs_a_reason(self):
        for override, rc in (("", 3), ("short", 3), ("route rebuilt with a new lemma", 0)):
            with self.subTest(override=override):
                c = write_json(self.tmp / "c.json", {"task": "T", "candidates": []})
                trace = self.tmp / "sl.jsonl"
                trace.write_text("".join(json.dumps({"task": "T", "scope": "A", "event": "trace_done",
                                                     "outcome": "failure", "lesson": f"lesson {i}"}) + "\n"
                                         for i in range(3)), encoding="utf-8")
                learned = self.tmp / "l.json"
                run_script("auto_research.py", ["learn", "--task", "T", "--trace", trace, "--out", learned])
                acc = write_json(self.tmp / "a.json", {"items": [{"id": "A", "stop_loss_override": override}]})
                run_script("auto_research.py", ["candidates", "--task", "T", "--acceptance", acc, "--trace", trace,
                                                "--learned", learned, "--out", c])
                self.assertEqual(run_script("auto_research.py", ["decide", "--candidates", c]).returncode, rc)


class TestNovelty(Base):
    TABLE = (
        "| 编号 | 路线 | 精确失效步骤 | 教训 |\n|---|---|---|---|\n"
        "| D1 | 用单个非负整系数多项式和正权构造小线性形式，再用公分母清分母 | "
        + "这里是一段很长的失效说明，" * 20 + " | 先比较小值和清分母的代价 |\n"
        "| D2 | Baker 线性型 | 把 e 写成代数数的对数，没有已知表示 | 不要引用流行说法 |\n")

    def check(self, text: str) -> int:
        dead = self.tmp / "dead.md"
        dead.write_text(self.TABLE, encoding="utf-8")
        r = run_script("adjudicate_gate.py", ["novelty-check", "--candidate", text, "--deadends", dead])
        self.assertNoTraceback(r)
        return r.returncode

    def test_table_routes_are_found_despite_long_cells(self):
        self.assertEqual(self.check("用单个非负整系数多项式和正权构造小线性形式，再用公分母清分母"), 1)
        self.assertEqual(self.check("Baker 线性型"), 1)

    def test_light_chinese_rewording_is_found(self):
        self.assertEqual(self.check("取正权，用单个非负整系数多项式构造小线性形式，再清分母"), 1)

    def test_different_route_is_kept(self):
        self.assertEqual(self.check("用椭圆曲线的周期关系研究超越次数"), 0)

    def test_auto_research_uses_the_same_check_and_reports_it(self):
        dead = self.tmp / "dead.md"
        dead.write_text(self.TABLE, encoding="utf-8")
        acc = write_json(self.tmp / "acc.json", {"items": []})
        probes = write_json(self.tmp / "p.json", {"probes": [
            {"id": "DUP", "target": "用单个非负整系数多项式和正权构造小线性形式，再用公分母清分母"},
            {"id": "NEW", "target": "用椭圆曲线的周期关系研究超越次数"}]})
        r = run_script("auto_research.py", ["candidates", "--task", "T", "--acceptance", acc, "--trace",
                                            self.tmp / "none", "--probes", probes, "--deadends", dead,
                                            "--format", "json"])
        doc = json.loads(r.stdout)
        self.assertEqual([c["id"] for c in doc["candidates"]], ["NEW"])
        self.assertEqual([x["id"] for x in doc["filtered"]], ["DUP"])


class TestClaimGate(Base):
    def race(self, jobs):
        procs = [subprocess.Popen([sys.executable, "-I", str(SCRIPTS / "claim_gate.py"), str(self.board),
                                   "claim", e, w], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                 for e, w in jobs]
        return [p.wait(timeout=60) for p in procs]

    def test_concurrent_claims(self):
        n = 12
        self.board = self.tmp / "board.json"
        for attempt in range(4):
            write_json(self.board, {"entries": [{"id": "E", "claimed_by": ""}]})
            self.assertEqual(sorted(self.race([("E", f"w{i}") for i in range(n)])), [0] + [1] * (n - 1))
            write_json(self.board, {"entries": [{"id": f"E{i}", "claimed_by": ""} for i in range(n)]})
            self.assertEqual(self.race([(f"E{i}", f"w{i}") for i in range(n)]), [0] * n)
            owners = [e["claimed_by"] for e in json.loads(self.board.read_text(encoding="utf-8"))["entries"]]
            self.assertEqual(owners, [f"w{i}" for i in range(n)])


class TestOtherGates(Base):
    def test_budget_cannot_be_rolled_back_or_skipped(self):
        led = self.tmp / "b.json"
        caps = ["--rounds", "10", "--tokens", "100", "--seconds", "10", "--cost", "1"]
        self.assertEqual(run_script("budget_enforcer.py", ["init", led, *caps]).returncode, 0)
        self.assertEqual(run_script("budget_enforcer.py", ["consume", led, "--tokens", "50"]).returncode, 0)
        before = led.read_bytes()
        for args in (["consume", led, "--tokens", "-40"], ["consume", led, "--tokens", "nan"],
                     ["consume", led, "--tokens", "inf"], ["consume", led, "--tokens", "abc"],
                     ["consume", led, "--token", "5"], ["comsume", led, "--tokens", "5"],
                     ["init", led, *caps]):
            with self.subTest(args=args[0:1] + args[2:]):
                r = run_script("budget_enforcer.py", args)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertNoTraceback(r)
                self.assertEqual(led.read_bytes(), before)

    def test_dual_verdict_needs_the_producer_session(self):
        def ad(sid):
            return json.dumps({"verdict": "AGREE", "session_id": sid, "locators": ["a:1"]})
        base = ["dual-verdict", "--subject", "S", "--trigger", "T2", "--ad1", ad("a"), "--ad2", ad("b")]
        self.assertEqual(run_script("adjudicate_gate.py", base).returncode, 3)
        self.assertEqual(run_script("adjudicate_gate.py", base + ["--producer-session", "a"]).returncode, 3)
        self.assertEqual(run_script("adjudicate_gate.py", base + ["--producer-session", "p"]).returncode, 0)

    def test_inline_json_is_never_probed_as_a_path(self):
        # Some file systems raise an error when JSON text is checked as a path. A name that is
        # too long raises one everywhere, so this reproduces the problem on any disk.
        def ad(sid):
            return json.dumps({"verdict": "AGREE", "session_id": sid, "locators": ["a:1"], "note": "x" * 5000})
        r = run_script("adjudicate_gate.py", ["dual-verdict", "--subject", "S", "--trigger", "T2", "--ad1", ad("a"),
                                              "--ad2", " " + ad("b"), "--producer-session", "p"])
        self.assertEqual(r.returncode, 0, r.stdout)

    def scaffold(self, consistent, outcome="no_counterexample_in_range"):
        routes = [{"route_id": f"R{i}", "pattern_id": f"Pattern {i}", "unconventional": i == 3,
                   "core_idea": idea, "blocking_lemma": "a concrete lemma", "failure_mode": "a concrete failure",
                   "falsification_test": "a concrete test"}
                  for i, idea in enumerate(("entropy substitution", "tensor slice ranks", "coupled sampling"), 1)]
        q = {"question": "Is the boundary case tight?", "independent_check_cmd": "check", "blind_answer": "yes",
             "consistent": consistent}
        p = write_json(self.tmp / "s.json", {
            "step_back_obstacle": "a sufficiently long obstacle",
            "falsification_first": {"outcome": outcome, "tested_range": "n<=12"},
            "routes": routes, "cove_audit": [q, q, q]})
        return run_script("pattern_triage.py", ["check-scaffold", "--input", p, "--require-audit"]).returncode

    def test_scaffold_needs_consistent_answers_and_no_counterexample(self):
        self.assertEqual(self.scaffold(True), 0)
        for bad in (False, None, "false"):
            self.assertEqual(self.scaffold(bad), 1)
        for outcome in ("counterexample_found", "", None, "unknown"):
            self.assertEqual(self.scaffold(True, outcome), 1)

    def test_step_after_close_reopens_the_scope(self):
        trace = self.tmp / "t.jsonl"
        common = ["--task", "T", "--scope", "L", "--trace", trace]
        run_script("proof_trace.py", ["start", *common])
        run_script("proof_trace.py", ["done", *common, "--outcome", "success", "--evidence", "e"])
        run_script("proof_trace.py", ["step", *common, "--detail", "found an issue"])
        rep = json.loads(run_script("proof_trace.py", ["report", "--task", "T", "--trace", trace,
                                                       "--format", "json"]).stdout)
        self.assertEqual(rep["scopes"]["L"]["state"], "UNFINISHED")
        acc = write_json(self.tmp / "a.json", {"items": [{"id": "L"}]})
        conv = json.loads(run_script("auto_research.py", ["converge", "--task", "T", "--acceptance", acc,
                                                          "--trace", trace, "--format", "json"]).stdout)
        self.assertFalse(conv["converged"])


if __name__ == "__main__":
    unittest.main()
