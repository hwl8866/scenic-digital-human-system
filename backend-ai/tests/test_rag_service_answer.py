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
from app.service.rag_service import LLMConfig, answer_scenic_question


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
                structure_parameters="核心门户",
                core_function="入口引导",
                cultural_meaning="五方五佛",
                detailed_description="五智门是核心门户。",
                highlights="适合讲解",
                opening_info="08:00-17:00",
                notes="建议停留20分钟",
                matched_scenic_spot_id="spot-1-db",
            ),
            ScenicSpotExtraction(
                dataset_spot_id="spot-2",
                scenic_area_name="灵山胜境",
                spot_name="灵山大佛",
                location="核心区域",
                structure_parameters="地标景观",
                core_function="朝圣核心",
                cultural_meaning="慈悲精神",
                detailed_description="灵山大佛是核心景观。",
                highlights="适合观景",
                opening_info="08:00-17:00",
                notes="建议停留45分钟",
                matched_scenic_spot_id="spot-2-db",
            ),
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
                keywords=["五智门", "讲解"],
            ),
            KnowledgeChunkRecord(
                id="chunk-2",
                document_id="doc-1",
                scenic_spot_id="spot-2-db",
                chunk_index=1,
                title="灵山大佛讲解",
                content="灵山大佛是核心地标。",
                keywords=["灵山大佛", "地标"],
            ),
        ],
        faq_items=[
            FaqRecord(
                id="faq-opening-global",
                question="灵山胜境开放时间是什么？",
                answer="当前统一参考 08:00-17:00。",
                priority=10,
            ),
            FaqRecord(
                id="faq-opening-spot",
                question="五智门开放时间是什么？",
                answer="五智门当前可参考景区白天开放时段。",
                scenic_spot_id="spot-1-db",
                priority=8,
                tags=["五智门", "开放时间"],
            ),
            FaqRecord(
                id="faq-spot",
                question="五智门有什么看点？",
                answer="五智门是核心门户。",
                scenic_spot_id="spot-1-db",
                priority=9,
                tags=["五智门"],
            ),
            FaqRecord(
                id="faq-route",
                question="第一次来灵山胜境推荐怎么走路线？",
                answer="建议先看五智门，再进入核心区域。",
                priority=8,
                tags=["路线推荐", "首次游览"],
            ),
        ],
    )


class RagServiceAnswerTests(unittest.TestCase):
    def setUp(self):
        self.bundle = make_bundle()
        self.config = LLMConfig(
            api_key="demo",
            base_url="https://example.com/v1",
            model="gpt-test",
            timeout_seconds=30,
            api_style="chat_completions",
        )

    @patch("app.service.rag_service.generate_answer_with_llm")
    @patch("app.service.rag_service.load_llm_config")
    @patch("app.service.rag_service.load_knowledge_bundle")
    def test_opening_query_bypasses_llm(self, mock_bundle, mock_llm_config, mock_generate):
        mock_bundle.return_value = self.bundle
        mock_llm_config.return_value = self.config

        result = answer_scenic_question("今天开放时间是什么？")

        mock_generate.assert_not_called()
        self.assertEqual(result.retrieval["mode"], "extractive-fallback")
        self.assertEqual(result.retrieval["intent"], "opening")
        self.assertEqual(result.retrieval["matched_faqs"], 2)

    @patch("app.service.rag_service.generate_answer_with_llm")
    @patch("app.service.rag_service.load_llm_config")
    @patch("app.service.rag_service.load_knowledge_bundle")
    def test_route_query_bypasses_llm(self, mock_bundle, mock_llm_config, mock_generate):
        mock_bundle.return_value = self.bundle
        mock_llm_config.return_value = self.config

        result = answer_scenic_question("推荐一条适合第一次游览灵山胜境的路线")

        mock_generate.assert_not_called()
        self.assertEqual(result.retrieval["mode"], "extractive-fallback")
        self.assertEqual(result.retrieval["intent"], "route")

    @patch("app.service.rag_service.generate_answer_with_llm")
    @patch("app.service.rag_service.load_llm_config")
    @patch("app.service.rag_service.load_knowledge_bundle")
    def test_explicit_spot_query_bypasses_llm(self, mock_bundle, mock_llm_config, mock_generate):
        mock_bundle.return_value = self.bundle
        mock_llm_config.return_value = self.config

        result = answer_scenic_question("介绍一下五智门")

        mock_generate.assert_not_called()
        self.assertEqual(result.retrieval["mode"], "extractive-fallback")
        self.assertEqual(result.retrieval["focus_spot_name"], "五智门")


if __name__ == "__main__":
    unittest.main()
