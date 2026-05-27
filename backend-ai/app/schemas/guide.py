from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


GuideStageState = Literal["AVATAR_FULL", "PIP_INFO", "MAP_ROUTE", "SERVICE_CARD"]


class GuideReference(BaseModel):
    type: Literal["faq", "chunk", "route", "service"]
    title: str
    scenic_spot_name: str | None = None
    scenic_area_name: str | None = None


class SpotPayload(BaseModel):
    cardType: Literal["spot"] = "spot"
    scenicAreaId: str | None = None
    spotId: str
    spotName: str
    tags: list[str] = Field(default_factory=list)
    summary: str | None = None
    culturalHighlights: list[str] = Field(default_factory=list)
    playHighlights: list[str] = Field(default_factory=list)
    recommendedDurationMinutes: int | None = None


class RouteNodePayload(BaseModel):
    spotId: str | None = None
    title: str
    description: str | None = None
    durationMinutes: int | None = None
    tips: list[str] = Field(default_factory=list)


class RoutePayload(BaseModel):
    cardType: Literal["route"] = "route"
    scenicAreaId: str | None = None
    routeId: str
    routeName: str
    suitableFor: list[str] = Field(default_factory=list)
    estimatedDurationMinutes: int | None = None
    summary: str | None = None
    nodes: list[RouteNodePayload] = Field(default_factory=list)


class ServiceRowPayload(BaseModel):
    label: str
    value: str
    extra: str | None = None


class ServiceActionPayload(BaseModel):
    key: str
    label: str


class ServicePayload(BaseModel):
    cardType: Literal["service"] = "service"
    scenicAreaId: str | None = None
    serviceType: Literal["ticket", "opening", "performance", "transport", "general"]
    title: str
    rows: list[ServiceRowPayload] = Field(default_factory=list)
    actions: list[ServiceActionPayload] = Field(default_factory=list)


class GuideAnswerResponse(BaseModel):
    answer: str
    state: GuideStageState
    payload: SpotPayload | RoutePayload | ServicePayload | None = None
    references: list[GuideReference] = Field(default_factory=list)
    retrieval: dict = Field(default_factory=dict)
    follow_up_questions: list[str] = Field(default_factory=list)
