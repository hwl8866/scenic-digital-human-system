import unittest

from app.schemas.knowledge_import import FaqRecord, KnowledgeChunkRecord
from app.service.guide_fallback_service import (
    build_extractive_answer,
    build_follow_up_questions,
    build_no_match_answer,
    build_prompt_context,
)
from app.service.rag_service import RetrievedChunk, RetrievedContext, RetrievedFaq


class GuideFallbackServiceTests(unittest.TestCase):
    def setUp(self):
        faq = FaqRecord(
            id="faq-1",
            question="灵山大佛值得登高吗？",
            answer="值得，登高后观景和核心讲解体验都更完整。",
            scenic_spot_id="spot-1",
            tags=["灵山大佛"],
            priority=10,
            is_active=True,
        )
        chunk = KnowledgeChunkRecord(
            id="chunk-1",
            document_id="doc-1",
            scenic_spot_id="spot-1",
            chunk_index=0,
            title="灵山大佛讲解",
            content="灵山大佛是景区核心地标，适合做核心讲解与观景停留。",
            keywords=["灵山大佛", "地标"],
        )
        self.retrieved = RetrievedContext(
            faq_hits=[RetrievedFaq(record=faq, scenic_spot_name="灵山大佛", score=31.0)],
            chunk_hits=[RetrievedChunk(record=chunk, scenic_spot_name="灵山大佛", score=25.0)],
            focus_spot_name="灵山大佛",
            intent=None,
        )

    def test_build_no_match_answer(self):
        result = build_no_match_answer("2025-05-12T12:00:00Z")

        self.assertIn("当前景区知识库", result.answer)
        self.assertEqual(result.retrieval["mode"], "no-match")
        self.assertEqual(len(result.follow_up_questions), 3)
        self.assertIn("灵山胜境有哪些必看景点？", result.follow_up_questions)

    def test_build_follow_up_questions(self):
        suggestions = build_follow_up_questions("介绍一下灵山大佛", self.retrieved)

        self.assertEqual(suggestions[0], "灵山大佛适合停留多久？")
        self.assertIn("灵山大佛附近还有哪些值得一起看的点？", suggestions)
        self.assertIn("如果只有半天时间，推荐怎么安排路线？", suggestions)

    def test_build_follow_up_questions_avoids_route_and_opening_duplicates(self):
        suggestions = build_follow_up_questions("灵山大佛路线和开放时间", self.retrieved)

        self.assertEqual(
            suggestions,
            ["灵山大佛适合停留多久？", "灵山大佛附近还有哪些值得一起看的点？"],
        )

    def test_build_extractive_answer(self):
        references = [{"type": "faq", "title": "灵山大佛值得登高吗？", "scenic_spot_name": "灵山大佛"}]
        result = build_extractive_answer(
            "灵山大佛值得登高吗？",
            self.retrieved,
            "2025-05-12T12:00:00Z",
            references,
        )

        self.assertIn("根据景区知识库", result.answer)
        self.assertIn("补充讲解", result.answer)
        self.assertIn("灵山大佛：灵山大佛讲解", result.answer)
        self.assertEqual(result.references, references)
        self.assertEqual(result.retrieval["matched_faqs"], 1)
        self.assertEqual(result.retrieval["matched_chunks"], 1)

    def test_build_prompt_context(self):
        prompt_context = build_prompt_context(self.retrieved)

        self.assertIn("[FAQ 1]", prompt_context)
        self.assertIn("问题：灵山大佛值得登高吗？", prompt_context)
        self.assertIn("（景点：灵山大佛）", prompt_context)
        self.assertIn("[CHUNK 1]", prompt_context)
        self.assertIn("内容：灵山大佛是景区核心地标", prompt_context)


if __name__ == "__main__":
    unittest.main()
