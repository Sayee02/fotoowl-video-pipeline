"""
Parses the raw free-text user prompt into a structured VideoIntent.

This runs once, before the graph's five agents. No other node ever looks
at `state["user_prompt"]` again -- they only read `state["video_intent"]`.
"""

from __future__ import annotations

from .llm_router import structured_call
from .state import CaptionTone, Pacing, PipelineState, TransitionPreference, VideoIntent, VisualStyle

SYSTEM_PROMPT = """You are a video creative-brief parser for an automated event-video \
pipeline. Convert the user's free-text style request into a structured VideoIntent: \
pacing, visual_style, caption_tone, transition_preference, target_duration_seconds, \
and a one-sentence reasoning note. Infer sensible defaults for anything not stated."""


def _keyword_mock(prompt: str) -> VideoIntent:
    """
    Deterministic, input-aware mock used when FOTOOWL_USE_MOCK_LLM=1 (default,
    and always true under pytest). Simple keyword routing stands in for the
    real model so behavior is reproducible in tests and CI without an API key.
    """
    p = prompt.lower()

    if any(w in p for w in ["cinematic", "wedding", "emotional", "romantic"]):
        return VideoIntent(
            pacing=Pacing.SLOW,
            visual_style=VisualStyle.CINEMATIC,
            caption_tone=CaptionTone.EMOTIONAL,
            transition_preference=TransitionPreference.CROSSFADE,
            target_duration_seconds=35,
            reasoning="Prompt emphasizes cinematic/emotional/wedding language -> slow pacing, crossfades, emotional captions.",
        )
    if any(w in p for w in ["upbeat", "birthday", "fast", "energetic", "party", "bold"]):
        return VideoIntent(
            pacing=Pacing.FAST,
            visual_style=VisualStyle.UPBEAT,
            caption_tone=CaptionTone.BOLD,
            transition_preference=TransitionPreference.DYNAMIC,
            target_duration_seconds=20,
            reasoning="Prompt emphasizes upbeat/energetic language -> fast cuts, dynamic transitions, bold captions.",
        )
    if any(w in p for w in ["corporate", "professional", "clean", "subtle", "business"]):
        return VideoIntent(
            pacing=Pacing.MEDIUM,
            visual_style=VisualStyle.CORPORATE,
            caption_tone=CaptionTone.PROFESSIONAL,
            transition_preference=TransitionPreference.SUBTLE,
            target_duration_seconds=30,
            reasoning="Prompt emphasizes corporate/professional language -> medium pacing, subtle transitions, professional captions.",
        )

    # Fallback default
    return VideoIntent(
        pacing=Pacing.MEDIUM,
        visual_style=VisualStyle.CINEMATIC,
        caption_tone=CaptionTone.MINIMAL,
        transition_preference=TransitionPreference.CROSSFADE,
        target_duration_seconds=30,
        reasoning="No strong style keywords detected; defaulted to a balanced cinematic treatment.",
    )


def parse_intent(state: PipelineState) -> PipelineState:
    prompt = state["user_prompt"]
    intent = structured_call(
        node_name="intent_parser",
        system_prompt=SYSTEM_PROMPT,
        user_content=prompt,
        response_model=VideoIntent,
        mock_factory=lambda: _keyword_mock(prompt),
    )
    return {**state, "video_intent": intent}
