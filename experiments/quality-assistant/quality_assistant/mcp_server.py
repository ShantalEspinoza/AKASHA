"""Minimal read-only MCP stdio server (JSON-RPC, protocol 2025-06-18).

No SDK required; methods and message shapes follow the published MCP specification.
Standard output is reserved for protocol frames, never diagnostics.
"""
from __future__ import annotations

import json
import sys

from .evidence import lookup_test_result

VERSION = "2025-06-18"
TOOL = {
    "name": "consultar_resultado_prueba",
    "description": "Lee un recibo real de una prueba Django preautorizada; nunca ejecuta ni modifica pruebas.",
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "properties": {"test_id": {"type": "string", "enum": [
            "CA03_DRAFT_HIDDEN", "CA03_SUBMITTED_VISIBLE", "CA03_CANNOT_EDIT"
        ]}},
        "required": ["test_id"],
    },
}


def handle(request: dict, state: str) -> tuple[dict | None, str]:
    """Return (JSON-RPC response or None for notification, lifecycle state)."""
    method = request.get("method")
    msg_id = request.get("id")
    if method == "initialize":
        params = request.get("params", {})
        if params.get("protocolVersion") != VERSION:
            return {"jsonrpc": "2.0", "id": msg_id,
                    "error": {"code": -32602, "message": "Unsupported protocol version"}}, "new"
        return {"jsonrpc": "2.0", "id": msg_id, "result": {
            "protocolVersion": VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "akasha-quality-receipts", "version": "0.1.0"},
        }}, "negotiated"
    if method == "notifications/initialized" and state == "negotiated":
        return None, "ready"
    if state != "ready":
        return {"jsonrpc": "2.0", "id": msg_id,
                "error": {"code": -32000, "message": "Not initialized"}}, state
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}, state
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": [TOOL]}}, state
    if method == "tools/call":
        params = request.get("params", {})
        if params.get("name") != TOOL["name"] or not isinstance(params.get("arguments"), dict):
            data = {"status": "invalid_tool", "message": "No se permite esta herramienta."}
        else:
            args = params["arguments"]
            if set(args) != {"test_id"} or not isinstance(args["test_id"], str):
                data = {"status": "invalid_arguments", "message": "Argumentos no válidos."}
            else:
                data = lookup_test_result(args["test_id"])
        return {"jsonrpc": "2.0", "id": msg_id, "result": {
            "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}],
            "isError": data.get("status") not in {"passed", "failed"},
        }}, state
    return {"jsonrpc": "2.0", "id": msg_id,
            "error": {"code": -32601, "message": "Method not found"}}, state


def main() -> None:
    state = "new"
    for raw in sys.stdin.buffer:
        if len(raw) > 64_000:
            continue
        try:
            req = json.loads(raw)
            if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
                continue
            response, state = handle(req, state)
        except (ValueError, TypeError):
            continue
        if response is not None:
            payload = (json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8")
            sys.stdout.buffer.write(payload)
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
