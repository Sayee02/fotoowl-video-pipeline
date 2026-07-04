"""
Shared state definitions for the FotoOwl image-to-video multiagent pipeline.

Design note: LangGraph nodes communicate exclusively through this shared,
typed state object. Every field a downstream node needs must be written
here by an upstream node -- nodes never re-read raw inputs (like the raw
user prompt) that an earlier node has already parsed into structured form.
This is what section 3.2 of the task spec means by "every downstream agent
must read from [the parsed] intent -- not re-interpret the raw prompt
independently."
"""

from __future__ import annotations

from enum import Enum
from typing import Optional, TypedDict

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------
# Enums -- closed vocabularies keep every LLM call a structured-output call
# (section 3.4: "no parsing of free-text responses anywhere in the pipeline")
# --------------------------------------------------------------------------

class Pacing(str, Enum):
    SLOW = "slow"
    MEDIUM = "medium"
    FAST = "fast"


class VisualStyle(str, Enum):
    CINEMATIC = "cinematic"
    UPBEAT = "upbeat"
    CORPORATE = "corporate"


class CaptionTone(str, Enum):
    MINIMAL = "minimal"
    EMOTIONAL = "emotional"
    BOLD = "bold"
    PROFESSIONAL = "professional"


class TransitionPreference(str, Enum):
    SUBTLE = "subtle"
    DYNAMIC = "dynamic"
    CROSSFADE = "crossfade"


# --------------------------------------------------------------------------
# Structured outputs -- these are the Pydantic models every LLM call must
# return. Using response_model-style structured decoding (tool-call /
# JSON-schema forced output) means there is never a free-text response to
# regex against.
# --------------------------------------------------------------------------

class VideoIntent(BaseModel):
    """Parsed creative brief. Produced once, read by every downstream node."""

    pacing: Pacing
    visual_style: VisualStyle
    caption_tone: CaptionTone
    transition_preference: TransitionPreference
    target_duration_seconds: int = Field(
        default=30, description="Target total reel length in seconds."
    )
    reasoning: str = Field(
        description="One or two sentences on how the raw prompt mapped to these fields."
    )


class ImageAnalysis(BaseModel):
    """Per-image output of the vision model."""

    filename: str
    description: str
    detected_moments: list[str] = Field(
        description="e.g. ['bride close-up', 'ritual', 'candid laugh']"
    )
    dominant_colors: list[str]
    composition_quality: float = Field(ge=0.0, le=1.0)
    suggested_use: str = Field(
        description="'hero', 'transition', 'b-roll', or 'skip'"
    )


class StoryboardScene(BaseModel):
    scene_id: str
    image_filename: str
    start_time_seconds: float
    duration_seconds: float
    caption: Optional[str] = None
    transition_in: TransitionPreference
    animation_note: str = Field(
        description="e.g. 'slow Ken Burns zoom-in', 'hard cut with flash'"
    )


class Storyboard(BaseModel):
    title: str
    scenes: list[StoryboardScene]
    total_duration_seconds: float
    narrative_arc_note: str = Field(
        description="How the scene sequence builds an emotional/narrative arc."
    )


class CompileError(BaseModel):
    message: str
    error_type: str
    line_hint: Optional[int] = None


class CompileResult(BaseModel):
    success: bool
    errors: list[CompileError] = Field(default_factory=list)
    attempted_fix_summary: Optional[str] = None


class RenderResult(BaseModel):
    success: bool
    output_path: Optional[str] = None
    message: str


# --------------------------------------------------------------------------
# Shared graph state (TypedDict, as LangGraph's StateGraph expects)
# --------------------------------------------------------------------------

MAX_RETRIES = 3


class PipelineState(TypedDict, total=False):
    # ---- inputs ----
    image_dir: str
    user_prompt: str

    # ---- intent parsing (node 0, runs before the graph's five agents) ----
    video_intent: VideoIntent

    # ---- image analyser ----
    image_analyses: list[ImageAnalysis]
    selected_images: list[str]  # filenames chosen for the reel

    # ---- storyboard writer ----
    storyboard: Storyboard
    style_context: list[str]  # retrieved RAG chunks used to write it

    # ---- script generator ----
    remotion_script: str
    remotion_api_context: list[str]  # retrieved RAG chunks used to write it

    # ---- compiler & fixer ----
    compile_result: CompileResult
    retry_count: int
    last_error_context: Optional[str]  # RAG snippet fetched for a targeted fix

    # ---- renderer ----
    render_result: RenderResult

    # ---- terminal / failure reporting ----
    pipeline_status: str  # "success" | "failed_compile" | "failed_render"
    failure_report: Optional[dict]
