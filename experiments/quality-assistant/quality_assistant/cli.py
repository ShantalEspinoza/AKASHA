"""Reproducible command-line entry point for AKASHA Quality Assistant."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .agent import QualityAgent
from .evidence import run_django_test
from .llm import OllamaModel
from .mcp_client import ReadOnlyMCPClient, MCPError
from .paths import ALLOWED_TESTS, EXPERIMENT_DIR, RUN_DIR
from .rag import LocalRAG


def dump(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def save_run(kind: str, value: dict) -> str:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = RUN_DIR / f"{kind}_{stamp}.json"
    dest.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(dest.relative_to(EXPERIMENT_DIR))


async def inspect_mcp(test_id: str) -> dict:
    async with ReadOnlyMCPClient() as client:
        tools = await client.list_tools()
        receipt = await client.read_test(test_id)
    return {"tools": tools, "request": {"test_id": test_id}, "result": receipt}


class UnavailableMCPClient:
    """Deliberately unavailable tool: reproducible failure branch T-03."""
    async def __aenter__(self):
        raise MCPError("Fallo técnico simulado del transporte MCP (T-03)")

    async def __aexit__(self, *_args):
        return False


async def ask(question: str, model: str, *, adversarial: bool = False,
              unavailable_mcp: bool = False) -> dict:
    rag = LocalRAG(include_adversarial_fixture=adversarial)
    try:
        return await QualityAgent(
            OllamaModel(model), rag=rag,
            mcp_factory=UnavailableMCPClient if unavailable_mcp else ReadOnlyMCPClient,
        ).evaluate(question)
    finally:
        rag.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AKASHA: evidencia de calidad con RAG y MCP")
    sub = parser.add_subparsers(dest="command", required=True)
    search = sub.add_parser("rag", help="Dos consultas documentales con fuentes y líneas")
    search.add_argument("question")
    protocol = sub.add_parser("mcp", help="Invocación MCP real (no es simulación)")
    protocol.add_argument("test_id")
    record = sub.add_parser("record", help="Ejecuta un test Django real, crea recibo local")
    record.add_argument("test_id", choices=[*ALLOWED_TESTS, "all"])
    agent = sub.add_parser("agent", help="Agente con modelo local Ollama y herramientas dinámicas")
    agent.add_argument("question")
    agent.add_argument("--model", default="qwen2.5:3b")
    agent.add_argument("--adversarial", action="store_true",
                       help="Incluye únicamente la muestra no confiable T-04")
    agent.add_argument("--mcp-unavailable", action="store_true",
                       help="Provoca un fallo controlado del transporte MCP T-03")
    args = parser.parse_args(argv)
    if args.command == "rag":
        rag = LocalRAG()
        try:
            output = {"question": args.question, "results": rag.search(args.question)}
        finally:
            rag.close()
        output["trace_file"] = save_run("rag", output)
        dump(output)
    elif args.command == "mcp":
        try:
            output = asyncio.run(inspect_mcp(args.test_id))
        except Exception as exc:
            output = {"status": "tool_unavailable", "error": type(exc).__name__}
        output["trace_file"] = save_run("mcp", output)
        dump(output)
    elif args.command == "record":
        for test_id in ALLOWED_TESTS if args.test_id == "all" else (args.test_id,):
            dump(run_django_test(test_id))
    elif args.command == "agent":
        output = asyncio.run(ask(
            args.question, args.model, adversarial=args.adversarial,
            unavailable_mcp=args.mcp_unavailable,
        ))
        output["trace_file"] = save_run("agent", output)
        dump(output)
        if any(t.get("decision") == "model_unavailable" for t in output["trace"]):
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
