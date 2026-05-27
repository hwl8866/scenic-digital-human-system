import unittest

from app.schemas.knowledge_import import FaqRecord, KnowledgeChunkRecord
from app.service.rag_service import (
    LLMConfig,
    RetrievedChunk,
    RetrievedContext,
    RetrievedFaq,
    _build_llm_answer,
    _system_prompt,
    _user_prompt,
    generate_answer_with_llm,
)


def make_retrieved_context() -> RetrievedContext:
    faq = FaqRecord(
        id="faq-1",
        question="五智门有什么看点？",
        answer="五智门是灵山胜境的重要门户。",
        scenic_spot_id="spot-1",
        tags=["五智门"],
        priority=10,
        is_active=True,
    )
    chunk = KnowledgeChunkRecord(
        id="chunk-1",
        document_id="doc-1",
        scenic_spot_id="spot-1",
        chunk_index=0,
        title="五智门讲解",
        content="五智门适合做中轴线导览讲解。",
        keywords=["五智门"],
    )
    return RetrievedContext(
        faq_hits=[RetrievedFaq(record=faq, scenic_spot_name="五智门", score=21.0)],
        chunk_hits=[RetrievedChunk(record=chunk, scenic_spot_name="五智门", score=18.0)],
        focus_spot_name="五智门",
        intent=None,
    )


class RagServicePromptTests(unittest.TestCase):
    def test_system_prompt_uses_clean_chinese_text(self):
        prompt = _system_prompt()

        self.assertIn("你是灵山胜境景区的数字导游。", prompt)
        self.assertIn("请严格依据提供的知识库片段作答", prompt)
        self.assertIn("输出必须是 JSON，并包含 answer 和 follow_up_questions。", prompt)

    def test_user_prompt_uses_clean_chinese_labels(self):
        prompt = _user_prompt(
            "五智门有什么看点？",
            "2025-05-12T12:00:00Z",
            "[FAQ 1] 问题：五智门有什么看点？",
        )

        self.assertIn("用户问题：五智门有什么看点？", prompt)
        self.assertIn("知识库生成时间：2025-05-12T12:00:00Z", prompt)
        self.assertIn("可用上下文：", prompt)
        self.assertIn("[FAQ 1] 问题：五智门有什么看点？", prompt)

    def test_build_llm_answer_falls_back_to_generated_follow_ups(self):
        retrieved = make_retrieved_context()
        config = LLMConfig(
            api_key="demo",
            base_url="https://example.com/v1",
            model="gpt-test",
            timeout_seconds=30,
            api_style="responses",
        )

        answer = _build_llm_answer(
            parsed={"answer": "五智门适合先看。", "follow_up_questions": []},
            references=[{"type": "faq", "title": "五智门有什么看点？", "scenic_spot_name": "五智门"}],
            retrieved=retrieved,
            config=config,
            api_style="responses",
        )

        self.assertIsNotNone(answer)
        self.assertEqual(answer.answer, "五智门适合先看。")
        self.assertTrue(answer.follow_up_questions)
        self.assertEqual(answer.follow_up_questions[0], "五智门适合停留多久？")
        self.assertEqual(answer.retrieval["model"], "gpt-test")

    def test_generate_answer_with_llm_returns_none_when_prompt_context_is_empty(self):
        empty_retrieved = RetrievedContext(
            faq_hits=[],
            chunk_hits=[],
            focus_spot_name=None,
            intent=None,
        )
        config = LLMConfig(
            api_key="demo",
            base_url="https://example.com/v1",
            model="gpt-test",
            timeout_seconds=30,
            api_style="responses",
        )

        answer = generate_answer_with_llm(
            query="你好",
            retrieved=empty_retrieved,
            bundle=type("BundleStub", (), {"generated_at": "2025-05-12T12:00:00Z"})(),
            config=config,
        )

        self.assertIsNone(answer)


if __name__ == "__main__":
    unittest.main()
