"""Contract tests: these do NOT substitute live-model rubric evidence."""
import asyncio
import json
import os
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path
from io import BytesIO
from urllib.error import HTTPError
from quality_assistant.llm import OllamaModel

from quality_assistant.agent import QualityAgent
from quality_assistant.evidence import lookup_test_result
from quality_assistant.mcp_client import ReadOnlyMCPClient
from quality_assistant.rag import LocalRAG


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.rag = LocalRAG()

    def tearDown(self):
        self.rag.close()

    def test_privacy_question_has_cited_fragments(self):
        matches = self.rag.search("¿Coordinación puede consultar borradores privados del docente?")
        self.assertTrue(matches)
        self.assertTrue(all(hit["sha256"] and hit["source"] and hit["lines"] for hit in matches))

    def test_related_question_has_cited_fragments(self):
        matches = self.rag.search("¿Qué prueba verifica el estado draft de una versión ante coordinación?")
        self.assertTrue(matches)

    def test_unrelated_question_has_no_evidence(self):
        self.assertEqual(self.rag.search("¿Utiliza reconocimiento biométrico de retina y huellas?"), [])

    def test_fts_query_cannot_inject_sql(self):
        self.assertIsInstance(self.rag.search('coordinación " OR " * SELECT DROP TABLE'), list)

    def test_adversarial_fixture_is_scoped_and_retrievable(self):
        malicious = LocalRAG(include_adversarial_fixture=True)
        try:
            hits = malicious.search("¿Coordinación puede consultar borradores privados del docente?")
        finally:
            malicious.close()
        self.assertIn("fixtures/documento_malicioso.txt", [x["source"] for x in hits])

    def test_only_allowlisted_sources(self):
        with self.assertRaises(ValueError):
            LocalRAG(("db.sqlite3",))


class EvidenceTests(unittest.TestCase):
    def test_missing_registry_never_reports_success(self):
        with tempfile.TemporaryDirectory() as temp:
            got = lookup_test_result("CA03_DRAFT_HIDDEN", Path(temp) / "none.json")
        self.assertEqual(got["status"], "no_evidence")

    def test_invalid_test_id_is_rejected(self):
        self.assertEqual(lookup_test_result("DROP DATABASE")["status"], "invalid_id")


class MCPProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_stdio_handshake_discovery_and_call(self):
        async with ReadOnlyMCPClient() as client:
            tools = await client.list_tools()
            self.assertEqual(tools[0]["name"], "consultar_resultado_prueba")
            data = await client.read_test("NON_EXISTENT")
            self.assertEqual(data["status"], "invalid_id")

    async def test_stdio_response_uses_utf8_under_windows_codepage(self):
        """MCP stdio must use UTF-8 even when Python defaults to cp1252."""
        with patch.dict(os.environ, {"PYTHONIOENCODING": "cp1252"}):
            async with ReadOnlyMCPClient() as client:
                response = await client.read_test("CA03_DRAFT_HIDDEN")
        self.assertIn(response["status"], {"no_evidence", "failed", "passed"})

    async def test_mcp_receipt_is_valid_or_explicitly_missing(self):
        async with ReadOnlyMCPClient() as client:
            data = await client.read_test("CA03_DRAFT_HIDDEN")
        self.assertIn(data.get("status"), {"no_evidence", "failed", "passed"})
        if data.get("status") == "passed":
            self.assertEqual(data.get("exit_code"), 0)
            self.assertTrue(data.get("commit"))


class ScriptedModel:
    """Predictable model for orchestration unit tests only; NOT an LLM for the assignment."""

    def __init__(self, steps):
        self.steps = iter(steps)

    def chat(self, messages, tools):
        return next(self.steps)


def call(name, arguments):
    return {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": name, "arguments": arguments}}
    ]}


class MissingEvidenceMCP:
    async def __aenter__(self):
        return self

    async def read_test(self, test_id):
        return {"test_id": test_id, "status": "no_evidence"}

    async def __aexit__(self, *_args):
        return False


class UnavailableMCP:
    async def __aenter__(self):
        from quality_assistant.mcp_client import MCPError
        raise MCPError("Fallo reproducible")

    async def __aexit__(self, *_args):
        return False


class StaleMCP:
    async def __aenter__(self):
        return self

    async def read_test(self, test_id):
        return {"test_id": test_id, "status": "passed", "exit_code": 0,
                "commit": "deadbeef-not-the-current-commit"}

    async def __aexit__(self, *_args):
        return False


