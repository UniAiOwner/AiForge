"""Smoke tests for standalone offline AiForge workspace (stdlib unittest)."""

from __future__ import annotations

import ast
import concurrent.futures
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
PKG = SRC / "aiforge"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from aiforge.experiments import GENESIS_HASH, _canonical_sha256, log_run, read_runs  # noqa: E402
from aiforge.mcp_server import _handle_rpc  # noqa: E402

FORBIDDEN_IMPORTS = frozenset(
    {"uniforge", "unimemory", "unigov", "univerify", "uniskill", "unitie", "uniexec"}
)


def _run_mcp_lines(raw_lines: list[str]) -> list[dict[str, Any]]:
    proc = subprocess.run(
        [sys.executable, "-m", "aiforge.mcp_server"],
        input="\n".join(raw_lines) + "\n",
        text=True,
        capture_output=True,
        env={"PYTHONPATH": str(SRC)},
        check=True,
    )
    return [json.loads(line) for line in proc.stdout.strip().splitlines()]


class TestAiForgeSmoke(unittest.TestCase):
    def test_active_package_has_no_uniforge_imports(self) -> None:
        py_files = [
            p
            for p in PKG.rglob("*.py")
            if "modules" not in p.relative_to(PKG).parts
        ]
        self.assertGreaterEqual(len(py_files), 3)
        for path in py_files:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".", 1)[0]
                        self.assertNotIn(top, FORBIDDEN_IMPORTS, f"Forbidden import {alias.name} in {path}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".", 1)[0]
                    self.assertNotIn(top, FORBIDDEN_IMPORTS, f"Forbidden import {node.module} in {path}")

    def test_experiment_logger_roundtrip_chain_and_git_sha(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_file = Path(tmp) / "runs.jsonl"
            r0 = log_run(
                runs_file,
                experiment_id="exp-smoke-01",
                hypothesis="First hypothesis",
                falsification_criterion="Fails if checksum mismatch",
                seeds=[42],
                metrics={"ok": 1},
            )
            r1 = log_run(
                runs_file,
                experiment_id="exp-smoke-02",
                hypothesis="Second hypothesis",
                falsification_criterion="Fails if chain break",
                seeds=[43],
                metrics={"ok": 2},
            )
            r2 = log_run(
                runs_file,
                experiment_id="exp-smoke-03",
                hypothesis="Third hypothesis",
                falsification_criterion="Fails if reorder undetected",
                seeds=[44],
                metrics={"ok": 3},
            )
            loaded = read_runs(runs_file)
            self.assertEqual(len(loaded), 3)
            self.assertEqual(loaded[0]["prev_hash"], GENESIS_HASH)
            self.assertEqual(loaded[1]["prev_hash"], r0["record_sha256"])
            self.assertEqual(loaded[2]["prev_hash"], r1["record_sha256"])
            self.assertEqual(loaded[2]["record_sha256"], r2["record_sha256"])
            for rec in loaded:
                git_sha = rec.get("git_sha")
                self.assertIsInstance(git_sha, str)
                self.assertTrue(
                    git_sha == "UNCOMMITTED" or (len(git_sha) in (40, 64) and all(c in "0123456789abcdef" for c in git_sha)),
                    f"Unexpected git_sha: {git_sha!r}",
                )

    def test_experiment_logger_rejects_nan_and_infinity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_file = Path(tmp) / "runs.jsonl"
            for bad_val in (float("nan"), float("inf"), float("-inf")):
                with self.assertRaises(ValueError):
                    log_run(
                        runs_file,
                        experiment_id="exp-bad",
                        hypothesis="Invalid metric",
                        falsification_criterion="Must raise ValueError",
                        seeds=[1],
                        metrics={"nested": {"score": bad_val}},
                    )
            self.assertFalse(runs_file.exists())

    def test_experiment_logger_detects_tamper_delete_reorder_and_nan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_file = Path(tmp) / "runs.jsonl"
            for i in range(3):
                log_run(
                    runs_file,
                    experiment_id=f"exp-{i}",
                    hypothesis=f"Hypothesis {i}",
                    falsification_criterion="Fails if altered",
                    seeds=[i + 1],
                    metrics={"step": i},
                )
            orig_lines = runs_file.read_text(encoding="utf-8").splitlines()
            orig_recs = [json.loads(line) for line in orig_lines]

            # 1. Tamper content without recomputing hash.
            tampered = dict(orig_recs[0])
            tampered["metrics"] = {"step": 999}
            runs_file.write_text(
                "\n".join([json.dumps(tampered)] + orig_lines[1:]) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 2. Tamper content AND recompute row-0 hash (breaks row-1 prev_hash).
            rehashed = {k: v for k, v in tampered.items() if k != "record_sha256"}
            rehashed["record_sha256"] = _canonical_sha256(rehashed)
            runs_file.write_text(
                "\n".join([json.dumps(rehashed)] + orig_lines[1:]) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 3. Delete first row.
            runs_file.write_text("\n".join(orig_lines[1:]) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 4. Delete middle row.
            runs_file.write_text(
                "\n".join([orig_lines[0], orig_lines[2]]) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 5. Reorder rows.
            runs_file.write_text(
                "\n".join([orig_lines[0], orig_lines[2], orig_lines[1]]) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 6. Inject raw NaN into JSONL.
            nan_line = orig_lines[0].replace('"step": 0', '"step": NaN')
            runs_file.write_text(
                "\n".join([nan_line] + orig_lines[1:]) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 7. Refuses to append onto a tampered chain.
            with self.assertRaises(ValueError):
                log_run(
                    runs_file,
                    experiment_id="exp-after-tamper",
                    hypothesis="Should fail",
                    falsification_criterion="Must raise",
                    seeds=[99],
                    metrics={"step": 99},
                )

    def test_experiment_logger_concurrent_appends(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_file = Path(tmp) / "runs.jsonl"

            def _append(idx: int) -> dict[str, Any]:
                return log_run(
                    runs_file,
                    experiment_id=f"exp-conc-{idx}",
                    hypothesis="Concurrent append",
                    falsification_criterion="All rows chained cleanly",
                    seeds=[idx + 1],
                    metrics={"idx": idx},
                )

            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                list(pool.map(_append, range(6)))

            loaded = read_runs(runs_file)
            self.assertEqual(len(loaded), 6)
            self.assertEqual({r["experiment_id"] for r in loaded}, {f"exp-conc-{i}" for i in range(6)})

    def test_mcp_server_dialogue_step_fail_closed_and_stable_hash(self) -> None:
        base_args = {
            "conversation_id": "dlg-smoke0001",
            "title": "Memory compression check",
            "objective": "Compare bitemporal vs flat FTS5 on CPU",
            "ram_budget_mb": 64,
            "latency_budget_ms": 25,
        }
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "aiforge_dialogue_step",
                    "arguments": {**base_args, "turn": 1, "incoming_act": "PROPOSE"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "aiforge_dialogue_step",
                    "arguments": {**base_args, "turn": 2, "incoming_act": "CHALLENGE"},
                },
            },
        ]
        replies = _run_mcp_lines([json.dumps(r) for r in reqs])
        self.assertEqual(len(replies), 4)
        self.assertEqual(replies[0]["result"]["serverInfo"]["name"], "aiforge-mcp")
        self.assertEqual(replies[1]["result"]["tools"][0]["name"], "aiforge_dialogue_step")

        turn1 = replies[2]["result"]["structuredContent"]
        turn2 = replies[3]["result"]["structuredContent"]
        self.assertEqual(turn1["sender"], "aiforge")
        self.assertEqual(turn1["speech_act"], "PROPOSE")
        self.assertIs(turn1["formal_proven"], False)
        self.assertEqual(turn1["afir_draft"]["schema_version"], "af-ir/0.1")
        self.assertEqual(len(turn1["seen_hashes"]), 1)

        self.assertEqual(turn2["speech_act"], "REVISE")
        self.assertIs(turn2["formal_proven"], False)
        hash1 = turn1["afir_draft"]["content_sha256"]
        hash2 = turn2["afir_draft"]["content_sha256"]
        self.assertEqual(hash1, hash2)
        self.assertEqual(len(hash1), 64)

        # Evidence report roundtrip with last_afir_draft preserves digest and keeps formal_proven False.
        ev_replies = _run_mcp_lines(
            [
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 5,
                        "method": "tools/call",
                        "params": {
                            "name": "aiforge_dialogue_step",
                            "arguments": {
                                **base_args,
                                "turn": 3,
                                "incoming_act": "EVIDENCE_REPORT",
                                "tests_passed": True,
                                "uqi_score": 9.8,
                                "failure_kind": "NONE",
                                "seen_hashes": turn1["seen_hashes"],
                                "last_afir_draft": turn1["afir_draft"],
                                "last_unigov_tasks": turn1["unigov_tasks"],
                            },
                        },
                    }
                )
            ]
        )
        turn3 = ev_replies[0]["result"]["structuredContent"]
        self.assertEqual(turn3["speech_act"], "REVISE")
        self.assertIs(turn3["formal_proven"], False)
        self.assertEqual(turn3["afir_draft"]["content_sha256"], hash1)
        self.assertEqual(turn3["seen_hashes"], [hash1])

    def test_mcp_server_malformed_payloads_handled_gracefully(self) -> None:
        direct = _handle_rpc([])
        assert direct is not None
        self.assertEqual(direct["error"]["code"], -32600)

        raw_requests = [
            "{not valid json",
            '{"jsonrpc":"2.0","id":0,"method":"tools/call","params":{"name":"aiforge_dialogue_step","arguments":{"uqi_score":NaN}}}',
            json.dumps([]),
            json.dumps({"jsonrpc": "2.0", "id": 10, "method": "tools/list", "params": []}),
            json.dumps({"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": []}),
            json.dumps({"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "aiforge_dialogue_step", "arguments": [1]}}),
            json.dumps({"jsonrpc": "2.0", "id": 13, "method": "tools/call", "params": {"name": "aiforge_dialogue_step", "arguments": {"turn": "abc"}}}),
            json.dumps({"jsonrpc": "2.0", "id": 14, "method": "tools/call", "params": {"name": "aiforge_dialogue_step", "arguments": {"turn": True}}}),
            json.dumps({"jsonrpc": "2.0", "id": 15, "method": "tools/call", "params": {"name": "aiforge_dialogue_step", "arguments": {"seen_hashes": "abc"}}}),
            json.dumps({"jsonrpc": "2.0", "id": 16, "method": "tools/call", "params": {"name": "aiforge_dialogue_step", "arguments": {"tests_passed": "false"}}}),
            json.dumps({"jsonrpc": "2.0", "id": 17, "method": "tools/call", "params": {"name": "aiforge_dialogue_step", "arguments": {"last_afir_draft": "str"}}}),
            json.dumps({"jsonrpc": "2.0", "id": 18, "method": "tools/call", "params": {"name": "aiforge_dialogue_step", "arguments": {"last_unigov_tasks": "bad"}}}),
            json.dumps({"jsonrpc": "2.0", "id": 99, "method": "tools/list"}),
        ]
        replies = _run_mcp_lines(raw_requests)
        self.assertEqual(len(replies), len(raw_requests))

        self.assertEqual(replies[0]["error"]["code"], -32700)
        self.assertEqual(replies[1]["error"]["code"], -32700)
        self.assertEqual(replies[2]["error"]["code"], -32600)
        self.assertEqual(replies[3]["error"]["code"], -32602)
        self.assertEqual(replies[4]["error"]["code"], -32602)
        self.assertEqual(replies[5]["error"]["code"], -32602)
        for idx in range(6, 12):
            self.assertTrue(replies[idx]["result"]["isError"], f"Expected isError for case {idx}: {replies[idx]}")
        self.assertEqual(replies[12]["id"], 99)
        self.assertEqual(replies[12]["result"]["tools"][0]["name"], "aiforge_dialogue_step")


if __name__ == "__main__":
    unittest.main()
