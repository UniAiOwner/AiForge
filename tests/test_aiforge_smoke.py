"""Smoke tests for standalone offline AiForge v2.5 workspace (pure stdlib unittest)."""

from __future__ import annotations

import ast
import concurrent.futures
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from aiforge.experiments import (
    GENESIS_HASH,
    SCHEMA_VERSION,
    _canonical_sha256,
    _legacy_canonical_sha256,
    log_run,
    read_runs,
)

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
PKG = SRC / "aiforge"

FORBIDDEN_IMPORTS = frozenset(
    {"uniforge", "unimemory", "unigov", "univerify", "uniskill", "unitie", "uniexec"}
)


def _run_mcp_lines(raw_lines: list[str], data_dir: Path) -> list[dict[str, Any]]:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(data_dir),
        "PYTHONPATH": str(SRC),
        "AIFORGE_DATA_DIR": str(data_dir),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    proc = subprocess.run(
        [sys.executable, "-u", "-m", "aiforge.mcp_server"],
        input="\n".join(raw_lines) + "\n",
        text=True,
        capture_output=True,
        env=env,
        check=True,
    )
    return [json.loads(line) for line in proc.stdout.strip().splitlines()]


class TestAiForgeSmoke(unittest.TestCase):
    def test_active_package_pure_stdlib_and_no_uniforge_imports(self) -> None:
        stdlib = set(sys.stdlib_module_names)
        py_files = [
            p for p in PKG.rglob("*.py") if "modules" not in p.relative_to(PKG).parts
        ]
        self.assertGreaterEqual(len(py_files), 10)
        for path in py_files:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".", 1)[0]
                        self.assertNotIn(top, FORBIDDEN_IMPORTS, f"Forbidden import {alias.name} in {path}")
                        self.assertTrue(top in stdlib or top == "aiforge", f"Non-stdlib import {alias.name} in {path}")
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    top = node.module.split(".", 1)[0]
                    self.assertNotIn(top, FORBIDDEN_IMPORTS, f"Forbidden import {node.module} in {path}")
                    self.assertTrue(top in stdlib or top == "aiforge", f"Non-stdlib import {node.module} in {path}")

    def test_experiment_logger_roundtrip_chain_v02_and_legacy_v01(self) -> None:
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
            self.assertEqual(r0["schema_version"], SCHEMA_VERSION)
            self.assertEqual(stat.S_IMODE(runs_file.stat().st_mode), 0o600)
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
                    git_sha == "UNCOMMITTED"
                    or (len(git_sha) in (40, 64) and all(c in "0123456789abcdef" for c in git_sha)),
                    f"Unexpected git_sha: {git_sha!r}",
                )

            # Verify legacy aiforge-run/0.1 (including non-NFC Unicode) remains readable.
            legacy_file = Path(tmp) / "legacy_runs.jsonl"
            legacy_rec: dict[str, Any] = {
                "schema_version": "aiforge-run/0.1",
                "recorded_at_utc": "2026-12-01T00:00:00+00:00",
                "git_sha": "UNCOMMITTED",
                "prev_hash": GENESIS_HASH,
                "experiment_id": "exp-legacy-01",
                "hypothesis": "Cafe\u0301",
                "falsification_criterion": "Fails if unreadable",
                "seeds": [1],
                "metrics": {"ok": 1},
                "scope_condition": "local_cpu_only",
                "verdict": "EXPERIMENTAL",
                "notes": "",
            }
            legacy_rec["record_sha256"] = _legacy_canonical_sha256(legacy_rec)
            legacy_file.write_text(json.dumps(legacy_rec, ensure_ascii=False) + "\n", encoding="utf-8")
            self.assertEqual(len(read_runs(legacy_file)), 1)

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

    def test_experiment_logger_detects_tamper_delete_reorder_nan_and_torn_tail(self) -> None:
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
            runs_file.write_text("\n".join([orig_lines[0], orig_lines[2]]) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 5. Reorder rows.
            runs_file.write_text(
                "\n".join([orig_lines[0], orig_lines[2], orig_lines[1]]) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 6. Inject raw NaN into JSONL (matches compact or spaced JSON).
            nan_line = re.sub(r'"step"\s*:\s*0', '"step": NaN', orig_lines[0])
            self.assertNotEqual(nan_line, orig_lines[0])
            runs_file.write_text("\n".join([nan_line] + orig_lines[1:]) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 7. Torn tail without trailing newline fails closed.
            runs_file.write_text("\n".join(orig_lines), encoding="utf-8")
            with self.assertRaises(ValueError):
                read_runs(runs_file)

            # 8. Refuses to append onto a tampered chain.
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

    def test_mcp_server_malformed_jsonrpc_stdio_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw_requests = [
                "{not valid json",
                '{"jsonrpc":"2.0","id":0,"method":"tools/call","params":{"name":"aiforge_afir_validate","arguments":{"score":NaN}}}',
                json.dumps([]),
                json.dumps({"jsonrpc": "2.0", "id": 10, "method": "tools/list", "params": []}),
                json.dumps({"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": []}),
                json.dumps({"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "aiforge_afir_validate", "arguments": [1]}}),
                json.dumps({"jsonrpc": "2.0", "id": 99, "method": "tools/list"}),
            ]
            replies = _run_mcp_lines(raw_requests, Path(tmp))
            self.assertEqual(len(replies), len(raw_requests))
            self.assertEqual(replies[0]["error"]["code"], -32700)
            self.assertEqual(replies[1]["error"]["code"], -32700)
            self.assertEqual(replies[2]["error"]["code"], -32600)
            self.assertEqual(replies[3]["error"]["code"], -32602)
            self.assertEqual(replies[4]["error"]["code"], -32602)
            self.assertEqual(replies[5]["error"]["code"], -32602)
            self.assertEqual(replies[6]["id"], 99)
            self.assertGreater(len(replies[6]["result"]["tools"]), 0)


if __name__ == "__main__":
    unittest.main()