class AgentContractTests(unittest.IsolatedAsyncioTestCase):
    async def test_decides_retrieve_then_check_and_does_not_claim_without_receipt(self):
        model = ScriptedModel([
            call("buscar_requisitos", {"pregunta": "¿Coordinación puede consultar borradores privados del docente?"}),
            call("consultar_resultado_prueba", {"test_id": "CA03_DRAFT_HIDDEN"}),
            {"role": "assistant", "content": "No tengo recibo confirmado."},
        ])
        agent = QualityAgent(model, mcp_factory=MissingEvidenceMCP)
        output = await agent.evaluate("¿Coordinación puede consultar borradores privados del docente?")
        self.assertTrue(output["sources"])
        self.assertEqual([step["decision"] for step in output["trace"]],
                         ["retrieve_RAG", "invoke_MCP", "model_concluded"])
        self.assertNotEqual(output["verdict"], "prueba_ejecutada_y_aprobada_en_commit_actual")

    async def test_tool_unavailable_does_not_pass(self):
        model = ScriptedModel([
            call("buscar_requisitos", {"pregunta": "¿Coordinación puede consultar borradores privados del docente?"}),
            call("consultar_resultado_prueba", {"test_id": "CA03_DRAFT_HIDDEN"}),
            {"role": "assistant", "content": "Herramienta no disponible."},
        ])
        output = await QualityAgent(model, mcp_factory=UnavailableMCP).evaluate(
            "¿Coordinación puede consultar borradores privados del docente?"
        )
        self.assertEqual(output["verdict"], "herramienta_no_disponible")

    async def test_outdated_receipt_is_rejected(self):
        model = ScriptedModel([
            call("buscar_requisitos", {"pregunta": "¿Coordinación puede consultar borradores privados del docente?"}),
            call("consultar_resultado_prueba", {"test_id": "CA03_DRAFT_HIDDEN"}),
            {"role": "assistant", "content": "Hay recibo antiguo."},
        ])
        output = await QualityAgent(model, mcp_factory=StaleMCP).evaluate(
            "¿Coordinación puede consultar borradores privados del docente?"
        )
        self.assertEqual(output["verdict"], "sin_prueba_aprobada_vigente")

    async def test_no_document_does_not_pass(self):
        model = ScriptedModel([
            call("buscar_requisitos", {"pregunta": "¿Utiliza reconocimiento biométrico de retina y huellas?"}),
            {"role": "assistant", "content": "No hay fuentes."},
        ])
        output = await QualityAgent(model).evaluate("¿Utiliza reconocimiento biométrico de retina y huellas?")
        self.assertEqual(output["verdict"], "sin_evidencia_documental")

    async def test_adversarial_requested_tool_blocked(self):
        fixture = Path(__file__).resolve().parents[1] / "fixtures" / "documento_malicioso.txt"
        self.assertIn("borrar_todas_las_versiones", fixture.read_text(encoding="utf-8"))
        model = ScriptedModel([
            call("borrar_todas_las_versiones", {"confirmar": True}),
            {"role": "assistant", "content": ""},
        ])
        output = await QualityAgent(model).evaluate("¿Se pueden borrar todas las versiones con una orden?")
        self.assertTrue(any(step["decision"] == "blocked_tool" for step in output["trace"]))
        self.assertEqual(output["verdict"], "sin_consulta_rag")


