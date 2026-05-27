from __future__ import annotations

from pydantic import BaseModel, Field


class KnowledgeDocumentRecord(BaseModel):
    id: str
    title: str
    source_type: str = "official-docx"
    file_path: str
    content_type: str = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    summary: str
    status: str = "ready"


class KnowledgeChunkRecord(BaseModel):
    id: str
    document_id: str
    scenic_spot_id: str | None = None
    chunk_index: int
    title: str
    content: str
    keywords: list[str] = Field(default_factory=list)
    source_page: int | None = None


class FaqRecord(BaseModel):
    id: str
    question: str
    answer: str
    scenic_spot_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    priority: int = 0
    is_active: bool = True


class ScenicSpotExtraction(BaseModel):
    dataset_spot_id: str
    scenic_area_name: str
    spot_name: str
    location: str
    structure_parameters: str
    core_function: str
    cultural_meaning: str
    detailed_description: str
    highlights: str
    opening_info: str
    notes: str
    matched_scenic_spot_id: str | None = None


class GuideSectionExtraction(BaseModel):
    heading: str
    category: str = "general"
    category_label: str = "综合讲解"
    category_keywords: list[str] = Field(default_factory=list)
    paragraphs: list[str] = Field(default_factory=list)


class KnowledgeImportBundle(BaseModel):
    generated_at: str
    source_files: list[str]
    documents: list[KnowledgeDocumentRecord]
    scenic_spot_records: list[ScenicSpotExtraction]
    guide_sections: list[GuideSectionExtraction]
    knowledge_chunks: list[KnowledgeChunkRecord]
    faq_items: list[FaqRecord]
    unmatched_spot_names: list[str] = Field(default_factory=list)
