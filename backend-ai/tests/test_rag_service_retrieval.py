import unittest

from app.schemas.knowledge_import import (
    FaqRecord,
    GuideSectionExtraction,
    KnowledgeChunkRecord,
    KnowledgeDocumentRecord,
    KnowledgeImportBundle,
    ScenicSpotExtraction,
)
from app.service.rag_service import retrieve_context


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
        ],
    )


class RagServiceRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.bundle = make_bundle()

    def test_opening_query_prefers_global_operational_faq(self):
        retrieved = retrieve_context("今天开放时间是什么？", self.bundle)

        self.assertEqual(retrieved.intent, "opening")
        self.assertIsNone(retrieved.focus_spot_name)
        self.assertTrue(retrieved.faq_hits)
        self.assertIsNone(retrieved.faq_hits[0].scenic_spot_name)
        self.assertEqual(retrieved.faq_hits[0].record.id, "faq-opening-global")

    def test_explicit_spot_name_is_used_as_focus_for_opening_query(self):
        retrieved = retrieve_context("五智门开放时间是什么？", self.bundle)

        self.assertEqual(retrieved.intent, "opening")
        self.assertEqual(retrieved.focus_spot_name, "五智门")
        self.assertTrue(retrieved.chunk_hits)
        self.assertTrue(all(hit.scenic_spot_name == "五智门" for hit in retrieved.chunk_hits))

    def test_explicit_spot_name_wins_for_spot_query(self):
        retrieved = retrieve_context("五智门有什么看点？", self.bundle)

        self.assertIsNone(retrieved.intent)
        self.assertEqual(retrieved.focus_spot_name, "五智门")
        self.assertTrue(retrieved.faq_hits)
        self.assertEqual(retrieved.faq_hits[0].scenic_spot_name, "五智门")
        self.assertTrue(retrieved.chunk_hits)
        self.assertEqual(retrieved.chunk_hits[0].scenic_spot_name, "五智门")


if __name__ == "__main__":
    unittest.main()