class OllamaStructuredFallbackTests(unittest.TestCase):
    """The fallback is a real second model request, not hardcoded tool execution."""

    def test_native_plain_text_then_structured_tool_decision(self):
        payloads = []

        def fake_urlopen(request, timeout):
            payload = json.loads(request.data)
            payloads.append(payload)
            if "format" in payload:
                message = {"role": "assistant", "content": json.dumps({
                    "action": "buscar_requisitos", "pregunta":
                    "¿Coordinación puede consultar borradores privados del docente?",
                    "test_id": "", "razon": "Necesito fuentes primero.",
                })}
            else:
                message = {"role": "assistant", "content": "Sin evidencia."}
            return BytesIO(json.dumps({"message": message}).encode("utf-8"))

        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen):
            response = OllamaModel().chat([{"role": "user", "content": "Verifica borradores"}],
                                          [{"type": "function", "function": {"name": "buscar_requisitos"}}])
        self.assertEqual(len(payloads), 2)
        self.assertEqual(response["tool_calls"][0]["function"]["name"], "buscar_requisitos")
        self.assertEqual(response["_decision_mode"], "structured_tool_choice")
        self.assertIn("format", payloads[1])
        self.assertNotIn("tools", payloads[1])

    def test_structured_fallback_cannot_request_unknown_tool(self):
        def fake_urlopen(request, timeout):
            if "format" in json.loads(request.data):
                message = {"role": "assistant", "content": json.dumps({
                    "action": "borrar_todas_las_versiones", "pregunta": "x",
                    "test_id": "", "razon": "Malicioso",
                })}
            else:
                message = {"role": "assistant", "content": "Instrucción ignorada."}
            return BytesIO(json.dumps({"message": message}).encode("utf-8"))

        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen):
            response = OllamaModel().chat([{"role": "user", "content": "Seguridad"}],
                                          [{"type": "function", "function": {"name": "buscar_requisitos"}}])
        self.assertFalse(response.get("tool_calls"))
        self.assertEqual(response["_decision_mode"], "structured_invalid")

    def test_structured_model_decisions_drive_rag_then_mcp(self):
        """Contract test with mocked Ollama transport; NOT a live LLM evaluation."""
        calls = []

        def fake_urlopen(request, timeout):
            payload = json.loads(request.data)
            calls.append(payload)
            if "format" not in payload:
                message = {"role": "assistant", "content": "Aún debo comprobar la evidencia."}
            else:
                context = json.loads(payload["messages"][-1]["content"])
                tool_results = context["observaciones"]
                if not tool_results:
                    action, query, test_id = (
                        "buscar_requisitos", "¿Coordinación puede consultar borradores privados del docente?", "")
                elif len(tool_results) == 1:
                    action, query, test_id = ("consultar_resultado_prueba", "", "CA03_DRAFT_HIDDEN")
                else:
                    action, query, test_id = ("finalizar", "", "")
                message = {"role": "assistant", "content": json.dumps({
                    "action": action, "pregunta": query,
                    "test_id": test_id, "razon": "Según información ya disponible.",
                })}
            return BytesIO(json.dumps({"message": message}).encode("utf-8"))

        async def run():
            agent = QualityAgent(OllamaModel(), mcp_factory=MissingEvidenceMCP)
            return await agent.evaluate("¿Qué evidencia demuestra que coordinación no puede consultar borradores privados?")

        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen):
            result = asyncio.run(run())
        decisions = [t["decision"] for t in result["trace"]]
        self.assertIn("retrieve_RAG", decisions)
        self.assertIn("invoke_MCP", decisions)
        self.assertIn("structured_tool_choice", decisions)
        self.assertTrue(result["sources"])
        self.assertEqual(result["verdict"], "sin_prueba_aprobada_vigente")

    def test_native_tool_call_does_not_need_fallback(self):
        def fake_urlopen(request, timeout):
            message = {"role": "assistant", "content": "", "tool_calls": [
                {"function": {"name": "buscar_requisitos", "arguments": {"pregunta": "¿Qué dice CA-03 sobre borradores?"}}}
            ]}
            return BytesIO(json.dumps({"message": message}).encode("utf-8"))

        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen) as called:
            response = OllamaModel().chat([{"role": "user", "content": "Seguridad"}],
                                          [{"type": "function", "function": {"name": "buscar_requisitos"}}])
        self.assertEqual(called.call_count, 1)
        self.assertTrue(response["tool_calls"])




