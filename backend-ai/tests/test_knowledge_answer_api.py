import asyncio
import json
import unittest
from unittest.mock import patch

from app.schemas.knowledge_import import (
    FaqRecord,
    GuideSectionExtraction,
    KnowledgeChunkRecord,
    KnowledgeDocumentRecord,
    KnowledgeImportBundle,
    ScenicSpotExtraction,
)
from app.service.rag_service import KnowledgeAnswer
from main import app


def make_bundle() -> KnowledgeImportBundle:
    return KnowledgeImportBundle(
        generated_at="2025-05-12T12:00:00Z",
        source_files=["demo.docx"],
        documents=[
            KnowledgeDocumentRecord(
                id="doc-1",
                title="灵山胜境资料",
                file_path="demo.docx",
                summary="demo",
            )
        ],
        scenic_spot_records=[
            ScenicSpotExtraction(
                dataset_spot_id="spot-1",
                scenic_area_name="灵山胜境",
                spot_name="五智门",
                location="灵山胜境中轴线",
                structure_parameters="核心门户、佛教建筑",
                core_function="入口引导",
                cultural_meaning="五方五佛、佛教象征",
                detailed_description="五智门是灵山胜境核心景区的重要门户。",
                highlights="适合拍照、适合讲解",
                opening_info="08:00-17:00",
                notes="建议停留20分钟",
                matched_scenic_spot_id="spot-1-db",
            )
        ],
        guide_sections=[GuideSectionExtraction(heading="demo")],
        knowledge_chunks=[
            KnowledgeChunkRecord(
                id="chunk-1",
                document_id="doc-1",
                scenic_spot_id="spot-1-db",
                chunk_index=0,
                title="五智门讲解",
                content="五智门适合做中轴线导览讲解。",
                keywords=["五智门"],
            )
        ],
        faq_items=[
            FaqRecord(
                id="faq-1",
                question="灵山胜境开放时间是什么？",
                answer="当前可参考白天开放时段。",
                priority=10,
            )
        ],
        unmatched_spot_names=[],
    )


async def asgi_post(path: str, payload: dict) -> tuple[int, str]:
    request_body = json.dumps(payload).encode("utf-8")
    response_status = 500
    response_body = b""
    request_sent = False

    async def receive():
        nonlocal request_sent
        if request_sent:
            return {"type": "http.disconnect"}
        request_sent = True
        return {"type": "http.request", "body": request_body, "more_body": False}

    async def send(message):
        nonlocal response_status, response_body
        if message["type"] == "http.response.start":
            response_status = message["status"]
        elif message["type"] == "http.response.body":
            response_body += message.get("body", b"")

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "headers": [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(request_body)).encode("ascii")),
        ],
        "client": ("testclient", 123),
        "server": ("testserver", 80),
    }

    try:
        await app(scope, receive, send)
    except Exception:
        return 500, "Internal Server Error"

    return response_status, response_body.decode("utf-8")


def post_json(path: str, payload: dict) -> tuple[int, dict]:
    status_code, body = asyncio.run(asgi_post(path, payload))
    return status_code, json.loads(body)


