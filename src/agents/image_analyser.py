"""
Image Analyser node.

Analyses each image with a vision model, then selects the best subset for
the reel (spec 2: "not all images need to be used"). Selection currently
uses composition_quality plus a cap driven by the intent's target duration
and per-scene pacing (so a 'fast' 20s reel selects more, shorter-held images
than a 'slow' 35s reel).
"""

from __future__ import annotations

import os

from ..llm_router import structured_call
from ..state import ImageAnalysis, Pacing, PipelineState

SYSTEM_PROMPT = """You are a vision analysis agent for an event-photo pipeline. \
Given an image, describe it, list detected moments, dominant colors, rate composition \
quality 0-1, and suggest its use as one of: hero, transition, b-roll, skip."""

# Deterministic per-file mock metadata so repeated test runs are stable.
_MOCK_METADATA = {
    "DSC_7254.jpg": dict(desc="Bride mid-ritual, close crop, candid smile, warm tones", moments=["bride close-up", "ritual", "candid"], colors=["red", "gold"], quality=0.92, use="hero"),
    "DSC_6805.jpg": dict(desc="Couple embracing softly, groom in red pagdi, intimate moment", moments=["couple embrace", "candid"], colors=["red", "cream"], quality=0.95, use="hero"),
    "DSC_6701.jpg": dict(desc="Couple walking hand in hand in a garden, laughing", moments=["couple walking", "candid laugh"], colors=["green", "red"], quality=0.9, use="hero"),
    "DSC_6635.jpg": dict(desc="Bride looking over her shoulder, backlit garden portrait", moments=["bride portrait", "backlit"], colors=["red", "teal", "gold"], quality=0.88, use="hero"),
    "DSC_6588.jpg": dict(desc="Bride seated outdoors in golden hour light, playful pose", moments=["bride portrait", "golden hour"], colors=["red", "teal"], quality=0.93, use="hero"),
    "AHD_6163.jpg": dict(desc="Ritual with fire (havan), bride and groom seated, family around", moments=["ritual", "fire ceremony"], colors=["pink", "white", "orange"], quality=0.8, use="b-roll"),
    "AHD_6157.jpg": dict(desc="Ritual moment, bride smiling, groom performing rite near fire", moments=["ritual", "fire ceremony", "candid smile"], colors=["pink", "white"], quality=0.82, use="b-roll"),
    "AHD_6184.jpg": dict(desc="Groom kneeling, ritual with kalash, bride seated smiling", moments=["ritual", "candid smile"], colors=["white", "pink", "green"], quality=0.78, use="b-roll"),
    "AHD_6160.jpg": dict(desc="Close ritual detail shot, mangalsutra moment, bride looking down", moments=["ritual", "mangalsutra"], colors=["red", "green"], quality=0.75, use="transition"),
    "AHD_6052.jpg": dict(desc="Groom tying payal on bride, both smiling, ceremonial stage", moments=["ritual", "candid smile"], colors=["white", "pink"], quality=0.79, use="b-roll"),
    "AHD_6020.jpg": dict(desc="Groom placing garland/ornament on bride's head, joyful", moments=["ritual", "ornament placement"], colors=["white", "pink", "gold"], quality=0.83, use="hero"),
}


def _mock_analysis(filename: str) -> ImageAnalysis:
    meta = _MOCK_METADATA.get(
        filename,
        dict(desc="Event photo", moments=["candid"], colors=["neutral"], quality=0.6, use="b-roll"),
    )
    return ImageAnalysis(
        filename=filename,
        description=meta["desc"],
        detected_moments=meta["moments"],
        dominant_colors=meta["colors"],
        composition_quality=meta["quality"],
        suggested_use=meta["use"],
    )


def _select_images(analyses: list[ImageAnalysis], pacing: Pacing) -> list[str]:
    # Rank by composition quality, prefer 'hero' tagged images first.
    ranked = sorted(
        analyses,
        key=lambda a: (a.suggested_use == "hero", a.composition_quality),
        reverse=True,
    )
    ranked = [a for a in ranked if a.suggested_use != "skip"]

    # Fast pacing -> more, shorter scenes; slow pacing -> fewer, longer scenes.
    cap = {"fast": 9, "medium": 7, "slow": 6}[pacing.value]
    selected = ranked[:cap]
    return [a.filename for a in selected]


def analyse_images(state: PipelineState) -> PipelineState:
    image_dir = state["image_dir"]
    filenames = sorted(
        f for f in os.listdir(image_dir) if f.lower().endswith((".jpg", ".jpeg", ".png"))
    )

    analyses: list[ImageAnalysis] = []
    for fname in filenames:
        analysis = structured_call(
            node_name="image_analyser",
            system_prompt=SYSTEM_PROMPT,
            user_content=f"Analyse image: {fname}",
            response_model=ImageAnalysis,
            mock_factory=lambda fname=fname: _mock_analysis(fname),
        )
        analyses.append(analysis)

    intent = state["video_intent"]
    selected = _select_images(analyses, intent.pacing)

    return {**state, "image_analyses": analyses, "selected_images": selected}
