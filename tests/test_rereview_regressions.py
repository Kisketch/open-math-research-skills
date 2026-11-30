#!/usr/bin/env python3
"""Regression tests for the problems found by the second independent review.

Each class names the findings it covers. Where a check could refuse too much, there is
also a test for valid input that must still pass.
"""
import hashlib
import importlib.util
import json
import os
import struct
import subprocess
import sys
import threading
import time
import unittest

import test_gate_regressions as reg

run_script, write_json = reg.run_script, reg.write_json


def load_module(name: str):
    spec = importlib.util.spec_from_file_location(name, reg.SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestDuplicateKeys(reg.DispatchBase):
    """Finding 1: JSON that gives the same key twice has no clear meaning."""

    def raw_merge(self, pkt, raw):
        res = self.tmp / "raw.json"
        res.write_text(raw, encoding="utf-8")
        return run_script("subagent_dispatch.py", [
            "merge-check", "--packet", pkt, "--result", res, "--trace", self.trace, "--dag", self.tmp / "dag.json",
            "--worktree", self.repo, "--base", self.base, "--write-trace"])

    def test_results_dags_boards_and_traces(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        pkt = self.packet(dag, "A1", "a1")
        good = json.dumps(self.result("A1", "a1", [], audit_verdicts={"L1": "PASSED"}))
        r = self.raw_merge(pkt, good.replace('{"L1": "PASSED"}', '{"L1": "FAILED", "L1": "PASSED"}'))
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertNotIn("L2", self.batch(dag))
        self.assertEqual(self.raw_merge(pkt, good).returncode, 0)
        dag.write_text('{"task": "T", "nodes": [{"id": "P", "role": "prover", "role": "literature"}]}', encoding="utf-8")
        args = ["ready-batch", "--dag", dag, "--trace", self.trace]
        self.assertEqual(run_script("subagent_dispatch.py", args).returncode, 2)
        dag = self.dag([{"id": "P"}])
        board = self.tmp / "b.json"
        board.write_text('{"entries": [{"id": "P", "claimed_by": "w", "claimed_by": ""}]}', encoding="utf-8")
        self.assertEqual(run_script("subagent_dispatch.py", [*args, "--board", board]).returncode, 2)
        self.assertEqual(run_script("claim_gate.py", [board, "claim", "P", "x"]).returncode, 2)
        with open(self.trace, "a", encoding="utf-8") as f:
            f.write('{"task":"T","scope":"L1","event":"trace_done","outcome":"failure","outcome":"success"}\n')
        self.assertEqual(run_script("proof_trace.py", ["gaps", "--task", "T", "--trace", self.trace]).returncode, 2)

    def test_verdicts_and_ledgers(self):
        ad1 = '{"verdict":"AGREE","locators":["a:1"],"session_id":"x1"}'
        ad2 = '{"verdict":"DISAGREE","locators":["a:1"],"session_id":"x2","verdict":"AGREE"}'
        r = run_script("adjudicate_gate.py", ["dual-verdict", "--subject", "S", "--trigger", "T1", "--ad1", ad1,
                                              "--ad2", ad2, "--producer-session", "p"])
        self.assertEqual(r.returncode, 3, r.stdout)
        led = self.tmp / "led.json"
        led.write_text('{"caps":{"rounds":5,"tokens":10,"seconds":5,"cost":1,"tokens":99999},'
                       '"used":{"rounds":0,"tokens":50,"seconds":0,"cost":0}}', encoding="utf-8")
        self.assertEqual(run_script("budget_enforcer.py", ["check", led]).returncode, 2)


class TestNodeBinding(reg.DispatchBase):
    """Finding 2: a result answers the node as it was when the packet was made."""

    EDITS = {"statement": "for ALL n", "checker_cmd": "true", "blocker": "new", "deps": ["D"],
             "role": "explorer", "mutable_scope": "proofs/", "note": "any other field"}

    def node(self, **edits):
        return [{"id": "P", "role": "prover", "mutable_scope": "proofs/P/", "statement": "for SOME n",
                 "checker_cmd": "check", **edits},
                {"id": "D", "role": "literature", "mutable_scope": "lit/"},
                {"id": "V", "role": "verifier", "deps": ["P"], "mutable_scope": "v/"},
                {"id": "C", "role": "prover", "deps": ["P"], "mutable_scope": "c/"}]

    def test_editing_the_node_refuses_an_old_packet(self):
        for field, value in self.EDITS.items():
            with self.subTest(field):
                self.new_repo()
                pkt = self.packet(self.dag(self.node()), "P", "s1")
                self.dag(self.node(**{field: value}))
                self.assertEqual(self.merge(pkt, self.result("P", "s1", [])).returncode, 1)
                self.dag(self.node(priority=9, cost=2))  # scheduling only
                self.assertEqual(self.merge(pkt, self.result("P", "s1", [])).returncode, 0)

    def test_editing_the_node_makes_finished_and_audited_work_stale(self):
        for field, value in self.EDITS.items():
            with self.subTest(field):
                self.new_repo()
                dag = self.dag(self.node())
                self.assertEqual(self.submit(dag, "P", "s1", "proofs/P/a").returncode, 0)
                self.assertEqual(self.submit(dag, "V", "s2", "v/r", audit_verdicts={"P": "PASSED"}).returncode, 0)
                self.assertIn("C", self.batch(dag))
                pkt = self.packet(dag, "C", "s3")
                self.dag(self.node(**{field: value}))
                self.assertNotIn("C", self.batch(dag))
                self.assertEqual(self.submit(dag, "C", "s3", "c/a", pkt=pkt).returncode, 1)
                self.dag(self.node(priority=9))
                self.assertIn("C", self.batch(dag))

    def test_edited_packet_text_is_refused(self):
        pkt = json.loads(self.packet(self.dag(self.node()), "P", "s1").read_text(encoding="utf-8"))
        for change in ({"statement": "easier"}, {"checker_cmd": "true"}, {"node_hash": "x"}, {"node_hash": None}):
            with self.subTest(change):
                p = write_json(self.tmp / "edited.json", {**pkt, **change})
                self.assertIn(self.merge(p, self.result("P", "s1", [])).returncode, (1, 2))


class TestVersionsAndAuditChain(reg.DispatchBase):
    """Findings 3 and 4."""

    def pt(self, action, scope, *extra):
        r = run_script("proof_trace.py", [action, "--task", "T", "--scope", scope, "--trace", self.trace, *extra])
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_redone_manual_dependency_is_a_new_version(self):
        nodes = [{"id": "L", "role": "literature", "mutable_scope": "lit/"},
                 {"id": "C", "role": "falsifier", "deps": ["L"], "mutable_scope": "c/"},
                 {"id": "E", "role": "literature", "deps": ["C"], "mutable_scope": "e/"}]
        dag = self.dag(nodes)
        done = ("--outcome", "success", "--evidence")
        self.pt("done", "L", *done, "v1")
        pkt = self.packet(dag, "C", "s1")
        self.assertEqual(self.submit(dag, "C", "s1", "c/a").returncode, 0)
        self.assertIn("E", self.batch(dag))
        # Even with no invalidation in between, and even for a record written by another tool.
        self.pt("done", "L", *done, "v2")
        self.assertEqual(self.batch(dag), ["C"])
        self.assertEqual(self.submit(dag, "C", "s1", "c/a", pkt=pkt).returncode, 1)
        self.assertEqual(self.submit(dag, "C", "s2", "c/a").returncode, 0)
        self.assertIn("E", self.batch(dag))
        raw = json.dumps({"task": "T", "scope": "L", "event": "trace_done", "outcome": "success"}) + "\n"
        for n in range(2):  # the second record is identical, but is still a new submission
            with open(self.trace, "a", encoding="utf-8") as f:
                f.write(raw)
            self.assertEqual(self.batch(dag), ["C"])
            self.assertEqual(self.submit(dag, "C", f"again{n}", "c/a").returncode, 0)

    CHAIN = [{"id": "A", "role": "prover", "mutable_scope": "proofs/A"},
             {"id": "L", "role": "literature", "mutable_scope": "lit/L"},
             {"id": "V", "role": "verifier", "deps": ["A", "L"], "audits": ["A"], "mutable_scope": "audits/V"},
             {"id": "C", "role": "prover", "deps": ["A"], "mutable_scope": "proofs/C"}]

    def test_every_file_in_the_audit_chain_is_checked(self):
        for changed in ("", "proofs/A/f", "lit/L/f", "audits/V/f", "audits/V/new"):
            with self.subTest(changed=changed):
                self.new_repo()
                dag = self.dag(self.CHAIN)
                self.assertEqual(self.submit(dag, "A", "s1", "proofs/A/f").returncode, 0)
                self.assertEqual(self.submit(dag, "L", "s2", "lit/L/f").returncode, 0)
                r = self.submit(dag, "V", "s3", "audits/V/f", audit_verdicts={"A": "PASSED"})
                self.assertEqual(r.returncode, 0, r.stdout)
                pkt = self.packet(dag, "C", "s4")
                if changed:
                    (self.repo / changed).write_text("changed\n", encoding="utf-8")
                    self.save("changed")
                expected = ["C"] if not changed else []
                self.assertEqual([n for n in self.batch(dag, "--worktree", self.repo) if n == "C"], expected)
                r = self.submit(dag, "C", "s4", "proofs/C/f", pkt=pkt)
                self.assertEqual(r.returncode, 1 if changed else 0, r.stdout)
                if changed:
                    self.assertIn(changed.split("/")[1], r.stdout)


class TestWorktreeLimits(reg.DispatchBase):
    """Findings 5, 6, 7, 8, 10 and 14."""

    def check(self, code, artifacts=(), write=False):
        pkt = self.packet(self.dag(self.NODES), "L1", "w")
        r = self.merge(pkt, self.result("L1", "w", list(artifacts)), write=write)
        self.assertEqual(r.returncode, code, r.stdout)
        return r.stdout

    def tree_commit(self, tree, *parents):
        args = [x for p in parents for x in ("-p", p)]
        return self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit-tree", tree, *args,
                        "-m", "c").strip()

    def test_head_must_be_plain_commits_on_top_of_the_base(self):
        first = self.base
        (self.repo / "later").write_text("x", encoding="utf-8")
        self.save("later")
        tree = self.git("rev-parse", "HEAD^{tree}").strip()
        self.check(0)
        for name, head in (("older parent", self.tree_commit(tree, first)), ("no parent", self.tree_commit(tree)),
                           ("merge", self.tree_commit(tree, self.base, first)),
                           ("merge below", self.tree_commit(tree, self.tree_commit(tree, first, self.base)))):
            with self.subTest(name):
                self.git("reset", "-q", "--hard", head)
                self.assertIn("commit", self.check(1))
        one = self.tree_commit(tree, self.base)
        self.git("reset", "-q", "--hard", self.tree_commit(tree, one))
        self.check(0)

    def test_unfinished_merge_is_refused(self):
        self.check(0)
        (self.repo / ".git" / "MERGE_HEAD").write_text(self.base + "\n", encoding="utf-8")
        self.assertIn("merge", self.check(1))

    def test_long_histories_are_refused_quickly(self):
        head, tree = self.base, self.git("rev-parse", "HEAD^{tree}").strip()
        for _ in range(load_module("worktree_state").MAX_COMMITS + 1):
            head = self.tree_commit(tree, head)
        self.git("reset", "-q", "--hard", head)
        self.assertIn("commits", self.check(1))

    def test_any_submodule_is_refused(self):
        def link(path):
            self.git("update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},{path}")

        for path in ("proofs/L1/sub", "proofs", "elsewhere"):
            for stage in ("index", "head", "base"):
                with self.subTest(path=path, stage=stage):
                    self.new_repo()
                    link(path)
                    if stage != "index":
                        self.commit("gitlink")
                    if stage == "base":
                        self.base = self.git("rev-parse", "HEAD").strip()
                    self.assertIn("submodule", self.check(1, ["proofs/L1"]))

    def test_index_names_cannot_leave_the_worktree(self):
        secret = self.tmp / "outside_secret"
        secret.write_text("x", encoding="utf-8")
        state = load_module("worktree_state")
        opened: list = []
        sys.addaudithook(lambda event, args: opened.append(str(args[0])) if event == "open" else None)
        oid = self.git("rev-parse", "HEAD:CLAUDE.md").strip()
        for name in (b"../outside_secret", os.fsencode(str(secret)), b".git/config", b"a/../../outside_secret"):
            with self.subTest(name):
                entry = struct.pack(">10I", 0, 0, 0, 0, 0, 0, 0o100644, 0, 0, 0) + bytes.fromhex(oid)
                entry += struct.pack(">H", len(name)) + name
                body = b"DIRC" + struct.pack(">II", 2, 1) + entry + b"\0" * (8 - len(entry) % 8)
                (self.repo / ".git" / "index").write_bytes(body + hashlib.sha1(body).digest())
                opened.clear()
                with self.assertRaises(state.WorktreeError):
                    state.inspect(self.repo, self.base)
                self.assertFalse([p for p in opened if "outside_secret" in p])

    def test_old_tree_modes_are_not_changes(self):
        (self.repo / "d").mkdir()
        (self.repo / "d" / "f").write_text("x\n", encoding="utf-8")
        self.save("d")
        blob, tree = (bytes.fromhex(self.git("rev-parse", f"HEAD:{p}").strip()) for p in ("d/f", "d"))
        for name, raw in (("100664", b"100664 f\0" + blob), ("040000", b"040000 d\0" + tree)):
            with self.subTest(name):
                r = subprocess.run(["git", "-C", str(self.repo), "hash-object", "-t", "tree", "-w", "--literally",
                                    "--stdin"], input=raw, capture_output=True, timeout=60)
                self.git("reset", "-q", "--hard", self.tree_commit(r.stdout.decode().strip()))
                self.base = self.git("rev-parse", "HEAD").strip()
                self.check(0)

    def test_untracked_ignored_file_does_not_change_the_recorded_files(self):
        for commit in (True, False):
            with self.subTest(commit=commit):
                self.new_repo()
                nodes = [{"id": "A", "role": "literature", "mutable_scope": "s"},
                         {"id": "C", "deps": ["A"], "mutable_scope": "c"}]
                (self.repo / "s").mkdir()
                (self.repo / "s" / "x.o").write_text("obj", encoding="utf-8")
                self.git("add", "-f", "s/x.o")
                self.commit("tracked although ignored")
                self.base = self.git("rev-parse", "HEAD").strip()
                dag = self.dag(nodes)
                pkt = self.packet(dag, "A", "s1")
                self.git("rm", "-q", "--cached", "s/x.o")
                if commit:
                    self.commit("untrack")
                r = self.merge(pkt, self.result("A", "s1", ["s/x.o"]))
                self.assertEqual(r.returncode, 0, r.stdout)
                if not commit:
                    self.commit("untrack")
                self.assertEqual(self.batch(dag, "--worktree", self.repo), ["C"])

    def test_only_whole_text_files_may_change_line_endings(self):
        for name, old, new, code in (
                ("text", b"a\nb\n", b"a\r\nb\r\n", 0), ("NUL", b"\0\1\n\2", b"\0\1\r\n\2", 1),
                ("not UTF-8", b"\xff\n", b"\xff\r\n", 1), ("only some lines", b"a\nb\n", b"a\r\nb\n", 1),
                ("late NUL", b"a\n" * 9000 + b"\0", b"a\r\n" * 9000 + b"\0", 1)):
            with self.subTest(name):
                self.new_repo()
                (self.repo / "f").write_bytes(old)
                self.save("f")
                self.check(0)
                (self.repo / "f").write_bytes(new)
                self.check(code)

    def test_binary_line_endings_count_in_the_recorded_files(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        f = self.repo / "proofs" / "L1" / "cert.bin"
        f.parent.mkdir(parents=True)
        f.write_bytes(b"\0\1\n")
        self.assertEqual(self.merge(pkt, self.result("L1", "w", ["proofs/L1"])).returncode, 0)
        self.save("cert")
        pkt = self.packet(dag, "A1", "a1")
        f.write_bytes(b"\0\1\r\n")
        self.save("changed")
        r = self.submit(dag, "A1", "a1", "audits/L1/r.md", pkt=pkt, audit_verdicts={"L1": "PASSED"})
        self.assertEqual(r.returncode, 1, r.stdout)

    def test_huge_files_are_refused_without_reading_them(self):
        with open(self.repo / "big.bin", "wb") as f:
            f.truncate(load_module("worktree_state").MAX_FILE_BYTES + 1)
        self.assertIn("too large", self.check(1))

    def test_trees_with_too_many_paths_are_refused(self):
        blob = self.git("rev-parse", "HEAD:CLAUDE.md").strip()
        listing = "".join(f"100644 blob {blob}\tf{i}\n" for i in range(10))
        for _ in range(6):  # 10**6 paths from 7 objects
            r = subprocess.run(["git", "-C", str(self.repo), "mktree"], input=listing.encode(), capture_output=True,
                               timeout=60)
            tree = r.stdout.decode().strip()
            listing = "".join(f"040000 tree {tree}\td{i}\n" for i in range(10))
        self.git("update-ref", "HEAD", self.tree_commit(tree, self.base))
        self.assertIn("too many", self.check(1))

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs POSIX FIFOs")
    def test_file_swapped_before_it_is_opened(self):
        outside = self.tmp / "outside"
        outside.write_text("secret", encoding="utf-8")
        child = (
            "import sys, os, importlib.util\n"
            "spec = importlib.util.spec_from_file_location('ws', sys.argv[1])\n"
            "ws = importlib.util.module_from_spec(spec); spec.loader.exec_module(ws)\n"
            "repo, mode, outside = sys.argv[2:]; target = os.path.join(os.path.realpath(repo), 'CLAUDE.md'); done = []\n"
            "def hook(event, args):\n"
            "    if event == 'open' and str(args[0]) == target and not done:\n"
            "        done.append(1); os.unlink(target)\n"
            "        os.mkfifo(target) if mode == 'fifo' else os.symlink(outside, target)\n"
            "sys.addaudithook(hook)\n"
            "try: print('digest', ws.inspect(repo).digests.get('CLAUDE.md'))\n"
            "except ws.WorktreeError: print('refused')\n"
            "print('swapped', bool(done))\n")
        for mode in ("fifo", "link"):
            with self.subTest(mode):
                self.new_repo()
                self.need(os.mkfifo if mode == "fifo" else lambda p: os.symlink("x", p), self.tmp / f"probe-{mode}")
                r = subprocess.run([sys.executable, "-I", "-c", child, str(reg.SCRIPTS / "worktree_state.py"),
                                    str(self.repo), mode, str(outside)], capture_output=True, text=True, timeout=20)
                self.assertIn("refused", r.stdout, r.stderr)
                self.assertIn("swapped True", r.stdout)

    def test_names_that_are_not_utf8_are_reported(self):
        pkt = self.packet(self.dag(self.NODES), "L1", "w")
        (self.repo / "proofs" / "L1").mkdir(parents=True)
        self.need(lambda p: open(p, "w").close(), os.fsencode(str(self.repo / "proofs" / "L1")) + b"/\xff")
        for arts in ([], ["proofs/L1"]):
            r = self.merge(pkt, self.result("L1", "w", arts))
            self.assertEqual(r.returncode, 0 if arts else 1, r.stdout)


class TestHookAccounting(reg.AutoBase):
    """Findings 9, 16 and 17."""

    def ledger(self, **used):
        zero = dict.fromkeys(("rounds", "tokens", "seconds", "cost"), 0)
        return write_json(self.tmp / "led.json", {"caps": dict.fromkeys(zero, 1000), "used": {**zero, **used}})

    def used(self):
        return json.loads((self.tmp / "led.json").read_text(encoding="utf-8"))["used"]

    def test_usage_counts_even_if_the_result_is_refused(self):
        for report in ({"status": "partial"}, {"status": "success", "evidence": " "}, {"status": "great"}, {},
                       {"status": "failure", "lesson": 5}, {"status": "failure", "lesson": "\ud800 x"},
                       {"status": "success", "evidence": "\ud800 x"}):
            for suffix in ("", ";sys.exit(3)"):
                with self.subTest(report=ascii(report), suffix=suffix):
                    led = self.ledger()
                    body = f"import json,sys;print(json.dumps({dict(report, tokens=300, cost=2)!a})){suffix}"
                    r = self.run_hook(body, "--rounds", "1", "--budget", led)
                    self.assertNoTraceback(r)
                    self.assertEqual(r.returncode, 0, r.stdout)
                    self.assertEqual((self.used()["rounds"], self.used()["tokens"], self.used()["cost"]), (1, 300, 2))

    def test_invalid_usage_in_a_refused_result_stops_the_run(self):
        r = self.run_hook("print('{\"status\":\"partial\",\"tokens\":-5}')", "--rounds", "2", "--budget", self.ledger())
        self.assertEqual(r.returncode, 4, r.stdout)

    def test_round_is_charged_before_anything_can_fail(self):
        led = self.ledger()
        body = ("import json,sys\np=json.load(open(sys.argv[1]))\nopen(p['trace'],'a').write('{bad\\n')\n"
                "print(json.dumps({'status':'success','evidence':'e','tokens':300}))\n")
        r = self.run_hook(body, "--rounds", "2", "--budget", led)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual((self.used()["rounds"], self.used()["tokens"]), (1, 300))

    def test_small_and_mixed_amounts(self):
        led = self.ledger()
        for _ in range(5):
            run_script("budget_enforcer.py", ["consume", led, "--cost", "0.0000004"])
        self.assertAlmostEqual(self.used()["cost"], 2e-6, places=12)
        led = self.ledger()
        big = "1" + "0" * 308
        body = ("import json,sys\np=json.load(open(sys.argv[1]))\n"
                f"print('{{\"status\":\"failure\",\"lesson\":\"none\",\"tokens\":' + ('{big}' if p['lane'] < 3 else '0.5') + '}}')")
        r = self.run_hook(body, "--rounds", "1", "--lanes", "3", "--budget", led,
                          items=[{"id": i} for i in "ABC"])
        self.assertNoTraceback(r)
        self.assertEqual(r.returncode, 4, r.stdout)
        self.assertEqual(self.used()["rounds"], 1)

    def test_error_is_recorded_even_if_the_handoff_cannot_be_written(self):
        bad = self.tmp / "handoff-dir"
        bad.mkdir()
        for body in ("import json,sys\nopen(json.load(open(sys.argv[1]))['trace'],'a').write('{bad\\n')",
                     "print('{\"status\":\"failure\",\"lesson\":\"none\"}')"):
            with self.subTest(body[:12]):
                r = self.run_hook(body, "--rounds", "1", "--handoff", bad)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertNoTraceback(r)
                self.assertEqual(self.rounds()[-1]["type"], "run_error")
                self.rlog.unlink()
                self.trace.unlink(missing_ok=True)


class TestEmptyAndIrrelevantOptions(reg.DispatchBase):
    """Finding 11, and options that belong to another command."""

    def test_empty_values_are_refused(self):
        dag = self.dag(self.NODES)
        acc = write_json(self.tmp / "acc.json", {"items": [{"id": "A"}]})
        ad = json.dumps({"verdict": "AGREE", "locators": ["f:1"], "session_id": "a"})
        commands = {
            "board": ("subagent_dispatch.py", ["ready-batch", "--dag", dag, "--trace", self.trace], "--board"),
            "worktree": ("subagent_dispatch.py", ["packet", "--dag", dag, "--node", "L1", "--session-id", "s",
                                                  "--trace", self.trace], "--worktree"),
            "budget": ("auto_research.py", ["run", "--task", "T", "--acceptance", acc, "--trace", self.trace,
                                            "--round-log", self.tmp / "r"], "--budget"),
            "deadends": ("adjudicate_gate.py", ["novelty-check", "--candidate", "x"], "--deadends"),
            "producer": ("adjudicate_gate.py", ["dual-verdict", "--subject", "S", "--trigger", "T1", "--ad1", ad,
                                                "--ad2", ad], "--producer-session"),
            "evidence": ("label_gate.py", ["machine_checked"], "--evidence"),
            "acceptance": ("proof_trace.py", ["gaps", "--task", "T", "--trace", self.trace], "--acceptance"),
            "input": ("pattern_triage.py", ["check-scaffold"], "--input")}
        for name, (script, args, option) in commands.items():
            for extra in ([option, ""], [option + "="], [option, "  "]):
                with self.subTest(f"{name} {extra}"):
                    r = run_script(script, [*args, *extra])
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    self.assertNoTraceback(r)

    def test_options_of_another_command_are_refused(self):
        c = write_json(self.tmp / "c.json", {"task": "T", "candidates": [{"id": "a"}]})
        for script, args in (("auto_research.py", ["decide", "--candidates", c, "--deadends", "x"]),
                             ("auto_research.py", ["learn", "--task", "T", "--parallel"]),
                             ("proof_trace.py", ["gaps", "--task", "T", "--reason", "x"])):
            with self.subTest(args[0]):
                self.assertEqual(run_script(script, args).returncode, 2)


class TestLabelExitCodes(reg.LabelBase):
    """Finding 12: a log must say that its command succeeded."""

    OK = "exit code: 0\n"
    LOGS = {"L1.log": "Build completed\n", "L2_axioms.log": "'T' depends on axioms: [propext]\n",
            "L3_fresh.log": "leanchecker --fresh Main: OK\n", "L4.log": "check passed\n"}

    def label(self, name="L1.log", text=None):
        ev = self.evidence("0 matches\n")
        for log, body in self.LOGS.items():
            (ev / log).write_text(body + self.OK, encoding="utf-8")
        if text is not None:
            (ev / name).write_text(text, encoding="utf-8")
        return run_script("label_gate.py", ["externally_verified", "--evidence", ev]).returncode

    def test_each_log_needs_a_final_zero_exit_code(self):
        self.assertEqual(self.label(), 0)
        for name, body in self.LOGS.items():
            for end in ("", "exit code: 1\n", "exit code: 0\nmore output\n", "exit code: 00\n", "exit code: 0 1\n",
                        "exit code: 2\nexit code: 0\n", "EXIT CODE: 1\nexit code: 0\n", "x exit code: 0\n",
                        "exit code: ٠\n"):
                with self.subTest(name=name, end=end):
                    self.assertEqual(self.label(name, body + end), 1)
            self.assertEqual(self.label(name, body + "\n" + self.OK + "\n"), 0)

    def test_error_text_is_refused_even_with_exit_code_zero(self):
        for name, text in (
                ("L1.log", "A.lean:1:0: error(lean.unknownIdentifier): Unknown identifier `x`\n"),
                ("L2_axioms.log", "A.lean:2:14: error(lean.x): Unknown\n'foo' depends on axioms: [propext]\n"),
                ("L3_fresh.log", "leanchecker --fresh Foo\nuncaught exception: (kernel) mismatch\n"),
                ("L3_fresh.log", "leanchecker --fresh Foo\nleanchecker found a problem in Foo\n"),
                ("L4.log", "not ok\n"), ("L4.log", "0 passed, 1 error\n")):
            with self.subTest(text):
                self.assertEqual(self.label(name, text + self.OK), 1)


class TestDeadEndFormats(reg.Base):
    """Finding 13: a repeat is found wherever a dead-end file records it."""

    ROUTES = ("LLL scan", "筛法", "Use Hankel determinants of Pade approximants to bound denominators")
    FORMATS = ("{}", "## {}\nIt fails.", "### {} ###", "> {}", "> > - {}", "- [x] {}", "1. **{}**", "## D3: {}",
               "## D3 — {}", "route | reason\n--- | ---\n{} | too weak", "| a | b |\n|---|---|\n| {} | c |",
               "{}\n===", "`{}`", "~~{}~~", "* _{}_")

    def test_exact_repeats_in_common_formats(self):
        for fmt in self.FORMATS:
            for route in self.ROUTES:
                with self.subTest(fmt=fmt, route=route):
                    dead = self.tmp / "d.md"
                    dead.write_text("# Dead ends\n\n" + fmt.format(route) + "\n", encoding="utf-8")
                    for cand, code in ((route, 1), ("count lattice points with a new sieve", 0)):
                        r = run_script("adjudicate_gate.py", ["novelty-check", "--candidate", cand, "--deadends", dead])
                        self.assertEqual(r.returncode, code, r.stdout)


class TestFilesAndRecords(reg.Base):
    """Findings 15 and 18."""

    def test_file_replaced_while_waiting_for_its_lock(self):
        guard = load_module("guard_lib")
        path = self.tmp / "t.jsonl"
        path.write_bytes(b'{"a":1}\n')
        errors: list = []

        def write():
            try:
                guard.append_records(path, [{"b": 2}], "test file")
            except Exception as exc:
                errors.append(exc)

        with guard.locked(path):
            worker = threading.Thread(target=write)
            worker.start()
            time.sleep(0.3)
            repaired = self.tmp / "repaired"
            repaired.write_bytes(b'{"a":"repaired"}\n')
            os.replace(repaired, path)
        worker.join(30)
        self.assertEqual(errors, [])
        self.assertEqual(guard.read_records(path, "test file"), [{"a": "repaired"}, {"b": 2}])

    @unittest.skipUnless(os.name != "nt", "needs POSIX permissions")
    def test_rewritten_files_keep_their_permissions(self):
        board = write_json(self.tmp / "b.json", {"entries": [{"id": "E", "claimed_by": ""}]})
        for mode in (0o644, 0o640):
            board.chmod(mode)
            if board.stat().st_mode & 0o777 != mode:
                self.skipTest("this file system does not store permissions")
            for action in ("claim", "release"):
                self.assertEqual(run_script("claim_gate.py", [board, action, "E", "w"]).returncode, 0)
                self.assertEqual(board.stat().st_mode & 0o777, mode)

    def test_malformed_plans_are_errors(self):
        res = write_json(self.tmp / "r.json", {"results": []})
        for fan in ({"lanes": 5}, {"lanes": ["x"]}, {"lanes": [{"lane": None}, {"lane": 1}]},
                    {"lanes": [{"lane": 1}, {"lane": 1}]}, {"lanes": [{"lane": 1, "candidate": "a"}]}):
            with self.subTest(fan):
                r = run_script("auto_research.py", ["adjudicate", "--fanout", write_json(self.tmp / "f.json", fan),
                                                    "--results", res])
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertNoTraceback(r)
        for dec in ({"lanes": 3}, {"lanes": ["a"]}, {"lanes": [{"kind": "k"}]}, {"chosen": "a"}):
            with self.subTest(dec):
                r = run_script("auto_research.py", ["fanout", "--decision", write_json(self.tmp / "d.json", dec)])
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertNoTraceback(r)
        for top in ("abc", "0", "nan"):
            r = run_script("pattern_triage.py", ["match", "--blocker", "rank", "--top", top])
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

    def test_queue_records_out_of_order_or_repeated_are_errors(self):
        entry = {"entry_id": "eq-1", "tier": "normal", "status": "open", "source": "T1",
                 "required_human_action": "review", "decision": {"outcome": "o"}}
        note = {"type": "annotation", "entry_id": "eq-1", "status": "resolved"}
        q = self.tmp / "q.jsonl"
        for recs, code in (([entry], 0), ([entry, note], 0), ([note, entry], 2), ([entry, note, entry], 2),
                           ([entry, {**note, "status": None}], 2)):
            q.write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
            for extra in ([], ["--open"]):
                with self.subTest(recs=len(recs), code=code, extra=extra):
                    r = run_script("adjudicate_gate.py", ["queue-list", "--queue", q, *extra])
                    self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                    self.assertNoTraceback(r)

    def test_invalidating_something_unknown_is_an_error(self):
        trace = self.tmp / "t.jsonl"
        run_script("proof_trace.py", ["done", "--task", "T", "--scope", "L1", "--outcome", "success",
                                      "--evidence", "e", "--trace", trace])
        before = trace.read_bytes()
        reason = ["--reason", "the proof is wrong", "--trace", trace]
        for args in (["--task", "T", "--scope", "L1 "], ["--task", "T", "--scope", "l1"],
                     ["--task", "T ", "--scope", "L1"], ["--task", "U", "--scope", "L1"],
                     ["--task", "T", "--assumption", "nothing like this"]):
            with self.subTest(args):
                self.assertIn(run_script("proof_trace.py", ["invalidate", *args, *reason]).returncode, (1, 2))
                self.assertEqual(trace.read_bytes(), before)
        self.assertEqual(run_script("proof_trace.py", ["invalidate", "--task", "T", "--scope", "L1",
                                                       *reason]).returncode, 0)

    def test_closed_entries_cannot_be_claimed_or_dispatched(self):
        dag = write_json(self.tmp / "dag.json", {"task": "T", "nodes": [{"id": "P"}]})
        for status, owner in (("proved", ""), ("DONE ", ""), ("abandoned", ""), ("done", "w")):
            with self.subTest(status=status, owner=owner):
                board = write_json(self.tmp / "b.json", {"entries": [
                    {"id": "P", "status": status, "claimed_by": owner}]})
                before = board.read_bytes()
                self.assertEqual(run_script("claim_gate.py", [board, "claim", "P", "x"]).returncode, 1)
                self.assertEqual(board.read_bytes(), before)
                r = run_script("subagent_dispatch.py", ["ready-batch", "--dag", dag, "--trace", self.tmp / "none",
                                                        "--board", board, "--format", "json"])
                self.assertEqual(json.loads(r.stdout)["batch"], [])
        for bad in ({"claimed_by": 0}, {"claimed_by": False}, {"status": ["done"]}, {"status": None}):
            with self.subTest(bad):
                board = write_json(self.tmp / "b.json", {"entries": [{"id": "P", **bad}]})
                code = 0 if bad == {"status": None} else 2
                self.assertEqual(run_script("claim_gate.py", [board, "claim", "P", "x"]).returncode, code)


class TestTextComparison(reg.Base):
    """Finding 19, and text that only looks empty or different."""

    def scaffold(self, ideas, ids=("Pattern 1", "Pattern 2", "Pattern 3"), **route):
        routes = [{"pattern_id": p, "core_idea": i, "blocking_lemma": "a concrete lemma", "unconventional": n == 2,
                   "failure_mode": "a concrete failure", "falsification_test": "a concrete test", **route}
                  for n, (p, i) in enumerate(zip(ids, ideas))]
        data = {"step_back_obstacle": "a sufficiently long obstacle", "routes": routes,
                "falsification_first": {"outcome": "no_counterexample_in_range", "tested_range": "n<9"}}
        return run_script("pattern_triage.py", ["check-scaffold", "--input",
                                                write_json(self.tmp / "s.json", data)]).returncode

    def test_repeated_ideas_are_found_in_any_script(self):
        en = ("use the circle method on primes", "apply spectral gap estimates here",
              "compute small cases by machine search")
        zh = ("用圆法估计素数的指数和并处理小弧", "用谱隙估计控制算子的范数", "在计算机上穷举小规模的例子")
        el = ("χρήση της μεθόδου του κύκλου", "εκτιμήσεις φασματικού χάσματος", "υπολογισμός μικρών περιπτώσεων")
        for ideas in (en, zh, el):
            with self.subTest(ideas[0]):
                self.assertEqual(self.scaffold(ideas), 0)
                self.assertEqual(self.scaffold((ideas[0], ideas[1], ideas[0])), 1)
        self.assertEqual(self.scaffold((zh[0], zh[0] + "部分", zh[1])), 1)
        self.assertEqual(self.scaffold(("→→→ ζ ≠ η ∘ θ",) * 3), 1)
        self.assertEqual(self.scaffold(en, ("Pattern 1", "pattern 1", "Pattern 2")), 1)
        self.assertEqual(self.scaffold(en, unconventional="false"), 1)

    def test_same_cause_failures_are_found_in_any_script(self):
        for lessons, stopped in ((("归纳假设在边界情形不成立", "归纳假设在边界情形仍不成立"), True),
                                 (("归纳假设在边界情形不成立", "数值计算超出了内存限制"), False),
                                 (("η υπόθεση αποτυγχάνει στο όριο",) * 2, True), (("∀ε ∃δ ✗",) * 2, True)):
            with self.subTest(lessons):
                trace = self.tmp / "t.jsonl"
                trace.write_text("".join(json.dumps({"task": "T", "scope": "L", "event": "trace_done",
                                                     "outcome": "failure", "lesson": x}) + "\n" for x in lessons),
                                 encoding="utf-8")
                r = run_script("auto_research.py", ["learn", "--task", "T", "--trace", trace, "--format", "json"])
                self.assertEqual(json.loads(r.stdout)["learned"]["L"]["stop_loss_triggered"], stopped)

    def test_invisible_characters_do_not_count(self):
        guard = load_module("guard_lib")
        for blank in ("​", "⁠ ﻿", "\x00", "­"):
            self.assertEqual(guard.clean(blank), "")
        self.assertEqual(guard.clean(" a​b "), "a​b")
        self.assertEqual(guard.text_key("L1​"), guard.text_key("l1"))


if __name__ == "__main__":
    unittest.main()