class KnowledgeAnswerApiTests(unittest.TestCase):
    def setUp(self):
        self.bundle = make_bundle()

    @patch("app.api.knowledge.load_knowledge_bundle")
    @patch("app.api.knowledge.answer_scenic_question")
    def test_answer_endpoint_returns_no_match_shape(self, mock_answer, mock_bundle):
        mock_bundle.return_value = self.bundle
        mock_answer.return_value = KnowledgeAnswer(
            answer="我暂时还没在当前景区知识库里检索到直接对应的内容。",
            references=[],
            follow_up_questions=[
                "灵山胜境有哪些必看景点？",
                "第一次来灵山胜境怎么安排路线？",
            ],
            retrieval={
                "mode": "no-match",
                "matched_faqs": 0,
                "matched_chunks": 0,
                "bundle_generated_at": self.bundle.generated_at,
                "focus_spot_name": None,
                "intent": None,
            },
        )

        status_code, payload = post_json("/knowledge/answer", {"message": "随便问个不存在的问题"})

        self.assertEqual(status_code, 200)
        self.assertEqual(payload["state"], "PIP_INFO")
        self.assertIsNone(payload["payload"])
        self.assertEqual(payload["references"], [])
        self.assertEqual(payload["retrieval"]["mode"], "no-match")
        self.assertTrue(payload["follow_up_questions"])

    @patch("app.api.knowledge.load_knowledge_bundle")
    @patch("app.api.knowledge.answer_scenic_question")
    def test_answer_endpoint_returns_extractive_fallback_spot_shape(self, mock_answer, mock_bundle):
        mock_bundle.return_value = self.bundle
        mock_answer.return_value = KnowledgeAnswer(
            answer="根据景区知识库，五智门是灵山胜境的重要门户。",
            references=[
                {
                    "type": "chunk",
                    "title": "五智门讲解",
                    "scenic_spot_name": "五智门",
                }
            ],
            follow_up_questions=["五智门适合停留多久？"],
            retrieval={
                "mode": "extractive-fallback",
                "matched_faqs": 1,
                "matched_chunks": 1,
                "bundle_generated_at": self.bundle.generated_at,
                "focus_spot_name": "五智门",
                "intent": None,
            },
        )

        status_code, payload = post_json("/knowledge/answer", {"message": "介绍一下五智门"})

        self.assertEqual(status_code, 200)
        self.assertEqual(payload["state"], "PIP_INFO")
        self.assertIsNotNone(payload["payload"])
        self.assertEqual(payload["payload"]["cardType"], "spot")
        self.assertEqual(payload["payload"]["spotName"], "五智门")
        self.assertEqual(payload["payload"]["scenicAreaId"], "lingshan")
        self.assertEqual(payload["references"][0]["type"], "chunk")
        self.assertEqual(payload["retrieval"]["mode"], "extractive-fallback")

    @patch("app.api.knowledge.load_knowledge_bundle")
    @patch("app.api.knowledge.answer_scenic_question")
    def test_answer_endpoint_returns_structured_service_shape(self, mock_answer, mock_bundle):
        mock_bundle.return_value = self.bundle
        mock_answer.return_value = KnowledgeAnswer(
            answer="当前可参考白天开放时段。",
            references=[
                {
                    "type": "faq",
                    "title": "灵山胜境开放时间是什么？",
                }
            ],
            follow_up_questions=["景区里有哪些项目需要卡时间去看？"],
            retrieval={
                "mode": "retrieval-augmented-generation",
                "matched_faqs": 1,
                "matched_chunks": 0,
                "bundle_generated_at": self.bundle.generated_at,
                "focus_spot_name": None,
                "intent": "opening",
            },
        )

        status_code, payload = post_json("/knowledge/answer", {"message": "今天开放时间是什么？"})

        self.assertEqual(status_code, 200)
        self.assertEqual(payload["state"], "SERVICE_CARD")
        self.assertIsNotNone(payload["payload"])
        self.assertEqual(payload["payload"]["cardType"], "service")
        self.assertEqual(payload["payload"]["serviceType"], "opening")
        self.assertEqual(payload["payload"]["title"], "开放信息")
        self.assertEqual(payload["payload"]["rows"][0]["value"], "当前可参考白天开放时段。")
        self.assertEqual(payload["retrieval"]["mode"], "retrieval-augmented-generation")

    def test_answer_endpoint_rejects_missing_message(self):
        status_code, payload = post_json("/knowledge/answer", {})

        self.assertEqual(status_code, 422)
        self.assertEqual(payload["detail"][0]["loc"], ["body", "message"])
        self.assertEqual(payload["detail"][0]["type"], "missing")

    def test_answer_endpoint_rejects_non_string_message(self):
        status_code, payload = post_json("/knowledge/answer", {"message": 123})

        self.assertEqual(status_code, 422)
        self.assertEqual(payload["detail"][0]["loc"], ["body", "message"])
        self.assertEqual(payload["detail"][0]["type"], "string_type")

    def test_answer_endpoint_rejects_empty_message(self):
        status_code, payload = post_json("/knowledge/answer", {"message": ""})

        self.assertEqual(status_code, 422)
        self.assertEqual(payload["detail"][0]["loc"], ["body", "message"])
        self.assertEqual(payload["detail"][0]["type"], "string_too_short")

    def test_answer_endpoint_rejects_whitespace_only_message(self):
        status_code, payload = post_json("/knowledge/answer", {"message": "   "})

        self.assertEqual(status_code, 422)
        self.assertEqual(payload["detail"][0]["loc"], ["body", "message"])
        self.assertEqual(payload["detail"][0]["type"], "string_too_short")

    def test_answer_endpoint_rejects_too_long_message(self):
        status_code, payload = post_json("/knowledge/answer", {"message": "a" * 501})

        self.assertEqual(status_code, 422)
        self.assertEqual(payload["detail"][0]["loc"], ["body", "message"])
        self.assertEqual(payload["detail"][0]["type"], "string_too_long")

    @patch("app.api.knowledge.build_guide_answer_response")
    @patch("app.api.knowledge.load_knowledge_bundle")
    @patch("app.api.knowledge.answer_scenic_question")
    def test_answer_endpoint_returns_500_when_response_model_shape_is_invalid(
        self,
        mock_answer,
        mock_bundle,
        mock_build_response,
    ):
        mock_bundle.return_value = self.bundle
        mock_answer.return_value = KnowledgeAnswer(
            answer="当前可参考白天开放时段。",
            references=[],
            follow_up_questions=[],
            retrieval={"mode": "extractive-fallback"},
        )
        mock_build_response.return_value = {"answer": "只有答案，没有 state"}

        status_code, body = asyncio.run(asgi_post("/knowledge/answer", {"message": "今天开放时间是什么？"}))

        self.assertEqual(status_code, 500)
        self.assertEqual(body, "Internal Server Error")


if __name__ == "__main__":
    unittest.main()
