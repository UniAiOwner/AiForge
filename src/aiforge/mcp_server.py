"""Minimal stdlib stdio JSON-RPC 2.0 MCP server for standalone AiForge.

Matches UniForge's dialogue_orchestrator.py contract for `aiforge_dialogue_step`
without fake self-acceptance or external runtime coupling.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from typing import Any

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "aiforge-mcp", "version": "0.1.0"}
_ALLOWED_INCOMING_ACTS = frozenset({"PROPOSE", "CHALLENGE", "EVIDENCE_REPORT"})
_VOLATILE_DRAFT_KEYS = frozenset({"turn", "content_sha256"})


def _reject_nan_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _jsonrpc_error(msg_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": code, "message": message},
    }


def _safe_id(msg: dict[str, Any]) -> str | int | float | None:
    msg_id = msg.get("id")
    if isinstance(msg_id, bool):
        return None
    if isinstance(msg_id, (str, int, float, type(None))):
        if isinstance(msg_id, float) and not math.isfinite(msg_id):
            return None
        return msg_id
    return None


def _draft_sha256(draft: dict[str, Any]) -> str:
    """Hash invariant draft content (excluding turn and content_sha256 so retries match)."""
    invariant = {k: v for k, v in draft.items() if k not in _VOLATILE_DRAFT_KEYS}
    raw = json.dumps(
        invariant,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _require_strict_int(
    args: dict[str, Any],
    key: str,
    default: int,
    *,
    min_value: int | None = None,
) -> int:
    if key not in args:
        return default
    val = args[key]
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"{key} must be an integer")
    if min_value is not None and val < min_value:
        raise ValueError(f"{key} must be >= {min_value}")
    return val


def _require_strict_bool(args: dict[str, Any], key: str, default: bool) -> bool:
    if key not in args:
        return default
    val = args[key]
    if not isinstance(val, bool):
        raise ValueError(f"{key} must be a boolean")
    return val


def _require_strict_str(args: dict[str, Any], key: str, default: str) -> str:
    if key not in args:
        return default
    val = args[key]
    if not isinstance(val, str):
        raise ValueError(f"{key} must be a string")
    return val


def _require_strict_float(args: dict[str, Any], key: str, default: float) -> float:
    if key not in args:
        return default
    val = args[key]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{key} must be a finite number")
    result = float(val)
    if not math.isfinite(result):
        raise ValueError(f"{key} must be a finite number")
    return result


def _require_str_list(args: dict[str, Any], key: str) -> list[str]:
    if key not in args or args[key] is None:
        return []
    val = args[key]
    if not isinstance(val, list):
        raise ValueError(f"{key} must be a list of strings")
    if not all(isinstance(item, str) for item in val):
        raise ValueError(f"{key} items must all be strings")
    return list(val)


def handle_dialogue_step(args: dict[str, Any]) -> dict[str, Any]:
    """Process one bounded dialogue turn (fail-closed: never self-accepts without verified evidence)."""
    if not isinstance(args, dict):
        raise TypeError("arguments must be an object")

    turn = _require_strict_int(args, "turn", 1, min_value=1)
    incoming_act = _require_strict_str(args, "incoming_act", "PROPOSE")
    if incoming_act not in _ALLOWED_INCOMING_ACTS:
        raise ValueError(f"incoming_act must be one of {sorted(_ALLOWED_INCOMING_ACTS)}")
    title = _require_strict_str(args, "title", "Untitled")
    objective = _require_strict_str(args, "objective", "")
    ram_budget_mb = _require_strict_int(args, "ram_budget_mb", 64, min_value=0)
    latency_budget_ms = _require_strict_int(args, "latency_budget_ms", 25, min_value=0)
    failure_kind = _require_strict_str(args, "failure_kind", "NONE")
    seen_hashes = _require_str_list(args, "seen_hashes")
    tests_passed = _require_strict_bool(args, "tests_passed", False)
    uqi_score = _require_strict_float(args, "uqi_score", 0.0)

    raw_last_draft = args.get("last_afir_draft")
    if raw_last_draft is not None and not isinstance(raw_last_draft, dict):
        raise ValueError("last_afir_draft must be an object or null")

    raw_last_tasks = args.get("last_unigov_tasks")
    if raw_last_tasks is not None and not isinstance(raw_last_tasks, list):
        raise ValueError("last_unigov_tasks must be a list or null")
    last_tasks = list(raw_last_tasks) if raw_last_tasks is not None else []

    if (
        incoming_act == "EVIDENCE_REPORT"
        and tests_passed
        and failure_kind == "NONE"
        and uqi_score >= 9.5
        and raw_last_draft
    ):
        # Honest boundary: this minimal server does NOT run Z3/proofs itself, so formal_proven stays False.
        speech_act = "REVISE"
        afir_draft = dict(raw_last_draft)
        unigov_tasks = last_tasks
    else:
        speech_act = "PROPOSE" if turn == 1 else "REVISE"
        afir_draft = {
            "schema_version": "af-ir/0.1",
            "turn": turn,
            "title": title,
            "objective": objective,
            "ram_budget_mb": ram_budget_mb,
            "latency_budget_ms": latency_budget_ms,
            "failure_kind_addressed": failure_kind,
            "assumptions": ["local_cpu_only", "proposer_cannot_self_verify"],
            "falsification_criteria": ["fails_independent_verifier_or_budget"],
        }
        unigov_tasks = last_tasks or [
            {"id": f"AF-T{turn:02d}", "title": f"Verify proposal: {title}", "owner": "uniforge.verifier"}
        ]

    digest = _draft_sha256(afir_draft)
    afir_draft["content_sha256"] = digest
    if digest not in seen_hashes:
        seen_hashes.append(digest)

    return {
        "turn": turn,
        "sender": "aiforge",
        "speech_act": speech_act,
        "formal_proven": False,
        "seen_hashes": seen_hashes,
        "afir_draft": afir_draft,
        "unigov_tasks": unigov_tasks,
    }


TOOLS: list[dict[str, Any]] = [
    {
        "name": "aiforge_dialogue_step",
        "description": "Propose or revise a typed AF-IR v0.1 draft (fail-closed; never self-accepts).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "conversation_id": {"type": "string"},
                "turn": {"type": "integer", "minimum": 1, "maximum": 5},
                "incoming_act": {"type": "string", "enum": ["PROPOSE", "CHALLENGE", "EVIDENCE_REPORT"]},
                "title": {"type": "string"},
                "objective": {"type": "string"},
                "ram_budget_mb": {"type": "integer"},
                "latency_budget_ms": {"type": "integer"},
                "failure_kind": {"type": "string"},
                "seen_hashes": {"type": "array", "items": {"type": "string"}},
                "tests_passed": {"type": "boolean"},
                "uqi_score": {"type": "number"},
                "last_afir_draft": {"type": ["object", "null"]},
                "last_unigov_tasks": {"type": ["array", "null"]},
            },
            "required": ["conversation_id", "turn", "incoming_act", "title", "objective"],
        },
    }
]


def _handle_rpc(msg: Any) -> dict[str, Any] | None:
    if not isinstance(msg, dict):
        return _jsonrpc_error(None, -32600, "Invalid Request")
    msg_id = _safe_id(msg)
    if "jsonrpc" in msg and msg["jsonrpc"] != "2.0":
        return _jsonrpc_error(msg_id, -32600, "Invalid Request")
    method = msg.get("method")
    if not isinstance(method, str) or not method:
        return _jsonrpc_error(msg_id, -32600, "Invalid Request")
    if "params" in msg and msg["params"] is not None and not isinstance(msg["params"], dict):
        return _jsonrpc_error(msg_id, -32602, "Invalid params")

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params")
        if not isinstance(params, dict):
            return _jsonrpc_error(msg_id, -32602, "Invalid params")
        name = params.get("name")
        if not isinstance(name, str) or not name:
            return _jsonrpc_error(msg_id, -32602, "Invalid params: tool name must be a string")
        if "arguments" in params:
            args = params["arguments"]
            if not isinstance(args, dict):
                return _jsonrpc_error(msg_id, -32602, "Invalid params: arguments must be an object")
        else:
            args = {}
        if name != "aiforge_dialogue_step":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": f"Unknown tool: {name}"})}],
                    "isError": True,
                },
            }
        try:
            payload = handle_dialogue_step(args)
        except (ValueError, TypeError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(payload, allow_nan=False)}],
                "structuredContent": payload,
                "isError": False,
            },
        }
    return _jsonrpc_error(msg_id, -32601, f"Method not found: {method}")


def main() -> None:
    for line in sys.stdin:
        s = line.strip()
        if not s:
            continue
        try:
            msg = json.loads(s, parse_constant=_reject_nan_constant)
        except (json.JSONDecodeError, ValueError):
            sys.stdout.write(json.dumps(_jsonrpc_error(None, -32700, "Parse error")) + "\n")
            sys.stdout.flush()
            continue
        resp = _handle_rpc(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, allow_nan=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
