from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ScenicAreaStatus = Literal["active", "inactive"]
ScenicSpotStatus = Literal["draft", "active", "inactive"]
AliasType = Literal["short_name", "nickname", "historical_name", "other"]
AliasStatus = Literal["active", "inactive"]
DocumentSourceType = Literal["structured_spot_dataset", "guide_narrative_document", "upload"]
DocumentStatus = Literal["uploaded", "parsing", "parsed", "failed"]
DocumentReviewStatus = Literal["not_required", "pending", "approved", "rejected"]
CandidateType = Literal["faq", "narrative", "route", "service"]
CandidateReviewStatus = Literal["pending", "approved", "rejected", "edited"]
KnowledgeItemStatus = Literal["draft", "published", "offline"]
KnowledgeItemType = Literal["faq", "narrative", "route", "service"]
ServiceType = Literal["opening", "ticket", "parking", "transport", "performance", "general"]
ServiceInfoEffectiveStatus = Literal["current", "upcoming", "scheduled", "expired"]
GuideRouteType = Literal["chat", "spot_structured", "service", "knowledge", "fallback"]
GuideAnswerSourceType = Literal["llm_chat", "scenic_spots", "service_info_items", "knowledge_items", "fallback"]


class ScenicAreaRecord(BaseModel):
    id: str
    code: str
    name: str
    theme: str | None = None
    description: str | None = None
    cover_image_url: str | None = None
    status: ScenicAreaStatus = "active"


class ScenicAreaListResponse(BaseModel):
    items: list[ScenicAreaRecord] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0


class ScenicAreaUpsertPayload(BaseModel):
    code: str
    name: str
    theme: str | None = None
    description: str | None = None
    cover_image_url: str | None = None
    status: ScenicAreaStatus = "active"