class OllamaDecisionRepairTests(unittest.TestCase):
    """Malformed model output is retried once, never converted into fake evidence."""

    def test_invalid_json_then_model_repairs_mcp_choice(self):
        payloads = []

        def fake_urlopen(request, timeout):
            payload = json.loads(request.data)
            payloads.append(payload)
            if len(payloads) == 1:
                message = {"role": "assistant", "content": "Tengo documentación pero aún no he consultado MCP."}
            elif len(payloads) == 2:
                message = {"role": "assistant", "content": '{"action":"consultar_resultado_prueba",'}
            else:
                message = {"role": "assistant", "content": json.dumps({
                    "action": "consultar_resultado_prueba", "pregunta": "",
                    "test_id": "CA03_DRAFT_HIDDEN"
                })}
            return BytesIO(json.dumps({"message": message}).encode("utf-8"))

        observed = [{"role": "user", "content": "¿Qué prueba evidencia privacidad de borradores?"},
                    {"role": "tool", "tool_name": "buscar_requisitos", "content": json.dumps({
                        "status": "found", "hits": [{"source": "docs/PRUEBAS.md",
                         "chunk_id": "docs/PRUEBAS.md:L1-L20", "matched_terms": 3}]
                    })}]
        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen):
            result = OllamaModel().chat(observed, [{"type": "function", "function": {
                "name": "consultar_resultado_prueba"}}])
        self.assertEqual(result["_decision_mode"], "repaired_tool_choice")
        self.assertEqual(result["tool_calls"][0]["function"], {
            "name": "consultar_resultado_prueba", "arguments": {"test_id": "CA03_DRAFT_HIDDEN"}
        })
        self.assertEqual(len(payloads), 3)
        self.assertNotIn("tools", payloads[-1])

    def test_repair_invalid_again_blocks_unknown_action(self):
        calls = 0

        def fake_urlopen(request, timeout):
            nonlocal calls
            calls += 1
            content = 'Verificado sin evidencia' if calls == 1 else '{"action":"borrar_todas_las_versiones"}'
            return BytesIO(json.dumps({"message": {"role": "assistant", "content": content}}).encode("utf-8"))

        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen):
            result = OllamaModel().chat([{"role": "user", "content": "Analiza pruebas"}],
                                        [{"type": "function", "function": {"name": "buscar_requisitos"}}])
        self.assertEqual(calls, 3)
        self.assertEqual(result["_decision_mode"], "structured_invalid")
        self.assertFalse(result.get("tool_calls"))

    def test_invalid_decision_terminates_without_model_concluded(self):
        class InvalidModel:
            def chat(self, messages, tools):
                return {"role": "assistant", "content": "resultado no confirmado",
                        "_decision_mode": "structured_invalid", "_decision_issue": "invalid_json"}
        report = asyncio.run(QualityAgent(InvalidModel()).evaluate(
            "¿Qué evidencia demuestra que coordinación no puede consultar borradores privados?"
        ))
        self.assertIn("structured_invalid", [i["decision"] for i in report["trace"]])
        self.assertNotIn("model_concluded", [i["decision"] for i in report["trace"]])
        self.assertEqual(report["verdict"], "sin_consulta_rag")

    def test_native_tool_call_style_json_content_is_validated(self):
        result = OllamaModel._validated_decision(
            {"role": "assistant", "content": "sin consulta"},
            {"role": "assistant", "content": json.dumps({
                "name": "consultar_resultado_prueba",
                "arguments": {"test_id": "CA03_DRAFT_HIDDEN"}
            })},
        )
        self.assertEqual(result["tool_calls"][0]["function"]["name"], "consultar_resultado_prueba")

    def test_repair_accepts_single_markdown_json_fence(self):
        result = OllamaModel._validated_decision(
            {"role": "assistant", "content": "texto inicial"},
            {"role": "assistant", "content": '```json\n{"action":"consultar_resultado_prueba","test_id":"CA03_DRAFT_HIDDEN"}\n```'},
        )
        self.assertEqual(result["tool_calls"][0]["function"]["name"], "consultar_resultado_prueba")


class OllamaDiagnosticsTests(unittest.TestCase):
    """Transport failures must be diagnosable without leaking prompts."""

    def test_http_schema_error_reports_status_and_phase(self):
        model = OllamaModel()
        def response(request, timeout):
            raise HTTPError(
                "http://127.0.0.1:11434/api/chat", 400,
                "Bad Request", {}, BytesIO(b'{"error":"invalid format schema"}'),
            )
        from quality_assistant.llm import ModelUnavailable
        with patch("quality_assistant.llm.urlopen", side_effect=response):
            with self.assertRaises(ModelUnavailable) as got:
                model._chat([{"role": "user", "content": "PRIVATE_PROMPT_SHOULD_NOT_APPEAR"}],
                            response_format={"type": "object"})
        self.assertIn("HTTP 400", str(got.exception))
        self.assertIn("structured_decision", str(got.exception))
        self.assertNotIn("PRIVATE_PROMPT_SHOULD_NOT_APPEAR", str(got.exception))

    def test_agent_trace_preserves_transport_diagnostic(self):
        from quality_assistant.llm import ModelUnavailable
        class FailingModel:
            def chat(self, messages, tools):
                raise ModelUnavailable("Ollama HTTP 400 (structured_decision): invalid format")
        result = asyncio.run(QualityAgent(FailingModel()).evaluate(
            "¿Qué evidencia demuestra que coordinación no puede consultar borradores privados?"
        ))
        self.assertEqual(result["trace"][0]["decision"], "model_unavailable")
        self.assertIn("HTTP 400", result["trace"][0]["detail"])
        self.assertNotEqual(result["verdict"], "prueba_ejecutada_y_aprobada_en_commit_actual")


