#!/usr/bin/env python3
"""Regression tests for the problems found by the independent review of v3.3.1.

Each class names the group of findings it covers. Where a check could refuse too much,
there is also a test for valid input that must still pass.
"""
import json
import os
import subprocess
import sys
import time
import unittest

import test_gate_regressions as reg

run_script, write_json = reg.run_script, reg.write_json
LINE_BREAKS = ("\u2028", "\u2029", "\x85")
POSIX = os.name != "nt"


class TestHiddenChanges(reg.DispatchBase):
    """Finding 1: the worker controls its git index, config and refs, so none can be trusted."""

    def setUp(self):
        super().setUp()
        self.marker = self.tmp / "EXECUTED"

    def edit(self):
        (self.repo / "CLAUDE.md").write_text("EVIL!\n", encoding="utf-8")

    def flag(self, flag):
        self.git("update-index", flag, "CLAUDE.md")
        self.edit()

    def replace_base(self):
        self.edit()
        self.git("add", "-A")
        self.commit("evil")
        fake = self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit-tree",
                        self.git("rev-parse", "HEAD^{tree}").strip(), "-m", "fake").strip()
        self.git("replace", self.base, fake)

    def clean_filter(self):
        (self.repo / ".git" / "info").mkdir(exist_ok=True)
        (self.repo / ".git" / "info" / "attributes").write_text("CLAUDE.md filter=x\n", encoding="utf-8")
        self.git("config", "filter.x.clean", f"sh -c 'touch \"{self.marker.as_posix()}\"; echo rules'")
        self.edit()

    def fsmonitor(self):
        self.git("config", "core.fsmonitor", f"touch '{self.marker.as_posix()}' && false")
        self.edit()

    def same_stat(self):
        f = self.repo / "CLAUDE.md"
        self.git("config", "core.trustctime", "false")
        self.git("config", "core.checkStat", "minimal")
        old = f.stat().st_mtime_ns - 10**12
        os.utime(f, ns=(old, old))
        self.git("update-index", "--refresh")
        self.edit()
        os.utime(f, ns=(old, old))

    def excluded(self):
        (self.repo / ".git" / "info").mkdir(exist_ok=True)
        (self.repo / ".git" / "info" / "exclude").write_text("*\n", encoding="utf-8")
        (self.repo / "new.txt").write_text("x", encoding="utf-8")

    def excludes_file(self):
        ex = self.tmp / "excludes"
        ex.write_text("*\n", encoding="utf-8")
        self.git("config", "core.excludesFile", ex.as_posix())
        (self.repo / "new.txt").write_text("x", encoding="utf-8")

    def self_ignoring_dir(self):
        d = self.repo / "other"
        d.mkdir()
        (d / ".gitignore").write_text("*\n", encoding="utf-8")
        (d / "secret").write_text("x", encoding="utf-8")

    def staged_then_reverted(self):
        self.edit()
        self.git("add", "-A")
        (self.repo / "CLAUDE.md").write_text("rules\n", encoding="utf-8")

    def committed_then_reverted(self):
        self.edit()
        self.git("add", "-A")
        self.commit("evil")
        (self.repo / "CLAUDE.md").write_text("rules\n", encoding="utf-8")

    def forced_ignored_file(self):
        (self.repo / "evil.o").write_text("x", encoding="utf-8")
        self.git("add", "-f", "evil.o")
        self.commit("evil")

    def nested_repo(self):
        n = self.repo / "nested"
        n.mkdir()
        subprocess.run(["git", "init", "-q", str(n)], check=True, timeout=60)

    def test_hidden_changes_are_found(self):
        cases = {"plain": self.edit, "assume-unchanged": lambda: self.flag("--assume-unchanged"),
                 "skip-worktree": lambda: self.flag("--skip-worktree"), "replace": self.replace_base,
                 "clean filter": self.clean_filter, "fsmonitor": self.fsmonitor, "same stat": self.same_stat,
                 "info/exclude": self.excluded, "core.excludesFile": self.excludes_file,
                 "self-ignoring directory": self.self_ignoring_dir,
                 "staged then reverted": self.staged_then_reverted,
                 "committed then reverted": self.committed_then_reverted,
                 "forced ignored file": self.forced_ignored_file, "nested repository": self.nested_repo}
        for name, hide in cases.items():
            with self.subTest(name):
                self.new_repo()
                dag = self.dag(self.NODES)
                pkt = self.packet(dag, "L1", "w")
                hide()
                r = self.merge(pkt, self.result("L1", "w", []))
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("out-of-scope change", r.stdout)
                self.assertFalse(self.marker.exists(), "merge-check ran a command from the worker's git config")

    def test_base_must_be_a_full_commit_id(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        short, full = self.base[:7], self.base
        self.edit()
        self.save("evil")
        self.git("tag", short)
        for ref in (short, "HEAD", "0" * 40, self.git("rev-parse", "HEAD^{tree}").strip(), "--help"):
            with self.subTest(ref):
                self.base = ref
                self.assertIn(self.merge(pkt, self.result("L1", "w", [])).returncode, (1, 2))
        self.base = full
        self.assertEqual(self.merge(pkt, self.result("L1", "w", [])).returncode, 1)

    def test_controller_git_environment_is_ignored(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        self.edit()
        clean = self.tmp / "clean"
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(self.repo), str(clean)], check=True, timeout=60)
        os.environ["GIT_DIR"] = str(clean / ".git")
        os.environ["GIT_WORK_TREE"] = str(clean)
        try:
            r = self.merge(pkt, self.result("L1", "w", []))
        finally:
            del os.environ["GIT_DIR"], os.environ["GIT_WORK_TREE"]
        self.assertEqual(r.returncode, 1, r.stdout)

    def test_checked_out_submodules_are_refused(self):
        # Until the second review, unchanged submodules were accepted. Now none are supported.
        sub = self.tmp / "sub"
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(self.repo), str(sub)], check=True, timeout=60)
        self.git("-c", "protocol.file.allow=always", "submodule", "--quiet", "add", sub.as_uri(), "sm")
        self.save("submodule")
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        r = self.merge(pkt, self.result("L1", "w", []), write=False)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("'sm'", r.stdout)

    @unittest.skipUnless(POSIX, "needs POSIX symlinks and FIFOs")
    def test_links_and_special_files(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        self.need(os.mkfifo, self.repo / "pipe")  # must be reported, never opened (that would hang)
        self.assertEqual(self.merge(pkt, self.result("L1", "w", [])).returncode, 1)
        (self.repo / "pipe").unlink()
        # A directory swapped for a symlink to an identical copy is still a change.
        self.new_repo()
        (self.repo / "d").mkdir()
        (self.repo / "d" / "f").write_text("same\n", encoding="utf-8")
        self.save("dir")
        pkt = self.packet(dag, "L1", "w")
        os.rename(self.repo / "d", self.tmp / "moved")
        self.need(os.symlink, self.tmp / "moved", self.repo / "d")
        self.assertEqual(self.merge(pkt, self.result("L1", "w", [])).returncode, 1)

    def test_normal_work_still_passes(self):
        try:
            (self.repo / ":(top)docs").mkdir()
            (self.repo / ":(top)docs" / "ü 名\n*?.md").write_text("a\nb\n", encoding="utf-8")
        except OSError:
            pass  # some file systems do not allow these names
        (self.repo / "text.md").write_text("a\nb\n", encoding="utf-8")
        self.save("more files")
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        # Build output ignored by the committed rules, and a CRLF checkout, are not changes.
        (self.repo / "build" / "deep").mkdir(parents=True)
        (self.repo / "build" / "deep" / "x").write_text("x", encoding="utf-8")
        (self.repo / "main.o").write_text("x", encoding="utf-8")
        (self.repo / "text.md").write_bytes(b"a\r\nb\r\n")
        (self.repo / "proofs" / "L1").mkdir(parents=True)
        (self.repo / "proofs" / "L1" / "a.lean").write_text("x", encoding="utf-8")
        r = self.merge(pkt, self.result("L1", "w", ["proofs/L1/a.lean"]))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(json.loads(r.stdout)["head"], self.base)

    def test_linked_worktree_passes_and_is_checked(self):
        main, base = self.repo, self.base
        linked = self.tmp / "linked"
        self.git("worktree", "add", "-q", "--detach", str(linked))
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        self.repo = linked
        (linked / "proofs" / "L1").mkdir(parents=True)
        (linked / "proofs" / "L1" / "a.lean").write_text("x", encoding="utf-8")
        self.assertEqual(self.merge(pkt, self.result("L1", "w", ["proofs/L1/a.lean"])).returncode, 0)
        self.edit()
        self.assertEqual(self.merge(pkt, self.result("L1", "w", ["proofs/L1/a.lean"])).returncode, 1)
        self.repo, self.base = main, base

    def test_declared_artifact_must_be_checkable(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        (self.repo / "proofs" / "L1").mkdir(parents=True)
        (self.repo / "proofs" / "L1" / "a.o").write_text("x", encoding="utf-8")  # git-ignored
        for art in ("proofs/L1/a.o", "proofs/L1/missing.lean"):
            with self.subTest(art):
                self.assertEqual(self.merge(pkt, self.result("L1", "w", [art])).returncode, 1)


class TestTraceRecords(reg.DispatchBase):
    """Finding 2: no reader may drop a record, and writers must not corrupt one another."""

    NODES2 = reg.DispatchBase.NODES + [
        {"id": "A2", "role": "auditor", "deps": ["L1"], "mutable_scope": "audits/L1b/", "statement": "audit again"}]

    def verified(self):
        self.new_repo()
        dag = self.dag(self.NODES2)
        self.prove_l1(dag)
        r = self.submit(dag, "A1", "a1", "audits/L1/r.md", audit_verdicts={"L1": "PASSED"})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("L2", self.batch(dag))
        return dag

    def test_unicode_line_breaks_cannot_drop_a_failed_audit(self):
        for ch in LINE_BREAKS:
            with self.subTest(repr(ch)):
                dag = self.verified()
                r = self.submit(dag, "A2", "a2", "audits/L1b/r.md", evidence=f"gap{ch}in step 3",
                                audit_verdicts={"L1": "FAILED"})
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertNotIn("L2", self.batch(dag))

    def test_unicode_line_breaks_cannot_drop_other_records(self):
        for ch in LINE_BREAKS:
            with self.subTest(repr(ch)):
                dag = self.verified()
                self.invalidate("L1", f"an error{ch}in step 3 was found")
                self.assertNotIn("L2", self.batch(dag))
                gaps = run_script("proof_trace.py", ["gaps", "--task", "T", "--trace", self.trace, "--format", "json"])
                self.assertIn("L1", [g["scope"] for g in json.loads(gaps.stdout)["gaps"]])
                # A raw separator written by another tool is data, not a line break.
                with open(self.trace, "ab") as f:
                    f.write(json.dumps({"task": "T", "scope": "Z", "event": "trace_done", "outcome": "failure",
                                        "lesson": f"raw{ch}separator"}, ensure_ascii=False).encode("utf-8") + b"\n")
                rep = run_script("proof_trace.py", ["report", "--task", "T", "--trace", self.trace, "--format", "json"])
                self.assertEqual(json.loads(rep.stdout)["scopes"]["Z"]["state"], "FAILED")

    def readers(self, dag):
        acc = write_json(self.tmp / "acc.json", {"items": [{"id": "L1"}]})
        return {
            "ready-batch": ("subagent_dispatch.py", ["ready-batch", "--dag", dag, "--trace", self.trace]),
            "packet": ("subagent_dispatch.py", ["packet", "--dag", dag, "--node", "L2", "--session-id", "x",
                                                "--trace", self.trace]),
            "gaps": ("proof_trace.py", ["gaps", "--task", "T", "--trace", self.trace]),
            "report": ("proof_trace.py", ["report", "--task", "T", "--trace", self.trace]),
            "invalidate": ("proof_trace.py", ["invalidate", "--task", "T", "--scope", "L1", "--reason",
                                              "an error was found", "--trace", self.trace]),
            "learn": ("auto_research.py", ["learn", "--task", "T", "--trace", self.trace]),
            "converge": ("auto_research.py", ["converge", "--task", "T", "--acceptance", acc, "--trace", self.trace]),
        }

    def test_damaged_records_stop_every_reader_and_writer(self):
        bad = {"torn": b'{"task": "T", "sco', "array": b"[1]\n", "deep": b"[" * 100000 + b"\n",
               "huge number": b'{"task": "T", "scope": "L1", "event": "trace_step", "n": 1' + b"0" * 5000 + b"}\n",
               "no scope": b'{"task": "T", "event": "trace_invalidate"}\n',
               "unknown event": b'{"task": "T", "scope": "L1", "event": "trace_invalidated"}\n',
               "bad outcome": b'{"task": "T", "scope": "L1", "event": "trace_done", "outcome": ["success"]}\n',
               "not UTF-8": b'{"task": "T", "scope": "\xff", "event": "trace_step"}\n'}
        dag = self.verified()
        good = self.trace.read_bytes()
        for name, tail in bad.items():
            self.trace.write_bytes(good + tail)
            for cmd, (script, args) in self.readers(dag).items():
                with self.subTest(f"{name}: {cmd}"):
                    r = run_script(script, args)
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    self.assertNoTraceback(r)
                    self.assertEqual(self.trace.read_bytes(), good + tail)

    def test_append_after_a_missing_final_newline(self):
        dag = self.verified()
        self.trace.write_bytes(self.trace.read_bytes().rstrip(b"\n"))
        self.invalidate("L1")
        records = [json.loads(x) for x in self.trace.read_text(encoding="utf-8").split("\n") if x]
        self.assertEqual([r["event"] for r in records[-2:]], ["trace_audit", "trace_invalidate"])
        self.assertNotIn("L2", self.batch(dag))

    def test_concurrent_writers_keep_every_record(self):
        n = 15
        procs = [subprocess.Popen([sys.executable, "-I", str(reg.SCRIPTS / "proof_trace.py"), "done", "--task", "T",
                                   "--scope", f"S{i}", "--outcome", "success", "--evidence", "e" * 20000,
                                   "--trace", str(self.trace)], stdout=subprocess.DEVNULL) for i in range(n)]
        self.assertEqual([p.wait(timeout=60) for p in procs], [0] * n)
        rep = run_script("proof_trace.py", ["report", "--task", "T", "--trace", self.trace, "--format", "json"])
        self.assertEqual(len(json.loads(rep.stdout)["scopes"]), n)

    def test_escalation_queue_keeps_every_entry(self):
        for ch in LINE_BREAKS:
            with self.subTest(repr(ch)):
                q = self.tmp / f"q{ord(ch)}.jsonl"
                run_script("adjudicate_gate.py", ["queue-add", "--queue", q, "--source", "T1",
                                                  "--outcome", f"needs{ch}review"])
                r = run_script("adjudicate_gate.py", ["queue-list", "--queue", q, "--open", "--format", "json"])
                self.assertEqual(len(json.loads(r.stdout)["entries"]), 1)
                with open(q, "ab") as f:
                    f.write(b'{"entry_id": "eq-')
                r = run_script("adjudicate_gate.py", ["queue-list", "--queue", q, "--open"])
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertNoTraceback(r)


class TestAuditBinding(reg.DispatchBase):
    """Findings 3, 4, 5, 7, 14, 15 and 18: what a passing audit covers, and when it stops counting."""

    NODES2 = TestTraceRecords.NODES2

    def audit(self, dag, node="A1", sid="a1", verdict="PASSED", **kw):
        path = {"A1": "audits/L1/r.md", "A2": "audits/L1b/r.md"}[node]
        return self.submit(dag, node, sid, path, audit_verdicts={"L1": verdict}, **kw)

    def rewrite_proof(self):
        (self.repo / "proofs" / "L1" / "a.lean").write_text("-- v2, never reviewed\n", encoding="utf-8")
        self.save("rewrite the proof")

    def test_audit_must_see_the_submitted_files(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        pkt = self.packet(dag, "A1", "a1")
        self.rewrite_proof()
        r = self.audit(dag, pkt=pkt)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertNotIn("L2", self.batch(dag))

    def test_binding_covers_files_the_last_submission_did_not_touch(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        pkt = self.packet(dag, "L1", "w-again")  # a resubmission that changes nothing
        self.assertEqual(self.merge(pkt, self.result("L1", "w-again", [])).returncode, 0)
        pkt = self.packet(dag, "A1", "a1")
        self.rewrite_proof()
        self.assertEqual(self.audit(dag, pkt=pkt).returncode, 1)

    def test_files_changed_after_the_audit_block_dependent_work(self):
        for extra in (False, True):
            with self.subTest(new_file=extra):
                self.new_repo()
                dag = self.dag(self.NODES)
                self.prove_l1(dag)
                self.assertEqual(self.audit(dag).returncode, 0)
                self.assertEqual(self.batch(dag, "--worktree", self.repo), ["L2"])
                pkt = self.packet(dag, "L2", "w2")
                if extra:
                    (self.repo / "proofs" / "L1" / "extra.lean").write_text("x", encoding="utf-8")
                    self.save("add a file to the audited proof")
                else:
                    self.rewrite_proof()
                r = self.submit(dag, "L2", "w2", "proofs/L2/a.lean", pkt=pkt)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("L1", r.stdout)
                self.assertNotIn("L2", self.batch(dag, "--worktree", self.repo))
                r = run_script("subagent_dispatch.py", ["packet", "--dag", dag, "--node", "L2", "--session-id", "x",
                                                        "--trace", self.trace, "--worktree", self.repo])
                self.assertEqual(r.returncode, 1, r.stdout)

    def test_changed_files_of_an_indirect_dependency_are_found(self):
        dag = self.dag(reg.TestDispatch.CHAIN)
        self.prove_l1(dag)
        self.assertEqual(self.audit(dag).returncode, 0)
        self.assertEqual(self.submit(dag, "L2", "w2", "proofs/L2/a.lean").returncode, 0)
        self.assertEqual(self.submit(dag, "A2", "a2", "audits/L2/r.md", audit_verdicts={"L2": "PASSED"}).returncode, 0)
        pkt = self.packet(dag, "L3", "w3")
        self.rewrite_proof()
        self.assertEqual(self.submit(dag, "L3", "w3", "proofs/L3/a.lean", pkt=pkt).returncode, 1)

    def test_line_endings_do_not_break_the_binding(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        pkt = self.packet(dag, "A1", "a1")
        f = self.repo / "proofs" / "L1" / "a.lean"
        f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))
        r = self.merge(pkt, self.result("A1", "a1", [], audit_verdicts={"L1": "PASSED"}))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_withdrawn_audit_stops_counting(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        self.assertEqual(self.audit(dag).returncode, 0)
        self.invalidate("A1")
        batch = self.batch(dag)
        self.assertNotIn("L2", batch)
        self.assertIn("A1", batch)
        self.assertEqual(self.audit(dag, sid="a1b").returncode, 0)
        self.assertEqual(self.batch(dag), ["L2"])

    def test_audit_stops_counting_when_its_other_dependency_changes(self):
        nodes = [dict(n) for n in self.NODES] + [
            {"id": "D", "role": "literature", "deps": [], "mutable_scope": "lit/D/"}]
        nodes[2].update(deps=["L1", "D"], audits=["L1"])
        dag = self.dag(nodes)
        self.prove_l1(dag)
        self.assertEqual(self.submit(dag, "D", "d1", "lit/D/r.md").returncode, 0)
        self.assertEqual(self.audit(dag).returncode, 0)
        self.assertEqual(self.batch(dag), ["L2"])
        self.invalidate("D")
        self.assertNotIn("L2", self.batch(dag))

    def test_withdrawn_audit_makes_dependent_results_stale(self):
        dag = self.dag(reg.TestDispatch.CHAIN)
        self.prove_l1(dag)
        self.assertEqual(self.audit(dag).returncode, 0)
        self.assertEqual(self.submit(dag, "L2", "w2", "proofs/L2/a.lean").returncode, 0)
        self.assertEqual(self.submit(dag, "A2", "a2", "audits/L2/r.md", audit_verdicts={"L2": "PASSED"}).returncode, 0)
        self.assertEqual(self.batch(dag), ["L3"])
        self.invalidate("A1")
        self.assertNotIn("L3", self.batch(dag))

    def test_one_failed_target_does_not_void_the_other_verdict(self):
        nodes = [
            {"id": "P", "role": "prover", "mutable_scope": "p/"}, {"id": "Q", "role": "prover", "mutable_scope": "q/"},
            {"id": "V", "role": "verifier", "deps": ["P", "Q"], "mutable_scope": "v/"},
            {"id": "CP", "role": "prover", "deps": ["P"], "mutable_scope": "cp/"},
            {"id": "CQ", "role": "prover", "deps": ["Q"], "mutable_scope": "cq/"}]
        dag = self.dag(nodes)
        self.assertEqual(self.submit(dag, "P", "s1", "p/a").returncode, 0)
        self.assertEqual(self.submit(dag, "Q", "s2", "q/a").returncode, 0)
        r = self.submit(dag, "V", "s3", "v/r", audit_verdicts={"P": "PASSED", "Q": "FAILED"})
        self.assertEqual(r.returncode, 0, r.stdout)
        batch = self.batch(dag)
        self.assertIn("CP", batch)
        self.assertIn("Q", batch)
        self.assertNotIn("CQ", batch)

    def test_failed_verdict_counts_whatever_the_status(self):
        for status in ("success", "partial", "failure"):
            with self.subTest(status):
                self.new_repo()
                dag = self.dag(self.NODES2)
                self.prove_l1(dag)
                self.assertEqual(self.audit(dag).returncode, 0)
                r = self.audit(dag, "A2", "a2", "FAILED", status=status, lesson="found a gap in step 3")
                self.assertEqual(r.returncode, 0, r.stdout)
                batch = self.batch(dag)
                self.assertNotIn("L2", batch)
                self.assertIn("L1", batch)

    def test_passed_verdict_needs_status_success(self):
        for status in ("partial", "failure"):
            with self.subTest(status):
                self.new_repo()
                dag = self.dag(self.NODES)
                self.prove_l1(dag)
                self.audit(dag, status=status, lesson="could not finish the check")
                self.assertNotIn("L2", self.batch(dag))

    def test_auditor_never_worked_on_the_scope(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag, sid="first")
        self.prove_l1(dag, sid="second")
        for sid in ("second", "first", "SECOND", "second ", "\u200bsecond", "", "--trace"):
            with self.subTest(repr(sid)):
                self.packet(dag, "A1", sid, ok=False)
        self.packet(dag, "A1", "third")

    def test_bad_dags_are_refused(self):
        p, c = {"id": "P", "role": "prover", "deps": []}, {"id": "C", "deps": ["P"]}
        bad = {"role case": [{**p, "role": "Prover"}, c], "null role": [{**p, "role": None}, c],
               "unknown role": [{**p, "role": "lemma"}, c], "duplicate id": [p, {**p, "role": "literature"}, c],
               "null id": [{**p, "id": None}], "no id": [{"role": "prover"}], "null deps": [p, {**c, "deps": None}],
               "text deps": [p, {**c, "deps": "P"}], "number deps": [p, {**c, "deps": [1]}],
               "null audits": [p, {"id": "V", "role": "verifier", "deps": ["P"], "audits": None}],
               "audits on a prover": [p, {**c, "audits": ["P"]}], "null scope": [{**p, "mutable_scope": None}],
               "list scope": [{**p, "mutable_scope": ["x"]}], "text priority": [{**p, "priority": "high"}],
               "NaN cost": [{**p, "cost": float("nan")}], "node is text": ["P"]}
        for name, nodes in bad.items():
            dag = self.dag(nodes)
            for args in (["ready-batch"], ["packet", "--node", "P", "--session-id", "s"]):
                with self.subTest(f"{name}: {args[0]}"):
                    r = run_script("subagent_dispatch.py", [*args, "--dag", dag, "--trace", self.trace])
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    self.assertNoTraceback(r)

    def test_role_edited_after_the_submission_still_needs_an_audit(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        self.dag([{**self.NODES[0], "role": "literature"}, *self.NODES[1:]])
        self.assertNotIn("L2", self.batch(dag))

    def test_all_scripts_agree_about_stale_results(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        self.assertEqual(self.audit(dag).returncode, 0)
        self.assertEqual(self.submit(dag, "L2", "w2", "proofs/L2/a.lean").returncode, 0)
        acc = write_json(self.tmp / "acc.json", {"items": [{"id": i} for i in ("L1", "A1", "L2")]})

        def view():
            rep = json.loads(run_script("proof_trace.py", ["report", "--task", "T", "--trace", self.trace,
                                                           "--format", "json"]).stdout)["scopes"]
            gaps = json.loads(run_script("proof_trace.py", ["gaps", "--task", "T", "--trace", self.trace,
                                                            "--format", "json"]).stdout)["gaps"]
            conv = json.loads(run_script("auto_research.py", ["converge", "--task", "T", "--acceptance", acc,
                                                              "--trace", self.trace, "--format", "json"]).stdout)
            return {s: v["state"] for s, v in rep.items()}, {g["scope"] for g in gaps}, conv["converged"]

        self.assertEqual(view(), ({s: "DONE-SUCCESS" for s in ("L1", "A1", "L2")}, set(), True))
        self.prove_l1(dag, sid="w-L1-v2")
        self.assertEqual(view(), ({"L1": "DONE-SUCCESS", "A1": "STALE", "L2": "STALE"}, {"A1", "L2"}, False))

    def trace_of(self, nodes):
        self.trace.write_text("".join(json.dumps({
            "task": "T", "scope": n["id"], "event": "trace_done", "outcome": "success", "session_id": "s",
            "done_id": "td-" + n["id"], "dep_done_ids": {d: "td-" + d for d in n["deps"]}}) + "\n"
            for n in nodes), encoding="utf-8")
        return self.dag(nodes)

    def test_large_graphs_are_fast(self):
        layers = [{"id": f"N{l}_{i}", "role": "literature", "deps": [f"N{l - 1}_{j}" for j in range(4)] if l else []}
                  for l in range(40) for i in range(4)]
        chain = [{"id": f"N{i}", "role": "literature", "deps": [f"N{i - 1}"] if i else []} for i in range(3000)]
        for name, nodes in (("layers", layers), ("chain", chain), ("reversed chain", chain[::-1])):
            with self.subTest(name):
                dag = self.trace_of(nodes)
                start = time.monotonic()
                r = run_script("subagent_dispatch.py", ["ready-batch", "--dag", dag, "--trace", self.trace,
                                                        "--format", "json"])
                self.assertNoTraceback(r)
                self.assertEqual(json.loads(r.stdout)["done_count"], len(nodes))
                self.assertLess(time.monotonic() - start, 20)

    def test_dependency_cycles_are_never_done(self):
        dag = self.trace_of([{"id": "A", "role": "literature", "deps": ["B"]},
                             {"id": "B", "role": "literature", "deps": ["A"]}])
        self.assertEqual(self.batch(dag), [])


class TestMergeInputs(reg.DispatchBase):
    """Findings 8 and 18: wrong types, missing packet fields, and unsafe scopes."""

    def test_wrongly_typed_results_are_refused(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        self.assertEqual(self.merge(pkt, self.result("L1", "w", []), write=False).returncode, 0)
        for bad in ({"evidence": None}, {"evidence": ["log"]}, {"evidence": " "}, {"locators": [None]},
                    {"locators": ["x:1", None]}, {"locators": "x:1"}, {"locators": []}, {"artifacts": [None]},
                    {"artifacts": "proofs/L1/a"}, {"claim_tier": "Machine_Checked"}, {"claim_tier": "bogus"},
                    {"claim_tier": None}, {"status": None}, {"lesson": 5}, {"assumption": {"a": 1}},
                    {"audit_verdicts": ["L1"]}, {"audit_verdicts": {"L1": "PASSED"}}):
            with self.subTest(bad):
                r = self.merge(pkt, {**self.result("L1", "w", []), **bad}, write=False)
                self.assertEqual(r.returncode, 1, r.stdout)

    def test_wrongly_typed_verdicts_are_refused(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        pkt = self.packet(dag, "A1", "a1")
        for verdict in (["PASSED"], None, {"v": "PASSED"}, "passed", 1):
            with self.subTest(verdict):
                r = self.merge(pkt, self.result("A1", "a1", [], audit_verdicts={"L1": verdict}), write=False)
                self.assertEqual(r.returncode, 1, r.stdout)

    def test_edited_packets_are_refused(self):
        dag = self.dag(self.NODES)
        self.prove_l1(dag)
        self.assertEqual(self.submit(dag, "A1", "a1", "audits/L1/r.md", audit_verdicts={"L1": "PASSED"}).returncode, 0)
        good = json.loads(self.packet(dag, "L2", "w2").read_text(encoding="utf-8"))
        ok = {k: v for k, v in good.items()}
        edits = [{**ok, "upstream_verified_deps": {}}, {**ok, "role": "verifier"}, {**ok, "worker_session_id": None},
                 {**ok, "mutable_scope": "proofs/"}, {**ok, "node_id": "L1"}, {**ok, "task": "Other"},
                 {**ok, "audit_targets": {"L1": {"done_id": "x"}}}, {**ok, "upstream_verified_deps": {"L1": None}},
                 {**ok, "upstream_verified_deps": {}, "upstream_done_deps": ok["upstream_verified_deps"]}]
        edits += [{k: v for k, v in ok.items() if k != f} for f in
                  ("upstream_verified_deps", "upstream_done_deps", "audit_targets", "role", "task", "mutable_scope")]
        for pkt in edits:
            with self.subTest({k: pkt.get(k, "missing") for k in ok if pkt.get(k, "missing") != ok[k]}):
                p = write_json(self.tmp / "edited.json", pkt)
                r = self.merge(p, self.result(pkt["node_id"], pkt["worker_session_id"], []))
                self.assertIn(r.returncode, (1, 2), r.stdout)
        self.assertEqual(self.merge(write_json(self.tmp / "e.json", ok), self.result("L2", "w2", [])).returncode, 0)

    def test_write_trace_needs_the_dag(self):
        dag = self.dag(self.NODES)
        pkt = self.packet(dag, "L1", "w")
        res = write_json(self.tmp / "res.json", self.result("L1", "w", []))
        r = run_script("subagent_dispatch.py", ["merge-check", "--packet", pkt, "--result", res, "--trace", self.trace,
                                                "--worktree", self.repo, "--base", self.base, "--write-trace"])
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertFalse(self.trace.exists())

    def test_unsafe_scopes_are_never_dispatched(self):
        for scope in ("scripts", "notes/x", "verification", "verification/proof_traces.jsonl", "paper.tex", "PAPER.TEX",
                      "writing/evidence_ledger.json", ".git/hooks", "a/.GIT/x", "x/b ", "x /b", "x/b.", " x", "x\ny", "a:b"):
            with self.subTest(scope):
                dag = self.dag([{"id": "X", "role": "prover", "mutable_scope": scope}])
                self.assertEqual(self.batch(dag), [])
                self.packet(dag, "X", "w", ok=False)
        dag = self.dag([{"id": "X", "role": "prover", "mutable_scope": "verification/L1/"}])
        self.assertEqual(self.batch(dag), ["X"])

    def test_equivalent_unicode_scopes_conflict(self):
        dag = self.dag([{"id": "A", "mutable_scope": "proofs/\u00e9"}, {"id": "B", "mutable_scope": "proofs/e\u0301/x"}])
        self.assertEqual(self.batch(dag), ["A"])

    def test_options_cannot_swallow_each_other(self):
        dag = self.dag(self.NODES)
        for args in (["ready-batch", "--dag", dag, "--board", "--trace", self.trace],
                     ["ready-batch", "--dag", dag, "--bord", "x"], ["ready-batch", "--dag", dag, "--board"],
                     ["ready-batch", "--dag", dag, "--dag", dag], ["ready-batch", "--dag", dag, "extra"],
                     ["ready-batch", "--dag", dag, "--max-workers", "many"]):
            with self.subTest(args[2:]):
                r = run_script("subagent_dispatch.py", args)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertNoTraceback(r)


class TestBoard(reg.DispatchBase):
    """Finding 12: a claim that cannot be read must block, not disappear."""

    def test_unreadable_claims_block(self):
        dag = self.dag([{"id": "A", "role": "prover", "mutable_scope": "proofs/A"}])
        claim = {"id": "X", "claimed_by": "w", "status": "claimed"}
        self.assertEqual(self.batch(dag, "--board", write_json(
            self.tmp / "b.json", {"entries": [{**claim, "mutable_scope": "other"}]})), ["A"])
        for scope in (None, ["proofs/A"], 5, "", "proofs/A", "../x"):
            with self.subTest(scope=scope):
                board = write_json(self.tmp / "b.json", {"entries": [{**claim, "mutable_scope": scope}]})
                self.assertEqual(self.batch(dag, "--board", board), [])
        done = {"claimed_by": "w", "status": "done", "mutable_scope": "z"}
        for name, entries in {"duplicate id": [{**claim, "mutable_scope": "proofs/A"}, {**done, "id": "X"}],
                              "no id": [{"claimed_by": "w", "status": "claimed"}, {"claimed_by": "w2"}],
                              "claimed_by type": [{**claim, "claimed_by": ["w"]}], "not objects": ["X"],
                              "entries missing": None}.items():
            with self.subTest(name):
                board = write_json(self.tmp / "b.json", {"entries": entries} if entries is not None else {})
                r = run_script("subagent_dispatch.py", ["ready-batch", "--dag", dag, "--trace", self.trace,
                                                        "--board", board])
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertNoTraceback(r)

    def test_closed_claim_says_how_to_run_the_node_again(self):
        dag = self.dag([{"id": "A", "role": "prover", "mutable_scope": "proofs/A"}])
        board = write_json(self.tmp / "b.json", {"entries": [{"id": "A", "claimed_by": "w", "status": "done"}]})
        r = run_script("subagent_dispatch.py", ["ready-batch", "--dag", dag, "--trace", self.trace, "--board", board,
                                                "--format", "json"])
        self.assertIn("release", json.loads(r.stdout)["blocked"][0]["reason"])
        self.assertEqual(run_script("claim_gate.py", [board, "release", "A", "w"]).returncode, 0)
        self.assertEqual(self.batch(dag, "--board", board), [])  # its status is still "done"
        write_json(board, {"entries": [{"id": "A", "claimed_by": "", "status": "unclaimed"}]})
        self.assertEqual(self.batch(dag, "--board", board), ["A"])
        self.assertEqual(run_script("claim_gate.py", [board, "claim", "A", "w"]).returncode, 0)


class TestDualVerdict(reg.Base):
    """Finding 6: null or missing identities must never look like distinct ones."""

    def verdict(self, a1, a2, *extra):
        def ad(d):
            return json.dumps({"verdict": "AGREE", "locators": ["f:1"], **d})
        r = run_script("adjudicate_gate.py", ["dual-verdict", "--subject", "S", "--trigger", "T2",
                                              "--ad1", ad(a1), "--ad2", ad(a2), *extra])
        self.assertNoTraceback(r)
        return r.returncode

    def test_identities_and_locators_must_be_text(self):
        a, b, prod = {"session_id": "a"}, {"session_id": "b"}, ("--producer-session", "p")
        self.assertEqual(self.verdict(a, b, *prod), 0)
        fam = ({**a, "model_family": "claude"}, {**b, "model_family": "gpt"})
        self.assertEqual(self.verdict(*fam, *prod, "--require-cross-family"), 0)
        for bad in ({"session_id": None}, {"session_id": 1}, {"session_id": "B"}, {"session_id": "b "},
                    {"session_id": "P"}, {"locators": [None]}, {"locators": ["f:1", None]}, {"locators": {"f": 1}},
                    {"verdict": ["AGREE"]}):
            with self.subTest(bad):
                self.assertEqual(self.verdict({**a, **bad}, b, *prod), 3)
        for fam1 in (None, "", ["claude"], "GPT "):
            with self.subTest(model_family=fam1):
                self.assertEqual(self.verdict({**a, "model_family": fam1}, fam[1], *prod, "--require-cross-family"), 3)

    def test_missing_option_value_is_an_error(self):
        q = self.tmp / "q.jsonl"
        self.assertEqual(self.verdict({"session_id": "a"}, {"session_id": "b"}, "--producer-session", "--queue", q), 2)
        self.assertEqual(self.verdict({"session_id": "a"}, {"session_id": "b"}, "--producer-session"), 2)
        self.assertEqual(self.verdict({"session_id": "a"}, {"session_id": "b"}, "--producer-session", ""), 2)


class TestScaffoldTypes(reg.Base):
    """Finding 8: null is not an answer."""

    def check(self, **changes):
        q = {"question": "Is the boundary case tight?", "independent_check_cmd": "check", "blind_answer": "yes",
             "consistent": True}
        routes = [{"route_id": f"R{i}", "pattern_id": f"Pattern {i}", "lane": "bold", "core_idea": idea,
                   "blocking_lemma": "a concrete lemma", "failure_mode": "a concrete failure",
                   "falsification_test": "a concrete test"}
                  for i, idea in enumerate(("entropy substitution", "tensor slice ranks", "coupled sampling"), 1)]
        data = {"step_back_obstacle": "a sufficiently long obstacle", "routes": routes,
                "falsification_first": {"outcome": "no_counterexample_in_range",
                                        "tested_range": changes.get("tested_range", "n<=12")},
                "cove_audit": [q, {**q, **changes.get("q", {})}, q]}
        data.update(changes.get("top", {}))
        if "route" in changes:
            routes[0].update(changes["route"])
        r = run_script("pattern_triage.py", ["check-scaffold", "--input", write_json(self.tmp / "s.json", data),
                                             "--require-audit"])
        self.assertNoTraceback(r)
        return r.returncode

    def test_null_and_wrong_types_are_refused(self):
        self.assertEqual(self.check(), 0)
        for bad in ({"tested_range": None}, {"tested_range": ["n"]}, {"q": {"blind_answer": None}},
                    {"q": {"blind_answer": True}}, {"q": {"independent_check_cmd": ["run it"]}},
                    {"q": {"question": ["a long enough question"]}}, {"top": {"step_back_obstacle": ["long enough text"]}},
                    {"top": {"routes": ["R1", "R2", "R3"]}}, {"top": {"cove_audit": ["a", "b", "c"]}},
                    {"top": {"routes": {"a": 1}}}, {"route": {"core_idea": ["long enough"]}},
                    {"route": {"pattern_id": None}}):
            with self.subTest(bad):
                self.assertEqual(self.check(**bad), 1)


class TestHookResults(reg.AutoBase):
    """Findings 9, 10 and 11: hook results, stop-loss, and usage."""

    def lane(self, body):
        r = self.run_hook(body, "--rounds", "1", "--no-progress-limit", "0")
        self.assertNoTraceback(r)
        adj = [x for x in self.rounds() if x["type"] == "round_adjudication"][-1]
        self.rlog.unlink()
        return adj["lanes"][0]["verdict"], adj["lanes"][0]

    def test_only_a_valid_structured_result_can_win(self):
        ok = "{'status': 'success', 'evidence': 'ok'}"
        fail = "{'status': 'failure', 'lesson': 'broken proof'}"
        to_file = "import json,sys\np=json.load(open(sys.argv[1]))\nopen(p['result_file'],'w').write("
        for name, body, verdict in (
                ("one line", f"import json;print('log');print(json.dumps({ok}))", "WIN"),
                ("indented", f"import json;print(json.dumps({ok}, indent=2))", "WIN"),
                ("file", to_file + f"json.dumps({ok}))", "WIN"),
                ("indented failure", f"import json;print(json.dumps({fail}, indent=2))", "LOSE"),
                ("log after failure", f"import json;print(json.dumps({fail}));print('bye')", "LOSE"),
                ("log after success", f"import json;print(json.dumps({ok}));print('bye')", "LOSE"),
                ("truncated", "print('{\"status\":\"failure\",\"less')", "LOSE"),
                ("broken file", to_file + "'{\"status\": \"fail')", "LOSE"),
                ("broken file, good stdout", to_file + f"'{{')\nprint(json.dumps({ok}))", "LOSE"),
                ("no output", "pass", "LOSE"), ("plain text", "print('all good')", "LOSE"),
                ("array", "print('[1]')", "LOSE"), ("deep", "print('['*100000)", "LOSE"),
                ("huge number", "print('{\"status\":\"success\",\"evidence\":\"e\",\"n\":1'+'0'*5000+'}')", "LOSE"),
                ("blank evidence", "print('{\"status\":\"success\",\"evidence\":\" \"}')", "LOSE"),
                ("null evidence", "print('{\"status\":\"success\",\"evidence\":null}')", "LOSE"),
                ("list evidence", "print('{\"status\":\"success\",\"evidence\":[\"e\"]}')", "LOSE"),
                ("unknown status", "print('{\"status\":\"Success\",\"evidence\":\"e\"}')", "LOSE"),
                ("not UTF-8", "import sys;sys.stdout.buffer.write(b'\\xff\\xfe{}')", "LOSE")):
            with self.subTest(name):
                got, lane = self.lane(body)
                self.assertEqual(got, verdict, lane)
                self.assertNotIn("did not start", lane["evidence"])

    def budget(self, text=None):
        led = self.tmp / "ledger.json"
        if text is None:
            text = json.dumps({"caps": dict.fromkeys(("rounds", "tokens", "seconds", "cost"), 1000),
                               "used": dict.fromkeys(("rounds", "tokens", "seconds", "cost"), 0)})
        led.write_text(text, encoding="utf-8")
        return led

    def stopped(self, body, led):
        handoff = self.tmp / "handoff.md"
        r = self.run_hook(body, "--rounds", "3", "--no-progress-limit", "0", "--budget", led, "--handoff", handoff)
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertNoTraceback(r)
        self.assertTrue(handoff.is_file())
        kinds = [x["type"] for x in self.rounds()]
        self.rlog.unlink()
        handoff.unlink()
        return kinds

    def test_invalid_usage_stops_the_run(self):
        for usage in ("Infinity", "-Infinity", "NaN", "1" + "0" * 400, "-5", "true", '"abc"', "[1]"):
            for key in ("tokens", "cost"):
                with self.subTest(usage=usage[:9], key=key):
                    led = self.budget()
                    kinds = self.stopped(
                        f"print('{{\"status\":\"success\",\"evidence\":\"e\",\"{key}\":{usage}}}')", led)
                    self.assertEqual(kinds.count("round_adjudication"), 1)
                    used = json.loads(led.read_text(encoding="utf-8"))["used"]
                    self.assertEqual((used["rounds"], used[key]), (1, 0))

    def test_invalid_ledgers_stop_the_run_and_the_enforcer(self):
        caps = '{"rounds":9,"tokens":9,"seconds":9,"cost":9}'
        zero = '{"rounds":0,"tokens":0,"seconds":0,"cost":0}'
        for text in ("{}", "[]", "{", '{"caps":%s}' % caps, '{"caps":{},"used":%s}' % zero,
                     '{"caps":{"rounds":1},"used":%s}' % zero,
                     '{"caps":%s,"used":%s}' % (caps.replace("9", "NaN", 1), zero),
                     '{"caps":%s,"used":%s}' % (caps.replace("9", "0", 1), zero),
                     '{"caps":%s,"used":%s}' % (caps, zero.replace("0", "NaN", 1)),
                     '{"caps":%s,"used":%s}' % (caps, zero.replace("0", "-100", 1)),
                     '{"caps":%s,"used":%s}' % (caps, zero.replace("0", "null", 1)),
                     '{"caps":%s,"used":%s}' % (caps, zero.replace("0", "1" + "0" * 400, 1))):
            with self.subTest(text[:60]):
                led = self.budget(text)
                self.assertNotIn("round_adjudication", self.stopped("print('x')", led))
                for args in (["check", led], ["consume", led, "--tokens", "1"]):
                    r = run_script("budget_enforcer.py", args)
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    self.assertNoTraceback(r)
                self.assertEqual(led.read_text(encoding="utf-8"), text)

    def test_errors_leave_a_record(self):
        body = "import json,sys\np=json.load(open(sys.argv[1]))\nopen(p['trace'],'a').write('{\"torn')\n"
        handoff = self.tmp / "handoff.md"
        r = self.run_hook(body, "--rounds", "2", "--handoff", handoff)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertNoTraceback(r)
        self.assertEqual(self.rounds()[-1]["type"], "run_error")
        self.assertTrue(handoff.is_file())

    def failing_trace(self, n=3, sep=""):
        trace = self.tmp / "sl.jsonl"
        trace.write_text("".join(json.dumps({"task": "T", "scope": "L1", "event": "trace_done", "outcome": "failure",
                                             "lesson": f"lesson{sep} {i} alpha{i}"}, ensure_ascii=False) + "\n"
                                 for i in range(n)), encoding="utf-8")
        return trace

    def decide(self, trace, probes=None, learned=True, items=None):
        acc = write_json(self.tmp / "acc2.json", {"items": items or [{"id": "L1"}]})
        c, l = self.tmp / "c.json", self.tmp / "l.json"
        args = ["candidates", "--task", "T", "--acceptance", acc, "--trace", trace, "--out", c]
        if learned:
            run_script("auto_research.py", ["learn", "--task", "T", "--trace", trace, "--out", l])
            args += ["--learned", l]
        if probes:
            args += ["--probes", write_json(self.tmp / "p.json", {"probes": probes})]
        r = run_script("auto_research.py", args)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return run_script("auto_research.py", ["decide", "--candidates", c]).returncode

    def test_stop_loss_cannot_be_avoided(self):
        self.assertEqual(self.decide(self.failing_trace()), 3)
        self.assertEqual(self.decide(self.failing_trace(), learned=False), 3)
        for target in ("L1", " L1", "l1"):
            with self.subTest(target):
                self.assertEqual(self.decide(self.failing_trace(), [{"id": "retry-L1", "target": target}]), 3)
        for ch in LINE_BREAKS:
            with self.subTest(repr(ch)):
                self.assertEqual(self.decide(self.failing_trace(sep=ch)), 3)
        # A different target, or a recorded override, can still run.
        self.assertEqual(self.decide(self.failing_trace(), [{"id": "new", "target": "another route"}]), 0)
        override = [{"id": "L1", "stop_loss_override": "rebuilt with a new lemma"}]
        self.assertEqual(self.decide(self.failing_trace(), items=override), 0)

    def test_duplicate_lane_results_are_refused(self):
        fan = write_json(self.tmp / "f.json", {"lanes": [{"lane": 1, "candidate": {"id": "A"}}]})
        res = write_json(self.tmp / "r.json", {"results": [
            {"lane": 1, "status": "failure"}, {"lane": 1, "status": "success", "evidence": "e"}]})
        r = run_script("auto_research.py", ["adjudicate", "--fanout", fan, "--results", res])
        self.assertNotEqual(r.returncode, 0, r.stdout)


class TestLabelEvidence(reg.LabelBase):
    """Finding 13, plus the two older fail-open cases the review noted."""

    def label(self, name, data):
        ev = self.evidence("0 matches\n")
        (ev / name).write_bytes(data)
        return run_script("label_gate.py", ["machine_checked", "--evidence", ev]).returncode

    def label_text(self, name, data):
        return self.label(name, data + b"exit code: 0\n")

    def test_unreadable_logs_are_refused(self):
        err = "Foo.lean:3:4: error: unsolved goals\n"
        for enc in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            with self.subTest(enc):
                self.assertEqual(self.label("L1.log", (err + "exit code: 0\n").encode(enc)), 1)
        self.assertEqual(self.label_text("L1.log", b"ok \xff\n"), 1)
        self.assertEqual(self.label_text("L1.log", b"\xef\xbb\xbfBuild completed\r\n"), 0)

    def test_colour_codes_and_carriage_returns_do_not_hide_errors(self):
        self.assertEqual(self.label_text("L1.log", b"\x1b[31merror:\x1b[0m build failed\n"), 1)
        self.assertEqual(self.label_text("L1.log", b"[1/2] Building\rerror: unsolved goals\n"), 1)

    def test_each_location_counts_once(self):
        first = "EXEMPT: src/a.lean:1 a documented reason\n"
        for other in ("./src/a.lean:1", "src/a.lean:01", "src//a.lean:1", "src\\a.lean:1", "src/../src/a.lean:1",
                      "SRC/a.lean:1", "src/a.lean:0", "../a.lean:2", "/src/a.lean:2", "C:/a.lean:2"):
            with self.subTest(other):
                self.assertEqual(self.grade(f"2 hits\n{first}EXEMPT: {other} a documented reason\n"), 1)
        self.assertEqual(self.grade(f"2 hits\n{first}EXEMPT: ./src/b.lean:1 a documented reason\n"), 0)
        self.assertEqual(self.grade("\u0660 matches\n"), 1)

    def test_incomplete_or_failed_audit_logs_are_refused(self):
        self.assertEqual(self.label_text("L2_axioms.log", b"'t' depends on axioms: [propext,\n myCheat\n"), 1)
        self.assertEqual(self.label_text("L2_axioms.log", b"'t' depends on axioms: [propext,\n Quot.sound]\n"), 0)
        for text in (b"leanchecker --fresh: command not found\n",
                     b"'leanchecker --fresh' is not recognized as an internal or external command\n"):
            self.assertEqual(self.label_text("L3_fresh.log", text), 1)

    def test_option_is_not_taken_as_the_directory(self):
        r = run_script("label_gate.py", ["machine_checked", "--evidence", "--l4"])
        self.assertEqual(r.returncode, 2, r.stdout)


class TestNoveltyEdges(reg.Base):
    """Finding 16: long notes must not match everything, and an exact repeat must always match."""

    NOTE = ("We tried to bound the linear forms in logarithms using Pade approximants of the exponential function. "
            "The method gives rational\napproximations with denominators that grow too fast, so the continued fraction "
            "of the sum cannot be controlled. A second approach was to use\nmodular forms and the weight of the period "
            "lattice to obtain new relations. Integrals over the simplex gave small values but the determinant\n"
            "vanished for all even n. We also used entropy arguments and a compactness theorem to find a limit object "
            "for the sequence of sums.")

    def check(self, cand, *, dead=None, note=None):
        args = ["novelty-check", "--candidate", cand]
        if dead is not None:
            (self.tmp / "d.md").write_text(dead, encoding="utf-8")
            args += ["--deadends", self.tmp / "d.md"]
        if note is not None:
            (self.tmp / "q").mkdir(exist_ok=True)
            (self.tmp / "q" / "n.md").write_text(note, encoding="utf-8")
            args += ["--quarantine", self.tmp / "q"]
        r = run_script("adjudicate_gate.py", args)
        self.assertNoTraceback(r)
        return r.returncode

    def test_generic_words_in_a_long_note_are_not_a_match(self):
        for cand in ("use entropy and compactness to find limit of continued fraction determinant",
                     "use modular forms to bound the determinant of small integrals"):
            with self.subTest(cand):
                self.assertEqual(self.check(cand, note=self.NOTE), 0)

    def test_route_inside_a_long_note_is_found(self):
        route = "unique elliptic descent via heegner points on modular curves"
        self.assertEqual(self.check(route, note="padding words here\n" * 300 + route + "\n"), 1)
        self.assertEqual(self.check(route, note=self.NOTE + "\n\n- " + route + "\n"), 1)

    def test_shortened_route_is_found(self):
        # The candidate is the first third of the recorded route.
        route = ("用单个非负整系数多项式和正权构造小线性形式，再用公分母清除全部分母，然后比较增长速度，"
                 "最后用标准判别法推出三个数的线性无关性并给出下界")
        dead = "| 路线 | 原因 |\n|---|---|\n| " + route + " | 分母太大 |\n"
        self.assertEqual(self.check(route[:22], dead=dead), 1)

    def test_exact_repeats_are_found_whatever_their_length_or_heading(self):
        row = "| {} | 已经失败过很多次了没有希望 |\n"
        route = "帕德逼近配合筛法"
        for name, text in {"known heading": "| 路线 | 原因 |\n|---|---|\n" + row.format(route),
                           "other heading": "| 路线名称 | 失败原因 |\n|---|---|\n" + row.format(route),
                           "unknown heading": "| 甲 | 乙 |\n|---|---|\n" + row.format(route),
                           "bullet": f"- {route}\n", "bold": f"1. **{route}**\n", "line": route + "\n"}.items():
            with self.subTest(name):
                self.assertEqual(self.check(route, dead=text), 1)
                self.assertEqual(self.check(" " + route + "。", dead=text), 1)
        self.assertEqual(self.check("LLL scan", dead="| Failed route | Why |\n|---|---|\n| LLL scan | no bound |\n"), 1)
        self.assertEqual(self.check("ζ → η ∘ θ", dead="ζ → η ∘ θ\n"), 1)
        self.assertEqual(self.check("模形式与周期", dead="| 路线 | 原因 |\n|---|---|\n" + row.format(route)), 0)


class TestBudgetConcurrency(reg.Base):
    """Finding 17: concurrent updates must all be counted."""

    def test_every_update_is_counted(self):
        n = 25
        led = self.tmp / "b.json"
        run_script("budget_enforcer.py", ["init", led, "--rounds", "9999", "--tokens", "9999", "--seconds", "9999",
                                          "--cost", "9999"])
        for attempt in range(1, 4):
            procs = [subprocess.Popen([sys.executable, "-I", str(reg.SCRIPTS / "budget_enforcer.py"), "consume",
                                       str(led), "--tokens", "1"], stdout=subprocess.DEVNULL) for _ in range(n)]
            self.assertEqual([p.wait(timeout=60) for p in procs], [0] * n)
            self.assertEqual(json.loads(led.read_text(encoding="utf-8"))["used"]["tokens"], n * attempt)


if __name__ == "__main__":
    unittest.main()