class ScenicSpotRecord(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    scenic_area_id: str | None = None
    spot_code: str | None = None
    spot_name: str = Field(alias="name")
    location: str | None = None
    structure_parameters: str | None = None
    core_function: str | None = None
    cultural_meaning: str | None = None
    detailed_description: str | None = None
    highlights: str | None = None
    performance_opening_info: str | None = None
    remarks: str | None = None
    sort_order: int = 0
    status: ScenicSpotStatus = "draft"
    source_document_id: str | None = None


class ScenicSpotAliasRecord(BaseModel):
    id: str
    scenic_spot_id: str
    alias_name: str
    alias_type: AliasType = "short_name"
    status: AliasStatus = "active"


class ScenicSpotAliasListResponse(BaseModel):
    items: list[ScenicSpotAliasRecord] = Field(default_factory=list)
    total: int = 0


class ScenicSpotAliasUpsertPayload(BaseModel):
    scenic_spot_id: str
    alias_name: str
    alias_type: AliasType = "short_name"
    status: AliasStatus = "active"


class ScenicSpotEditLogRecord(BaseModel):
    id: str
    scenic_spot_id: str
    operation_type: Literal["create", "update", "delete", "publish"]
    before_json: dict = Field(default_factory=dict)
    after_json: dict = Field(default_factory=dict)
    operator_id: str | None = None
    operator_name: str | None = None


class GuideKnowledgeDocumentRecord(BaseModel):
    id: str
    scenic_area_id: str | None = None
    title: str
    file_name: str | None = None
    file_path: str
    document_type: str | None = None
    source_type: DocumentSourceType = "upload"
    content_type: str = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    summary: str | None = None
    status: DocumentStatus = "uploaded"
    review_status: DocumentReviewStatus = "not_required"
    parse_error_message: str | None = None
    uploaded_by: str | None = None
    uploaded_by_name: str | None = None
    created_at: str | None = None


class GuideKnowledgeDocumentListResponse(BaseModel):
    items: list[GuideKnowledgeDocumentRecord] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0


class GuideKnowledgeDocumentUpsertPayload(BaseModel):
    scenic_area_id: str | None = None
    title: str
    file_name: str | None = None
    file_path: str
    document_type: str | None = None
    source_type: DocumentSourceType = "upload"
    content_type: str = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    summary: str | None = None
    status: DocumentStatus = "uploaded"
    review_status: DocumentReviewStatus = "not_required"
    parse_error_message: str | None = None
    uploaded_by: str | None = None
    uploaded_by_name: str | None = None


class KnowledgeDocumentParseResponse(BaseModel):
    document_id: str
    source_type: DocumentSourceType
    status: DocumentStatus = "parsed"
    target_sections: list[str] = Field(default_factory=list)
    scenic_area_id: str | None = None
    scenic_spot_rows: int = 0
    candidate_rows: int = 0
    parsed_spots: list[dict] = Field(default_factory=list)
    message: str


class KnowledgeCandidateRecord(BaseModel):
    id: str
    document_id: str
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    candidate_type: CandidateType
    category: str | None = None
    question: str | None = None
    answer: str | None = None
    summary: str | None = None
    source_excerpt: str | None = None
    llm_confidence: float | None = None
    review_status: CandidateReviewStatus = "pending"
    review_comment: str | None = None
    reviewed_by: str | None = None
    reviewed_by_name: str | None = None
    reviewed_at: str | None = None


class KnowledgeItemRecord(BaseModel):
    id: str
    source_document_id: str | None = None
    source_candidate_id: str | None = None
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    item_type: KnowledgeItemType
    category: str | None = None
    question: str | None = None
    answer: str
    keywords: list[str] = Field(default_factory=list)
    priority: int = 0
    status: KnowledgeItemStatus = "draft"
    published_at: str | None = None
    published_by: str | None = None


class KnowledgeItemChunkRecord(BaseModel):
    id: str
    knowledge_item_id: str
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    chunk_text: str
    chunk_order: int = 0
    embedding_provider: str | None = None
    embedding_model: str | None = None
    embedding_ref: str | None = None


class ServiceInfoItemRecord(BaseModel):
    id: str
    scenic_area_id: str
    scenic_area_name: str | None = None
    service_type: ServiceType
    title: str
    content: str
    effective_start_at: str | None = None
    effective_end_at: str | None = None
    effective_status: ServiceInfoEffectiveStatus | None = None
    priority: int = 0
    status: KnowledgeItemStatus = "draft"


class ServiceInfoItemListResponse(BaseModel):
    items: list[ServiceInfoItemRecord] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0


class ServiceInfoItemUpsertPayload(BaseModel):
    scenic_area_id: str
    service_type: ServiceType
    title: str
    content: str
    effective_start_at: str | None = None
    effective_end_at: str | None = None
    priority: int = 0
    status: KnowledgeItemStatus = "draft"


class StructuredSpotImportRow(BaseModel):
    scenic_area_name: str
    spot_code: str
    spot_name: str
    location: str = ""
    structure_parameters: str = ""
    core_function: str = ""
    cultural_meaning: str = ""
    detailed_description: str = ""
    highlights: str = ""
    performance_opening_info: str = ""
    remarks: str = ""


class StructuredSpotImportPreview(BaseModel):
    document_id: str
    scenic_area_id: str | None = None
    rows: list[StructuredSpotImportRow] = Field(default_factory=list)
    total: int = 0


class ScenicSpotListItem(BaseModel):
    id: str
    scenic_area_id: str | None = None
    scenic_area_name: str | None = None
    spot_code: str | None = None
    spot_name: str
    location: str | None = None
    structure_parameters: str | None = None
    core_function: str | None = None
    cultural_meaning: str | None = None
    detailed_description: str | None = None
    highlights: str | None = None
    performance_opening_info: str | None = None
    remarks: str | None = None
    status: ScenicSpotStatus
    sort_order: int = 0
    source_document_id: str | None = None
    alias_names: list[str] = Field(default_factory=list)


class ScenicSpotListResponse(BaseModel):
    items: list[ScenicSpotListItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0


class ScenicSpotDetailResponse(BaseModel):
    spot: ScenicSpotRecord
    scenic_area: ScenicAreaRecord | None = None
    alias_names: list[str] = Field(default_factory=list)


class ScenicSpotUpsertPayload(BaseModel):
    scenic_area_id: str
    scenic_area_name: str | None = None
    spot_code: str | None = None
    spot_name: str
    location: str | None = None
    structure_parameters: str | None = None
    core_function: str | None = None
    cultural_meaning: str | None = None
    detailed_description: str | None = None
    highlights: str | None = None
    performance_opening_info: str | None = None
    remarks: str | None = None
    sort_order: int = 0
    status: ScenicSpotStatus = "draft"
    source_document_id: str | None = None
    alias_names: list[str] = Field(default_factory=list)
    operator_id: str | None = None
    operator_name: str | None = None


class ScenicSpotDeletePayload(BaseModel):
    operator_id: str | None = None
    operator_name: str | None = None


class ScenicSpotBulkPublishPayload(BaseModel):
    items: list[ScenicSpotUpsertPayload] = Field(default_factory=list)
    operator_id: str | None = None
    operator_name: str | None = None


class ScenicSpotBulkPublishResponse(BaseModel):
    success: bool
    published_count: int = 0


class StructuredSpotImportVerificationResponse(BaseModel):
    success: bool
    scenic_area_id: str | None = None
    document_id: str | None = None
    expected_rows: int = 0
    imported_rows: int = 0
    missing_spot_codes: list[str] = Field(default_factory=list)
    imported_spot_codes: list[str] = Field(default_factory=list)


class KnowledgeCandidateReviewPayload(BaseModel):
    review_status: CandidateReviewStatus
    question: str | None = None
    answer: str | None = None
    category: str | None = None
    scenic_spot_id: str | None = None
    review_comment: str | None = None
    reviewed_by: str | None = None
    reviewed_by_name: str | None = None


class KnowledgeItemPublishPayload(BaseModel):
    answer: str | None = None
    question: str | None = None
    category: str | None = None
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    item_type: KnowledgeItemType | None = None
    keywords: list[str] = Field(default_factory=list)
    priority: int = 0
    published_by: str | None = None
    status: KnowledgeItemStatus = "published"
    overwrite_existing: bool = True


class KnowledgeCandidateBulkPublishItem(KnowledgeItemPublishPayload):
    candidate_id: str


class KnowledgeCandidateBulkPublishPayload(BaseModel):
    items: list[KnowledgeCandidateBulkPublishItem] = Field(default_factory=list)


class KnowledgeCandidateBulkPublishResponse(BaseModel):
    success: bool
    published_count: int = 0
    failed_count: int = 0
    items: list[KnowledgeItemRecord] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class KnowledgeItemUpdatePayload(BaseModel):
    answer: str
    question: str | None = None
    category: str | None = None
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    item_type: KnowledgeItemType = "faq"
    keywords: list[str] = Field(default_factory=list)
    priority: int = 0
    published_by: str | None = None
    status: KnowledgeItemStatus = "published"


class KnowledgeItemOfflinePayload(BaseModel):
    published_by: str | None = None
    status: KnowledgeItemStatus = "offline"


class KnowledgeCandidateListItem(BaseModel):
    id: str
    document_id: str
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    candidate_type: CandidateType
    category: str | None = None
    question: str | None = None
    answer: str | None = None
    summary: str | None = None
    source_excerpt: str | None = None
    llm_confidence: float | None = None
    review_status: CandidateReviewStatus
    review_comment: str | None = None
    reviewed_by: str | None = None
    reviewed_by_name: str | None = None
    reviewed_at: str | None = None


class KnowledgeCandidateListResponse(BaseModel):
    items: list[KnowledgeCandidateListItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0


class KnowledgeItemListItem(BaseModel):
    id: str
    source_document_id: str | None = None
    source_candidate_id: str | None = None
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    item_type: KnowledgeItemType
    category: str | None = None
    question: str | None = None
    answer: str
    keywords: list[str] = Field(default_factory=list)
    priority: int = 0
    status: KnowledgeItemStatus
    published_at: str | None = None
    published_by: str | None = None


class KnowledgeItemListResponse(BaseModel):
    items: list[KnowledgeItemListItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0


class KnowledgeItemChunkListResponse(BaseModel):
    items: list[KnowledgeItemChunkRecord] = Field(default_factory=list)
    total: int = 0


class GuideMessageTraceRecord(BaseModel):
    session_id: str
    role: Literal["system", "user", "assistant"]
    content: str
    source_type: Literal["text", "voice"] = "text"
    recognized_text: str | None = None
    route_type: GuideRouteType | None = None
    answer_source_type: GuideAnswerSourceType | None = None
    response_language: str | None = None
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    knowledge_item_ids: list[str] = Field(default_factory=list)
    structured_field_names: list[str] = Field(default_factory=list)
    fallback_reason: str | None = None
    latency_ms: int | None = None


class ChatSessionRecord(BaseModel):
    id: str
    session_code: str
    scenic_area_id: str | None = None
    scenic_area_name: str | None = None
    source_type: Literal["web", "kiosk", "screen"] = "web"
    started_at: str | None = None
    ended_at: str | None = None
    message_count: int = 0
    last_message_at: str | None = None
    last_answer_source_type: GuideAnswerSourceType | None = None
    has_fallback: bool = False
    last_user_message: str | None = None
    last_user_message_at: str | None = None
    last_assistant_message: str | None = None
    last_assistant_message_at: str | None = None


class ChatSessionListResponse(BaseModel):
    items: list[ChatSessionRecord] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0


class ChatSessionUpsertPayload(BaseModel):
    session_code: str
    scenic_area_id: str | None = None
    source_type: Literal["web", "kiosk", "screen"] = "web"
    started_at: str | None = None
    ended_at: str | None = None


class ChatMessageRecord(BaseModel):
    id: str
    session_id: str
    session_code: str | None = None
    created_at: str | None = None
    role: Literal["user", "assistant"]
    content: str
    input_mode: Literal["text", "voice"] | None = None
    recognized_text: str | None = None
    route_type: GuideRouteType | None = None
    answer_source_type: GuideAnswerSourceType | None = None
    intent_type: str | None = None
    response_language: str | None = None
    scenic_area_id: str | None = None
    scenic_area_name: str | None = None
    scenic_spot_id: str | None = None
    scenic_spot_name: str | None = None
    knowledge_item_ids_json: list[str] = Field(default_factory=list)
    structured_field_names_json: list[str] = Field(default_factory=list)
    fallback_reason: str | None = None
    latency_ms: int | None = None


class ChatMessageListResponse(BaseModel):
    items: list[ChatMessageRecord] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class ChatMessageUpsertPayload(BaseModel):
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    input_mode: Literal["text", "voice"] | None = None
    recognized_text: str | None = None
    route_type: GuideRouteType | None = None
    answer_source_type: GuideAnswerSourceType | None = None
    intent_type: str | None = None
    response_language: str | None = None
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    knowledge_item_ids_json: list[str] = Field(default_factory=list)
    structured_field_names_json: list[str] = Field(default_factory=list)
    fallback_reason: str | None = None
    latency_ms: int | None = None