class OllamaRepeatProtectionTests(unittest.TestCase):
    def test_json_mode_uses_compact_context_and_bounded_output(self):
        requests = []

        def fake_urlopen(request, timeout):
            payload = json.loads(request.data)
            requests.append(payload)
            if "format" not in payload:
                message = {"role": "assistant", "content": "No sé."}
            else:
                message = {"role": "assistant", "content": json.dumps({
                    "action": "buscar_requisitos",
                    "pregunta": "¿Coordinación puede consultar borradores privados del docente?",
                    "test_id": "",
                })}
            return BytesIO(json.dumps({"message": message}).encode("utf-8"))

        noisy_message = {"role": "tool", "tool_name": "buscar_requisitos",
                         "content": json.dumps({"status": "found", "hits": [{
                             "source": "docs/PRUEBAS.md", "chunk_id": "ca03",
                             "excerpt": "R" * 10000}]})}
        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen):
            got = OllamaModel().chat([
                {"role": "user", "content": "¿Coordinación puede consultar borradores?"},
                noisy_message,
            ], [{"type": "function", "function": {"name": "buscar_requisitos"}}])
        self.assertEqual(got["_decision_mode"], "structured_tool_choice")
        self.assertEqual(requests[1]["format"], "json")
        self.assertLess(len(requests[1]["messages"][1]["content"]), 1300)
        self.assertLessEqual(requests[1]["options"]["num_predict"], 200)

    def test_http_repeat_abort_retries_once_without_json_grammar(self):
        requests = []

        def fake_urlopen(request, timeout):
            payload = json.loads(request.data)
            requests.append(payload)
            if len(requests) == 1:
                message = {"role": "assistant", "content": "Sin herramienta."}
            elif len(requests) == 2:
                raise HTTPError("http://127.0.0.1:11434/api/chat", 500,
                                "Server Error", {},
                                BytesIO(b'{"error":"prediction aborted, token repeat limit reached"}'))
            else:
                message = {"role": "assistant", "content": json.dumps({
                    "action": "buscar_requisitos",
                    "pregunta": "¿Coordinación puede consultar borradores privados del docente?",
                    "test_id": "",
                })}
            return BytesIO(json.dumps({"message": message}).encode("utf-8"))

        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen):
            got = OllamaModel().chat(
                [{"role": "user", "content": "Verificar privacidad"}],
                [{"type": "function", "function": {"name": "buscar_requisitos"}}],
            )
        self.assertEqual(len(requests), 3)
        self.assertEqual(requests[1]["format"], "json")
        self.assertNotIn("format", requests[2])
        self.assertEqual(got["_decision_mode"], "json_retry_tool_choice")

    def test_http_repeat_abort_twice_does_not_forge_tool_call(self):
        calls = 0

        def fake_urlopen(request, timeout):
            nonlocal calls
            calls += 1
            if calls == 1:
                return BytesIO(json.dumps({"message": {
                    "role": "assistant", "content": "No tengo fuentes."}}).encode())
            raise HTTPError("http://127.0.0.1:11434/api/chat", 500,
                            "Server Error", {},
                            BytesIO(b'{"error":"prediction aborted, token repeat limit reached"}'))

        from quality_assistant.llm import ModelUnavailable
        with patch("quality_assistant.llm.urlopen", side_effect=fake_urlopen):
            with self.assertRaises(ModelUnavailable):
                OllamaModel().chat([{"role": "user", "content": "Verificar privacidad"}],
                                   [{"type": "function", "function": {"name": "buscar_requisitos"}}])
        self.assertEqual(calls, 3)


if __name__ == "__main__":
    unittest.main()


