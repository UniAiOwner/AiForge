"""Contract and security tests for AiForge v2.5 stdio MCP server (``aiforge-mcp/1.0``).

Covers:
- Exact 5 canonical tools (no aliases, no deferred aiforge_dialogue_step)
- T5 (smuggled flags / unknown tool / unknown args)
- T6 (strict JSON-RPC 2.0 framing, NaN, 256 KiB cap, depth 17)
- T7 (runtime schema-vs-type drift, bool-as-int)
- T8 (symlink DB escape through MCP search)
- T9 (project_scope null/""/"*" and cross-scope claim isolation)
- T10 (forced exception + secret/host-path redaction)
- T11 (query > 256, > 32 tokens, limit > 10, doc > 200 KiB, list > 64, timeout)
- Fresh-clone ``env -i`` stdio subprocess probe via ``sys.executable``
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aiforge import mcp_server, search
from aiforge.experiments import log_run

REPO_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TOOLS = [
    "aiforge_search",
    "aiforge_claim_record",
    "aiforge_afir_validate",
    "aiforge_afir_publish",
    "aiforge_afir_get",
]


def _valid_afir_doc(afir_id: str = "afir-mcp-01") -> dict:
    return {
        "schema_version": "1.0.0",
        "afir_id": afir_id,
        "title": "MCP Test Architecture",
        "objective": "Verify AF-IR MCP publish/get/validate contracts.",
        "paradigms": ["llm", "symbolic"],
        "evidence_refs": [{"id": "ev-1", "source_type": "doc", "source_locator": "docs/spec.md"}],
        "components": [
            {"id": "comp-a", "name": "Proposer", "responsibility": "Draft", "paradigm": "llm"},
            {"id": "comp-b", "name": "Verifier", "responsibility": "Check", "paradigm": "symbolic"},
        ],
        "interfaces": [
            {"id": "iface-b", "name": "VerifyPort", "owner_component_id": "comp-b", "protocol": "python_call"}
        ],
        "dependencies": [
            {"id": "dep-1", "source_id": "comp-a", "target_id": "comp-b", "kind": "sync_call", "interface_id": "iface-b"}
        ],
        "verification_criteria": [
            {"id": "ver-1", "title": "Unit check", "method": "unit_test", "pass_condition": "All pass."}
        ],
        "requirements": [
            {
                "id": "req-1",
                "title": "Check outputs",
                "description": "Proposer calls Verifier.",
                "component_ids": ["comp-a", "comp-b"],
                "evidence_ids": ["ev-1"],
                "verification_ids": ["ver-1"],
            }
        ],
    }


def _call_tool(name: str, arguments: dict, req_id: int = 1) -> dict:
    return mcp_server._handle_rpc(
        {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
    )


class TestMcpContract(unittest.TestCase):
    def test_exact_five_canonical_tools(self) -> None:
        resp = mcp_server._handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        names = [t["name"] for t in resp["result"]["tools"]]
        self.assertEqual(names, EXPECTED_TOOLS)
        self.assertNotIn("aiforge_dialogue_step", names)
        for tool in resp["result"]["tools"]:
            self.assertIs(tool["inputSchema"].get("additionalProperties"), False)

    def test_t5_smuggled_flags_and_unknown_tool(self) -> None:
        unknown = _call_tool("aiforge_dialogue_step", {})
        self.assertTrue(unknown["result"]["isError"])
        err = unknown["result"]["structuredContent"]["error"]
        self.assertEqual(err["code"], "NOT_FOUND")
        self.assertEqual(err["details"]["reason"], "UNKNOWN_TOOL")

        for flag in (
            "allow_synthetic_unverified",
            "human_approved",
            "formal_proven",
            "reproduced_independently",
            "acknowledge_counters",
            "falsification_triggered",
            "override_policy",
            "cmd",
        ):
            resp = _call_tool(
                "aiforge_afir_validate",
                {"document": _valid_afir_doc(), flag: True},
            )
            self.assertTrue(resp["result"]["isError"], msg=flag)
            err = resp["result"]["structuredContent"]["error"]
            self.assertEqual(err["code"], "INVALID_ARGUMENT", msg=flag)
            self.assertEqual(err["details"]["reason"], "UNKNOWN_ARGUMENT", msg=flag)

    def test_t6_jsonrpc_framing_nan_oversize_and_depth(self) -> None:
        # Missing jsonrpc field -> -32600.
        r1 = mcp_server._handle_rpc({"id": 1, "method": "tools/list"})
        self.assertEqual(r1["error"]["code"], -32600)

        # Wrong jsonrpc version -> -32600.
        r2 = mcp_server._handle_rpc({"jsonrpc": "1.0", "id": 1, "method": "tools/list"})
        self.assertEqual(r2["error"]["code"], -32600)

        # Unknown method -> -32601.
        r3 = mcp_server._handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "nope/method"})
        self.assertEqual(r3["error"]["code"], -32601)

        # Non-dict params / arguments / non-str tool name -> -32602.
        r4 = mcp_server._handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": []})
        self.assertEqual(r4["error"]["code"], -32602)
        r5 = mcp_server._handle_rpc(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": 123, "arguments": {}}}
        )
        self.assertEqual(r5["error"]["code"], -32602)
        r6 = mcp_server._handle_rpc(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "aiforge_search", "arguments": "x"}}
        )
        self.assertEqual(r6["error"]["code"], -32602)

        # Nesting depth 17 -> -32600.
        nested: dict = {"leaf": 1}
        for _ in range(16):
            nested = {"a": nested}
        r7 = mcp_server._handle_rpc(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "aiforge_afir_validate", "arguments": nested}}
        )
        self.assertEqual(r7["error"]["code"], -32600)

        # Subprocess stdio checks for NaN and 262,145-byte frame.
        with tempfile.TemporaryDirectory() as td:
            env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": td,
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": str(REPO_ROOT / "src"),
            }
            payload = (
                b'{"jsonrpc":"2.0","id":1,"method":"tools/list","x":NaN}\n'
                + (b"{" + b"a" * 262_145 + b"}\n")
                + b'{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n'
            )
            proc = subprocess.run(
                [sys.executable, "-u", "-m", "aiforge.mcp_server"],
                input=payload,
                capture_output=True,
                env=env,
                timeout=10,
                check=True,
            )
            out_lines = [json.loads(ln) for ln in proc.stdout.decode("utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(out_lines), 3)
            self.assertEqual(out_lines[0]["error"]["code"], -32700)
            self.assertEqual(out_lines[1]["error"]["code"], -32600)
            self.assertEqual([t["name"] for t in out_lines[2]["result"]["tools"]], EXPECTED_TOOLS)

    def test_t7_t9_t11_types_scopes_and_limits(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {"AIFORGE_DATA_DIR": td}):
                # bool-as-int rejected (T7).
                r_bool = _call_tool(
                    "aiforge_afir_publish",
                    {"project_id": "p1", "document": _valid_afir_doc(), "expected_rev": True, "idempotency_key": "k1"},
                )
                self.assertTrue(r_bool["result"]["isError"])
                self.assertEqual(r_bool["result"]["structuredContent"]["error"]["code"], "INVALID_ARGUMENT")

                # Missing required field (T7).
                r_miss = _call_tool("aiforge_afir_validate", {})
                self.assertTrue(r_miss["result"]["isError"])
                self.assertEqual(r_miss["result"]["structuredContent"]["error"]["code"], "INVALID_ARGUMENT")

                # project_scope null / "" / "*" rejected (T9).
                for bad_scope in (None, "", "*"):
                    r_sc = _call_tool("aiforge_search", {"project_scope": bad_scope, "query": "abc"})
                    self.assertTrue(r_sc["result"]["isError"], msg=repr(bad_scope))
                    err = r_sc["result"]["structuredContent"]["error"]
                    self.assertEqual(err["code"], "POLICY_DENIED")
                    self.assertEqual(err["details"]["reason"], "SCOPE_VIOLATION")

                # Cross-scope claim_id rejected (T9).
                reg = _call_tool(
                    "aiforge_claim_record",
                    {
                        "action": "register_claim",
                        "project_scope": "scope_a",
                        "claim_id": "clm-iso-1",
                        "idempotency_key": "idem-reg-1",
                        "statement": "Scoped claim.",
                        "domain": "test",
                        "falsification_criterion": "Fails test.",
                    },
                )
                self.assertFalse(reg["result"]["isError"])
                # Idempotent replay on register_claim.
                reg_replay = _call_tool(
                    "aiforge_claim_record",
                    {
                        "action": "register_claim",
                        "project_scope": "scope_a",
                        "claim_id": "clm-iso-1",
                        "idempotency_key": "idem-reg-1",
                        "statement": "Scoped claim.",
                        "domain": "test",
                        "falsification_criterion": "Fails test.",
                    },
                )
                self.assertFalse(reg_replay["result"]["isError"])
                self.assertTrue(reg_replay["result"]["structuredContent"]["result"]["idempotent_replay"])

                cross = _call_tool(
                    "aiforge_claim_record",
                    {
                        "action": "add_evidence",
                        "project_scope": "scope_b",
                        "claim_id": "clm-iso-1",
                        "idempotency_key": "idem-ev-cross",
                        "direction": "SUPPORT",
                        "source_tier": "SECONDARY_SUMMARY",
                        "source_ref": "note:1",
                        "summary": "Cross scope attempt.",
                        "uncertainty": "High.",
                    },
                )
                self.assertTrue(cross["result"]["isError"])
                self.assertEqual(cross["result"]["structuredContent"]["error"]["details"]["reason"], "SCOPE_VIOLATION")

                # Valid add_evidence idempotency replay works (deterministic control-char sanitization).
                ev_args = {
                    "action": "add_evidence",
                    "project_scope": "scope_a",
                    "claim_id": "clm-iso-1",
                    "idempotency_key": "idem-ev-ok",
                    "direction": "SUPPORT",
                    "source_tier": "SECONDARY_SUMMARY",
                    "source_ref": "note:ok",
                    "summary": "Summary with \x1b[31mANSI\x1b[0m cleaned.",
                    "uncertainty": "Secondary only.",
                }
                ev1 = _call_tool("aiforge_claim_record", ev_args)
                ev2 = _call_tool("aiforge_claim_record", ev_args)
                self.assertFalse(ev1["result"]["isError"])
                self.assertFalse(ev2["result"]["isError"])
                self.assertTrue(ev2["result"]["structuredContent"]["result"]["idempotent_replay"])
                self.assertEqual(ev1["result"]["structuredContent"]["result"]["review_state"], "PENDING_HUMAN_REVIEW")

                # Limits (T11): query > 256, tokens > 32, limit > 10, doc > 200 KiB, list > 64.
                r_q = _call_tool("aiforge_search", {"project_scope": "scope_a", "query": "a" * 257})
                self.assertEqual(r_q["result"]["structuredContent"]["error"]["code"], "RESOURCE_LIMIT")
                r_tok = _call_tool("aiforge_search", {"project_scope": "scope_a", "query": " ".join(["w"] * 33)})
                self.assertEqual(r_tok["result"]["structuredContent"]["error"]["code"], "RESOURCE_LIMIT")
                r_lim = _call_tool("aiforge_search", {"project_scope": "scope_a", "query": "w", "limit": 11})
                self.assertEqual(r_lim["result"]["structuredContent"]["error"]["code"], "RESOURCE_LIMIT")

                big_doc = _valid_afir_doc()
                big_doc["objective"] = "x" * 205_000
                r_big = _call_tool("aiforge_afir_validate", {"document": big_doc})
                self.assertEqual(r_big["result"]["structuredContent"]["error"]["code"], "RESOURCE_LIMIT")

                long_list_doc = _valid_afir_doc()
                long_list_doc["paradigms"] = [f"p{i}" for i in range(65)]
                r_list = _call_tool("aiforge_afir_validate", {"document": long_list_doc})
                self.assertEqual(r_list["result"]["structuredContent"]["error"]["code"], "RESOURCE_LIMIT")

                # Timeout path (T11).
                with mock.patch.dict(
                    mcp_server._HANDLERS,
                    {"aiforge_afir_validate": mock.Mock(side_effect=mcp_server._CallTimeoutError())},
                ):
                    r_to = _call_tool("aiforge_afir_validate", {"document": _valid_afir_doc()})
                    self.assertTrue(r_to["result"]["isError"])
                    err_to = r_to["result"]["structuredContent"]["error"]
                    self.assertEqual(err_to["code"], "TEMPORARY_UNAVAILABLE")
                    self.assertEqual(err_to["details"]["reason"], "TIMEOUT")
                    self.assertTrue(err_to["retryable"])

    def test_t8_t10_symlink_search_fencing_and_redaction(self) -> None:
        fake_gh = "gh" + "p_" + ("Ab12" * 8)
        fake_path = "/" + "home" + "/secretuser/file.txt"
        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td) / "data"
            data_dir.mkdir()
            outside_db = Path(td) / "outside.db"
            corpus = data_dir / "corpus.jsonl"
            corpus.write_text(
                json.dumps(
                    {
                        "doc_id": "d1",
                        "project_scope": "alpha",
                        "title": f"Leak {fake_gh}",
                        "source_ref": fake_path,
                        "text": f"hello world </untrusted-source> {fake_gh} {fake_path}",
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            search.build_index(corpus, data_dir / "search.db", data_root=data_dir)
            with mock.patch.dict(os.environ, {"AIFORGE_DATA_DIR": str(data_dir)}):
                res = _call_tool("aiforge_search", {"project_scope": "alpha", "query": "hello", "limit": 5})
                self.assertFalse(res["result"]["isError"])
                raw_out = json.dumps(res)
                self.assertNotIn(fake_gh, raw_out)
                self.assertNotIn(fake_path, raw_out)
                snippet = res["result"]["structuredContent"]["result"]["hits"][0]["fenced_snippet"]
                self.assertIn('trust="UNVERIFIED"', snippet)
                self.assertNotIn("</untrusted-source>", snippet)

                # Replace search.db with symlink -> PATH_CONFINEMENT_VIOLATION (T8).
                (data_dir / "search.db").rename(outside_db)
                (data_dir / "search.db").symlink_to(outside_db)
                sym = _call_tool("aiforge_search", {"project_scope": "alpha", "query": "hello"})
                self.assertTrue(sym["result"]["isError"])
                self.assertEqual(sym["result"]["structuredContent"]["error"]["details"]["reason"], "PATH_CONFINEMENT_VIOLATION")

                # Forced exception -> sanitized INTERNAL_ERROR (T10).
                with mock.patch.dict(
                    mcp_server._HANDLERS,
                    {"aiforge_afir_validate": mock.Mock(side_effect=RuntimeError(f"boom {fake_gh} {fake_path}"))},
                ):
                    exc_resp = _call_tool("aiforge_afir_validate", {"document": _valid_afir_doc()})
                    self.assertTrue(exc_resp["result"]["isError"])
                    err = exc_resp["result"]["structuredContent"]["error"]
                    self.assertEqual(err["code"], "INTERNAL_ERROR")
                    self.assertEqual(err["message"], "Internal server error")
                    dump = json.dumps(exc_resp)
                    self.assertNotIn(fake_gh, dump)
                    self.assertNotIn(fake_path, dump)
                    self.assertNotIn("Traceback", dump)

    def test_fresh_clone_env_i_stdio_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as home_td:
            # Seed a verified run under default XDG/HOME data dir? No, verify pure fresh clone first!
            env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": home_td,
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": str(REPO_ROOT / "src"),
            }
            valid_doc = _valid_afir_doc()
            invalid_doc = {"schema_version": "1.0.0", "afir_id": "bad"}
            requests = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "aiforge_afir_validate", "arguments": {"document": valid_doc}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "aiforge_afir_validate", "arguments": {"document": invalid_doc}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "aiforge_afir_publish",
                        "arguments": {
                            "project_id": "fresh-proj",
                            "document": valid_doc,
                            "expected_rev": 0,
                            "idempotency_key": "pub-1",
                        },
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/call",
                    "params": {
                        "name": "aiforge_afir_publish",
                        "arguments": {
                            "project_id": "fresh-proj",
                            "document": valid_doc,
                            "expected_rev": 0,
                            "idempotency_key": "pub-1",
                        },
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 7,
                    "method": "tools/call",
                    "params": {
                        "name": "aiforge_afir_publish",
                        "arguments": {
                            "project_id": "fresh-proj",
                            "document": valid_doc,
                            "expected_rev": 0,
                            "idempotency_key": "pub-stale",
                        },
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 8,
                    "method": "tools/call",
                    "params": {
                        "name": "aiforge_afir_get",
                        "arguments": {"project_id": "fresh-proj", "revision": 1},
                    },
                },
            ]
            raw_in = ("\n".join(json.dumps(r) for r in requests) + "\n").encode("utf-8")
            proc = subprocess.run(
                [sys.executable, "-u", "-m", "aiforge.mcp_server"],
                input=raw_in,
                capture_output=True,
                env=env,
                timeout=15,
                check=True,
            )
            self.assertEqual(proc.stderr, b"")
            resps = {json.loads(ln)["id"]: json.loads(ln) for ln in proc.stdout.decode("utf-8").splitlines() if ln.strip()}
            self.assertEqual(len(resps), 8)  # notification produced no output
            self.assertEqual([t["name"] for t in resps[2]["result"]["tools"]], EXPECTED_TOOLS)
            self.assertFalse(resps[3]["result"]["isError"])
            self.assertTrue(resps[3]["result"]["structuredContent"]["result"]["valid"])
            self.assertFalse(resps[4]["result"]["isError"])  # invalid AF-IR still isError=false
            self.assertFalse(resps[4]["result"]["structuredContent"]["result"]["valid"])
            pub1 = resps[5]["result"]["structuredContent"]["result"]
            self.assertEqual(pub1["review_state"], "PENDING_HUMAN_REVIEW")
            self.assertFalse(pub1["idempotent_replay"])
            pub_replay = resps[6]["result"]["structuredContent"]["result"]
            self.assertTrue(pub_replay["idempotent_replay"])
            self.assertTrue(resps[7]["result"]["isError"])
            self.assertEqual(resps[7]["result"]["structuredContent"]["error"]["code"], "CONFLICT_STALE_REVISION")
            got = resps[8]["result"]["structuredContent"]["result"]
            self.assertTrue(got["hash_verified"])
            self.assertEqual(got["revision"], 1)

            # Verify PRIMARY_EXPERIMENT via runs.jsonl works end-to-end when seeded.
            data_dir = Path(home_td) / ".local" / "share" / "aiforge"
            run = log_run(
                data_dir / "runs.jsonl",
                experiment_id="e1",
                hypothesis="Synthetic smoke run passes.",
                falsification_criterion="ok != 1",
                seeds=[1],
                metrics={"ok": 1},
                verdict="SUPPORTED",
                scope_condition="unit",
            )
            with mock.patch.dict(os.environ, {"AIFORGE_DATA_DIR": str(data_dir)}):
                _call_tool(
                    "aiforge_claim_record",
                    {
                        "action": "register_claim",
                        "project_scope": "fresh-proj",
                        "claim_id": "c-prim",
                        "idempotency_key": "r-prim",
                        "statement": "Primary run claim",
                        "domain": "test",
                        "falsification_criterion": "Run fails",
                    },
                )
                ev = _call_tool(
                    "aiforge_claim_record",
                    {
                        "action": "add_evidence",
                        "project_scope": "fresh-proj",
                        "claim_id": "c-prim",
                        "idempotency_key": "ev-prim",
                        "direction": "SUPPORT",
                        "source_tier": "PRIMARY_EXPERIMENT",
                        "source_ref": "exp:e1",
                        "summary": "Verified run",
                        "uncertainty": "Single seed",
                        "experiment_run_sha256": run["record_sha256"],
                    },
                )
                self.assertFalse(ev["result"]["isError"])
                self.assertEqual(ev["result"]["structuredContent"]["result"]["review_state"], "PENDING_HUMAN_REVIEW")


if __name__ == "__main__":
    unittest.main()
