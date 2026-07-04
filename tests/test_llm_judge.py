"""
LLM-as-judge test (spec 3.5): evaluates narrative coherence of a generated
storyboard.

The judge itself is a structured-output LLM call (routed like any other
node), so it also runs mocked by default and needs no API key. The mock
judge implements genuine, checkable coherence heuristics (rather than a
hardcoded "pass") so the test still fails on an actually-incoherent
storyboard -- see `test_llm_judge_flags_incoherent_storyboard` below.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.graph import build_graph
from src.llm_router import structured_call
from src.state import Storyboard


class CoherenceVerdict(BaseModel):
    coherent: bool
    score: float = Field(ge=0.0, le=1.0)
    reasoning: str


JUDGE_SYSTEM_PROMPT = """You are an expert video editor judging whether a storyboard's \
scene sequence forms a coherent narrative arc: non-overlapping timing, a sensible \
opening/closing, and captions/transitions consistent with the stated style. Return a \
CoherenceVerdict."""


def _mock_judge(storyboard: Storyboard) -> CoherenceVerdict:
    """
    Heuristic mock judge: checks the same structural properties a real
    LLM judge would be asked to weigh in on. Kept intentionally
    inspectable/deterministic for the test suite.
    """
    scenes = sorted(storyboard.scenes, key=lambda s: s.start_time_seconds)
    issues = []

    # Timing must be contiguous / non-overlapping.
    for i in range(1, len(scenes)):
        prev_end = scenes[i - 1].start_time_seconds + scenes[i - 1].duration_seconds
        if scenes[i].start_time_seconds < prev_end - 0.01:
            issues.append(f"scene {scenes[i].scene_id} overlaps the previous scene")

    # No duplicate consecutive images (visually repetitive, breaks flow).
    for i in range(1, len(scenes)):
        if scenes[i].image_filename == scenes[i - 1].image_filename:
            issues.append(f"consecutive duplicate image at {scenes[i].scene_id}")

    # Must have at least 2 scenes to constitute an "arc".
    if len(scenes) < 2:
        issues.append("fewer than 2 scenes; no arc possible")

    # total_duration_seconds should match the last scene's end time.
    if scenes:
        computed_total = scenes[-1].start_time_seconds + scenes[-1].duration_seconds
        if abs(computed_total - storyboard.total_duration_seconds) > 0.5:
            issues.append("declared total_duration_seconds doesn't match scene timings")

    coherent = len(issues) == 0
    score = 1.0 if coherent else max(0.0, 1.0 - 0.25 * len(issues))
    reasoning = (
        "Scenes are contiguous, non-repetitive, and timing is internally consistent."
        if coherent
        else "Issues found: " + "; ".join(issues)
    )
    return CoherenceVerdict(coherent=coherent, score=score, reasoning=reasoning)


def judge_storyboard(storyboard: Storyboard) -> CoherenceVerdict:
    return structured_call(
        node_name="llm_judge",
        system_prompt=JUDGE_SYSTEM_PROMPT,
        user_content=storyboard.model_dump_json(),
        response_model=CoherenceVerdict,
        mock_factory=lambda: _mock_judge(storyboard),
    )


class TestLLMAsJudge:
    def test_generated_storyboard_is_judged_coherent(self, image_dir):
        app = build_graph()
        state = app.invoke(
            {
                "image_dir": image_dir,
                "user_prompt": "Cinematic wedding reel, slow and emotional, warm tones",
                "retry_count": 0,
            }
        )

        verdict = judge_storyboard(state["storyboard"])

        assert verdict.coherent, verdict.reasoning
        assert verdict.score >= 0.75

    def test_llm_judge_flags_incoherent_storyboard(self):
        """Sanity-check the judge itself: feed it a deliberately broken
        storyboard (overlapping scenes, duplicate consecutive images) and
        confirm it is flagged as incoherent, not rubber-stamped."""
        from src.state import StoryboardScene, TransitionPreference

        broken = Storyboard(
            title="Broken Reel",
            scenes=[
                StoryboardScene(
                    scene_id="scene_00",
                    image_filename="a.jpg",
                    start_time_seconds=0.0,
                    duration_seconds=5.0,
                    transition_in=TransitionPreference.CROSSFADE,
                    animation_note="zoom",
                ),
                StoryboardScene(
                    scene_id="scene_01",
                    image_filename="a.jpg",  # duplicate consecutive image
                    start_time_seconds=2.0,  # overlaps scene_00
                    duration_seconds=5.0,
                    transition_in=TransitionPreference.CROSSFADE,
                    animation_note="zoom",
                ),
            ],
            total_duration_seconds=99.0,  # doesn't match actual scene timings
            narrative_arc_note="broken on purpose",
        )

        verdict = judge_storyboard(broken)

        assert not verdict.coherent
        assert verdict.score < 0.75
