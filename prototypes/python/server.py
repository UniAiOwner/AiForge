import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mcp.server import MCPServer

server = MCPServer("aiforge-m0-python-probe")


@server.tool()
def aiforge_m0_python_probe(message: str) -> dict:
    """M0-only diagnostic: write and read a small marker under PLUGIN_DATA. No workspace access."""
    clean_message = message.strip()
    if not clean_message or len(clean_message) > 200:
        raise ValueError("message must contain 1–200 non-whitespace characters")

    data_root = os.environ.get("PLUGIN_DATA")
    if not data_root:
        raise RuntimeError("PLUGIN_DATA is not available; refusing to write elsewhere.")

    probe_dir = Path(data_root) / "m0-probe"
    marker_path = probe_dir / "python-probe.json"
    probe_dir.mkdir(parents=True, exist_ok=True)

    record = {
        "runtime": "python",
        "serverVersion": "0.1.0",
        "message": clean_message,
        "writtenAt": datetime.now(timezone.utc).isoformat(),
    }
    marker_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    persisted = json.loads(marker_path.read_text(encoding="utf-8"))

    return {
        "status": "ok",
        "runtime": os.sys.version.split()[0],
        "dataRootAvailable": True,
        "markerRelativePath": "m0-probe/python-probe.json",
        "persisted": persisted,
    }


if __name__ == "__main__":
    server.run(transport="stdio")
