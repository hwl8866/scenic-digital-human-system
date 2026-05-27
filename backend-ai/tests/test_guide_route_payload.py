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
                spot_name="灵山大照壁",
                location="景区入口",
                structure_parameters="入口地标",
                core_function="入园导览",
                cultural_meaning="景区文化序章",
                detailed_description="灵山大照壁是游客入园后的第一处重要景观。",
                highlights="适合合影打卡",
                opening_info="全天开放",
                notes="建议停留20分钟",
                matched_scenic_spot_id="spot-1-db",
            ),
            ScenicSpotExtraction(
                dataset_spot_id="spot-2",
                scenic_area_name="灵山胜境",
                spot_name="祥符禅寺",
                location="核心区域",
                structure_parameters="千年古刹",
                core_function="文化讲解",
                cultural_meaning="历史佛教传承",
                detailed_description="祥符禅寺承载景区的历史佛教根基。",
                highlights="适合静心参观；适合历史讲解",
                opening_info="08:00-17:00",
                notes="建议停留40分钟",
                matched_scenic_spot_id="spot-2-db",
            ),
            ScenicSpotExtraction(
                dataset_spot_id="spot-3",
                scenic_area_name="灵山胜境",
                spot_name="灵山大佛",
                location="核心平台",
                structure_parameters="地标景观",
                core_function="朝圣核心",
                cultural_meaning="佛教造像艺术",
                detailed_description="灵山大佛是景区标志性核心景观。",
                highlights="适合登高观景；适合核心讲解",
                opening_info="08:00-17:00",
                notes="建议停留45分钟",
                matched_scenic_spot_id="spot-3-db",
            ),
        ],
        guide_sections=[
            GuideSectionExtraction(
                heading="历史文化爱好者路线（6小时深度游）",
                paragraphs=[
                    "路线规划：南门入园→灵山大照壁（华夏第一壁）→祥符禅寺→灵山大佛（佛教造像艺术解析）→出口",
                    "讲解重点：",
                    "灵山大照壁：适合作为入园后的第一站，先建立整体文化背景。",
                    "祥符禅寺：重点讲解千年古刹历史与佛教传承。",
                    "灵山大佛：适合做核心造像艺术与朝圣意义讲解。",
                ],
            )
        ],
        knowledge_chunks=[
            KnowledgeChunkRecord(
                id="chunk-1",
                document_id="doc-1",
                scenic_spot_id="spot-1-db",
                chunk_index=0,
                title="历史文化爱好者路线（6小时深度游）",
                content="路线规划：南门入园→灵山大照壁（华夏第一壁）→祥符禅寺→灵山大佛（佛教造像艺术解析）→出口",
                keywords=["路线推荐", "历史文化"],
            )
        ],
        faq_items=[
            FaqRecord(
                id="faq-1",
                question="第一次来灵山胜境推荐怎么走路线？",
                answer="建议优先走历史文化爱好者路线。",
                priority=10,
                tags=["路线推荐"],
            )
        ],
    )


class GuideRoutePayloadTests(unittest.TestCase):
    def test_route_payload_uses_route_plan_nodes_and_detail_map(self):
        bundle = make_bundle()
        result = KnowledgeAnswer(
            answer="建议优先走历史文化爱好者路线，先从灵山大照壁进入，再去祥符禅寺和灵山大佛。",
            references=[{"type": "chunk", "title": "历史文化爱好者路线（6小时深度游）", "scenic_spot_name": "灵山大照壁"}],
            follow_up_questions=[],
            retrieval={"focus_spot_name": "灵山大照壁", "intent": "route"},
        )

        response = build_guide_answer_response("推荐一条适合第一次游览灵山胜境的路线", result, bundle)

        self.assertEqual(response.state, "MAP_ROUTE")
        self.assertIsNotNone(response.payload)
        self.assertEqual(response.payload.cardType, "route")
        self.assertEqual(response.payload.routeName, "历史文化爱好者路线（6小时深度游）")
        self.assertEqual(response.payload.estimatedDurationMinutes, 360)
        self.assertGreaterEqual(len(response.payload.nodes), 5)
        self.assertEqual(response.payload.nodes[1].title, "灵山大照壁")
        self.assertEqual(response.payload.nodes[1].spotId, "spot-1-db")
        self.assertIn("第一站", response.payload.nodes[1].description)
        self.assertTrue(response.payload.nodes[2].tips)
        self.assertEqual(response.payload.nodes[3].title, "灵山大佛")
        self.assertIn("核心造像艺术", response.payload.nodes[3].description)


if __name__ == "__main__":
    unittest.main()
