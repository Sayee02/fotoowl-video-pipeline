"""
Storyboard Writer node.

Retrieves style context from the `style_guides` Chroma collection (keyed on
the parsed VideoIntent's visual_style), then sequences the selected images
into a narrative arc: timing, captions, and transition types -- all
consistent with the retrieved style guidance.
"""

from __future__ import annotations

from ..llm_router import structured_call
from ..rag.vector_store import retrieve_style_context
from ..state import ImageAnalysis, PipelineState, Storyboard, StoryboardScene

SYSTEM_PROMPT = """You are a storyboard writer for an automated event-video pipeline. \
Given the parsed video intent, retrieved style guidance, and per-image analysis, \
produce a Storyboard: a sequence of scenes with timing, captions, transitions, and \
animation notes that together build a narrative arc consistent with the style guidance."""


def _mock_storyboard(
    selected: list[str], analyses: dict[str, ImageAnalysis], intent, style_context: list[str]
) -> Storyboard:
    pacing_seconds = {"slow": 4.5, "medium": 3.0, "fast": 1.5}[intent.pacing.value]
    caption_bank = {
        "emotional": ["forever begins here", "a moment to remember", "love, quietly", "and so it begins"],
        "bold": ["let's gooo!", "party mode: on", "here for it", "vibes only"],
        "professional": ["The Ceremony", "A Shared Moment", "Highlights", "Together"],
        "minimal": ["", "", "", ""],
    }
    captions = caption_bank[intent.caption_tone.value]

    scenes = []
    t = 0.0
    for i, fname in enumerate(selected):
        analysis = analyses.get(fname)
        duration = pacing_seconds if (not analysis or analysis.suggested_use != "hero") else pacing_seconds * 1.2
        caption = captions[i % len(captions)] or None
        scenes.append(
            StoryboardScene(
                scene_id=f"scene_{i:02d}",
                image_filename=fname,
                start_time_seconds=round(t, 2),
                duration_seconds=round(duration, 2),
                caption=caption,
                transition_in=intent.transition_preference,
                animation_note=(
                    "slow Ken Burns zoom-in, 1.0 -> 1.08"
                    if intent.pacing.value == "slow"
                    else "quick scale-bounce entrance"
                    if intent.pacing.value == "fast"
                    else "subtle pan, <=5% movement"
                ),
            )
        )
        t += duration

    return Storyboard(
        title="Event Reel",
        scenes=scenes,
        total_duration_seconds=round(t, 2),
        narrative_arc_note=(
            f"Opens on an establishing hero moment, moves through ritual/candid beats "
            f"retrieved as '{intent.visual_style.value}' style context ({len(style_context)} "
            f"guidance chunks used), and closes on the strongest hero image for a "
            f"satisfying button on the arc."
        ),
    )


def write_storyboard(state: PipelineState) -> PipelineState:
    intent = state["video_intent"]
    analyses_by_name = {a.filename: a for a in state["image_analyses"]}
    selected = state["selected_images"]

    query = f"{intent.visual_style.value} pacing caption_tone transition"
    style_context = retrieve_style_context(query, style=intent.visual_style.value, n_results=4)

    storyboard = structured_call(
        node_name="storyboard_writer",
        system_prompt=SYSTEM_PROMPT,
        user_content=(
            f"Intent: {intent.model_dump_json()}\n"
            f"Selected images: {selected}\n"
            f"Style context:\n" + "\n---\n".join(style_context)
        ),
        response_model=Storyboard,
        mock_factory=lambda: _mock_storyboard(selected, analyses_by_name, intent, style_context),
    )

    return {**state, "storyboard": storyboard, "style_context": style_context}