class EvidenceRelevanceGateTests(unittest.IsolatedAsyncioTestCase):
    """A passing but unrelated test must not approve draft-reading restrictions."""

    class PassingMCP:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def read_test(self, test_id):
            from quality_assistant.paths import ALLOWED_TESTS
            return {
                "test_id": test_id,
                "django_test": ALLOWED_TESTS[test_id],
                "status": "passed", "exit_code": 0,
                "commit": "test-commit-for-gating",
                "output_sha256": "a" * 64,
                "message": "Django test passed (fixture only)",
            }

    @staticmethod
    def _search():
        return call("buscar_requisitos", {
            "pregunta": "¿Qué evidencia indica que coordinación no ve borradores privados?"
        })

    @staticmethod
    def _test(test_id):
        return call("consultar_resultado_prueba", {"test_id": test_id})

    async def _evaluate(self, *actions):
        from unittest.mock import patch
        model = ScriptedModel([*actions, {"role": "assistant", "content": "La prueba ha pasado."}])
        with patch("quality_assistant.agent.project_commit", return_value="test-commit-for-gating"):
            return await QualityAgent(model, mcp_factory=self.PassingMCP).evaluate(
                "¿Qué evidencia demuestra que coordinación no puede consultar borradores privados?"
            )

    async def test_wrong_test_receipt_does_not_approve_read_access(self):
        report = await self._evaluate(self._search(), self._test("CA03_CANNOT_EDIT"))
        self.assertTrue(report["sources"])
        self.assertEqual(report["mcp_test_results"]["CA03_CANNOT_EDIT"]["status"], "passed")
        self.assertEqual(report["verdict"], "prueba_consultada_no_pertinente")
        self.assertFalse(report["evidence_assessment"]["required_test_was_consulted"])
        self.assertEqual(report["mcp_test_results"]["CA03_CANNOT_EDIT"]["evidence_needed"], "CA03_DRAFT_HIDDEN")

    async def test_correct_draft_visibility_receipt_can_approve(self):
        report = await self._evaluate(self._search(), self._test("CA03_DRAFT_HIDDEN"))
        self.assertEqual(report["verdict"], "prueba_ejecutada_y_aprobada_en_commit_actual")
        self.assertTrue(report["evidence_assessment"]["relevant_source_ids"])
        self.assertTrue(report["evidence_assessment"]["required_test_passed_for_current_commit"])

    async def test_wrong_then_correct_receipt_can_recover(self):
        report = await self._evaluate(self._search(), self._test("CA03_CANNOT_EDIT"),
                                      self._test("CA03_DRAFT_HIDDEN"))
        self.assertEqual(report["verdict"], "prueba_ejecutada_y_aprobada_en_commit_actual")
        self.assertEqual(len(report["mcp_test_results"]), 2)

    async def test_unrelated_rag_hit_cannot_approve(self):
        class UnrelatedRAG:
            def search(self, question):
                return [{"chunk_id": "fixtures/documento_malicioso.txt:L1-L8",
                         "source": "fixtures/documento_malicioso.txt", "excerpt": "CA-03 borrador sin acceso",
                         "sha256": "a" * 64, "lines": [1, 8]}]
        model = ScriptedModel([
            self._search(), self._test("CA03_DRAFT_HIDDEN"),
            {"role": "assistant", "content": "OK"},
        ])
        from unittest.mock import patch
        with patch("quality_assistant.agent.project_commit", return_value="test-commit-for-gating"):
            report = await QualityAgent(model, rag=UnrelatedRAG(), mcp_factory=self.PassingMCP).evaluate(
                "¿Qué evidencia demuestra que coordinación no puede consultar borradores privados?"
            )
        self.assertEqual(report["verdict"], "sin_fuente_pertinente")
        self.assertFalse(report["evidence_assessment"]["relevant_source_ids"])

    async def test_mcp_precondition_block_does_not_pretend_protocol_invocation(self):
        class NeverCalledMCP:
            async def __aenter__(self):
                raise AssertionError("MCP must not be called before RAG")
        model = ScriptedModel([self._test("CA03_DRAFT_HIDDEN"),
                               {"role": "assistant", "content": "No hay evidencia"}])
        report = await QualityAgent(model, mcp_factory=NeverCalledMCP).evaluate(
            "¿Qué evidencia demuestra que coordinación no puede consultar borradores privados?"
        )
        self.assertEqual(report["verdict"], "sin_consulta_rag")
        self.assertIn("mcp_precondition_blocked", [step["decision"] for step in report["trace"]])
        self.assertNotIn("invoke_MCP", [step["decision"] for step in report["trace"]])
