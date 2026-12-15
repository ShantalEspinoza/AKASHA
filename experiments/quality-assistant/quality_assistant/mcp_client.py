"""Actual MCP stdio JSON-RPC client, with handshake, discovery and tool invocation."""
from __future__ import annotations

import asyncio
import json
import sys

from .paths import EXPERIMENT_DIR
from .mcp_server import VERSION


class MCPError(RuntimeError):
    pass


class ReadOnlyMCPClient:
    def __init__(self, server_module: str = "quality_assistant.mcp_server"):
        self.server_module = server_module
        self._process: asyncio.subprocess.Process | None = None
        self._seq = 0

    async def __aenter__(self):
        self._process = await asyncio.create_subprocess_exec(
            sys.executable, "-u", "-m", self.server_module,
            cwd=EXPERIMENT_DIR,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        response = await self._request("initialize", {
            "protocolVersion": VERSION,
            "capabilities": {}, "clientInfo": {"name": "akasha-quality-client", "version": "0.1.0"},
        })
        if response.get("protocolVersion") != VERSION:
            raise MCPError("Versión MCP no negociada")
        await self._notify("notifications/initialized")
        return self

    async def _notify(self, method: str) -> None:
        if not self._process or not self._process.stdin:
            raise MCPError("Servidor MCP no disponible")
        self._process.stdin.write((json.dumps({"jsonrpc": "2.0", "method": method}) + "\n").encode())
        await self._process.stdin.drain()

    async def _request(self, method: str, params: dict) -> dict:
        if not self._process or not self._process.stdin or not self._process.stdout:
            raise MCPError("Servidor MCP no disponible")
        self._seq += 1
        request_id = self._seq
        message = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
        self._process.stdin.write((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))
        await self._process.stdin.drain()
        try:
            line = await asyncio.wait_for(self._process.stdout.readline(), timeout=8)
        except asyncio.TimeoutError as exc:
            raise MCPError("Tiempo de espera MCP excedido") from exc
        if not line:
            raise MCPError("Servidor MCP finalizó sin respuesta")
        if len(line) > 100_000:
            raise MCPError("Respuesta MCP excede tamaño permitido")
        data = json.loads(line)
        if data.get("id") != request_id:
            raise MCPError("Identificador MCP de respuesta incorrecto")
        if "error" in data:
            raise MCPError(data["error"].get("message", "Fallo MCP"))
        return data["result"]

    async def list_tools(self) -> list[dict]:
        response = await self._request("tools/list", {})
        return response["tools"]

    async def read_test(self, test_id: str) -> dict:
        response = await self._request("tools/call", {
            "name": "consultar_resultado_prueba", "arguments": {"test_id": test_id}
        })
        return json.loads(response["content"][0]["text"])

    async def __aexit__(self, *_args):
        if self._process:
            if self._process.stdin:
                self._process.stdin.close()
            try:
                await asyncio.wait_for(self._process.wait(), timeout=2)
            except asyncio.TimeoutError:
                self._process.kill()
                await self._process.wait()
