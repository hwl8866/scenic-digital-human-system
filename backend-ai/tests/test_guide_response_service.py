import unittest

from app.schemas.knowledge_import import (
    FaqRecord,
    GuideSectionExtraction,
    KnowledgeChunkRecord,
    KnowledgeDocumentRecord,
    KnowledgeImportBundle,
    ScenicSpotExtraction,
)
from app.service.guide_response_service import build_guide_answer_response
from app.service.rag_service import KnowledgeAnswer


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
                content="五智门适合中轴线讲解。",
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
    )


class GuideResponseServiceTests(unittest.TestCase):
    def setUp(self):
        self.bundle = make_bundle()

    def test_builds_spot_stage_and_payload(self):
        result = KnowledgeAnswer(
            answer="五智门是核心门户。",
            references=[{"type": "chunk", "title": "五智门讲解", "scenic_spot_name": "五智门"}],
            follow_up_questions=["附近还有什么值得看？"],
            retrieval={"focus_spot_name": "五智门", "intent": None},
        )

        response = build_guide_answer_response("介绍一下五智门", result, self.bundle)

        self.assertEqual(response.state, "PIP_INFO")
        self.assertIsNotNone(response.payload)
        self.assertEqual(response.payload.cardType, "spot")
        self.assertEqual(response.payload.spotName, "五智门")
        self.assertEqual(response.payload.scenicAreaId, "lingshan")
        self.assertIn("五方五佛", response.payload.culturalHighlights)
        self.assertEqual(response.payload.recommendedDurationMinutes, 20)

    def test_builds_route_stage_and_payload(self):
        result = KnowledgeAnswer(
            answer="推荐先看五智门，再继续深入核心区域。",
            references=[{"type": "chunk", "title": "五智门讲解", "scenic_spot_name": "五智门"}],
            follow_up_questions=[],
            retrieval={"focus_spot_name": "五智门", "intent": "route"},
        )

        response = build_guide_answer_response("推荐一条亲子路线", result, self.bundle)

        self.assertEqual(response.state, "MAP_ROUTE")
        self.assertIsNotNone(response.payload)
        self.assertEqual(response.payload.cardType, "route")
        self.assertEqual(response.payload.scenicAreaId, "lingshan")
        self.assertTrue(response.payload.nodes)
        self.assertEqual(response.payload.nodes[0].title, "五智门")

    def test_builds_service_stage_and_payload_from_opening_intent(self):
        result = KnowledgeAnswer(
            answer="当前可参考白天开放时段。",
            references=[{"type": "faq", "title": "灵山胜境开放时间是什么？"}],
            follow_up_questions=[],
            retrieval={"focus_spot_name": None, "intent": "opening"},
        )

        response = build_guide_answer_response("今天开放时间是什么？", result, self.bundle)

        self.assertEqual(response.state, "SERVICE_CARD")
        self.assertIsNotNone(response.payload)
        self.assertEqual(response.payload.cardType, "service")
        self.assertEqual(response.payload.serviceType, "opening")
        self.assertEqual(response.payload.rows[0].value, "当前可参考白天开放时段。")

    def test_builds_avatar_stage_for_greeting(self):
        result = KnowledgeAnswer(
            answer="你好，我在。",
            references=[],
            follow_up_questions=[],
            retrieval={"focus_spot_name": None, "intent": None},
        )

        response = build_guide_answer_response("你好", result, self.bundle)

        self.assertEqual(response.state, "AVATAR_FULL")
        self.assertIsNone(response.payload)


if __name__ == "__main__":
    unittest.main()
