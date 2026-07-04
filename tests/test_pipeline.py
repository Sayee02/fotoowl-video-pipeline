"""
Pipeline test suite. Runs fully mocked (no API keys needed -- spec 3.5).

Covers:
  1. Cinematic prompt end-to-end
  2. Upbeat prompt end-to-end, and that it differs meaningfully from (1)
     on the same image set (spec 3.2's explicit requirement)
  3. Corporate prompt end-to-end
  4. The compiler/fixer retry loop: injected compile failure -> targeted
     fix -> successful recompile, and the hard retry cap producing a
     graceful structured failure instead of an infinite loop or crash
"""

import os

from src.graph import build_graph
from src.state import MAX_RETRIES, PipelineState


def _run(image_dir: str, prompt: str) -> PipelineState:
    app = build_graph()
    return app.invoke({"image_dir": image_dir, "user_prompt": prompt, "retry_count": 0})


class TestThreeScenarios:
    def test_cinematic_prompt_end_to_end(self, image_dir):
        state = _run(image_dir, "Cinematic wedding reel, slow and emotional, warm tones, minimal text")

        assert state["video_intent"].pacing.value == "slow"
        assert state["video_intent"].visual_style.value == "cinematic"
        assert state["compile_result"].success
        assert state["pipeline_status"] in ("success", "success_no_render")
        assert len(state["storyboard"].scenes) == len(state["selected_images"])
        assert "EventReel" in state["remotion_script"]

    def test_upbeat_prompt_end_to_end(self, image_dir):
        state = _run(image_dir, "Upbeat birthday reel, fast cuts, bold captions, energetic")

        assert state["video_intent"].pacing.value == "fast"
        assert state["video_intent"].visual_style.value == "upbeat"
        assert state["compile_result"].success

    def test_corporate_prompt_end_to_end(self, image_dir):
        state = _run(image_dir, "Clean corporate highlights, professional tone, subtle transitions")

        assert state["video_intent"].pacing.value == "medium"
        assert state["video_intent"].visual_style.value == "corporate"
        assert state["compile_result"].success

    def test_same_images_different_prompts_diverge(self, image_dir):
        """Spec 3.2: two different prompts on the same image set must produce
        meaningfully different storyboards and scripts."""
        cinematic = _run(image_dir, "Cinematic wedding reel, slow and emotional")
        upbeat = _run(image_dir, "Upbeat birthday reel, fast cuts, energetic")

        c_scene = cinematic["storyboard"].scenes[0]
        u_scene = upbeat["storyboard"].scenes[0]

        # Pacing must differ (slow holds vs fast cuts).
        assert c_scene.duration_seconds != u_scene.duration_seconds
        assert cinematic["storyboard"].total_duration_seconds != upbeat["storyboard"].total_duration_seconds

        # Animation treatment must differ.
        assert c_scene.animation_note != u_scene.animation_note

        # Generated Remotion scripts must differ.
        assert cinematic["remotion_script"] != upbeat["remotion_script"]


class TestCompilerFixerRetryLoop:
    def test_injected_error_triggers_one_retry_then_succeeds(self, image_dir, monkeypatch):
        monkeypatch.setenv("FOTOOWL_INJECT_COMPILE_ERROR", "1")
        state = _run(image_dir, "Cinematic wedding reel, slow and emotional")

        assert state["retry_count"] == 1
        assert state["compile_result"].success
        assert state["pipeline_status"] in ("success", "success_no_render")

    def test_retry_context_is_structured_not_blind(self, image_dir, monkeypatch):
        """The fix context passed back to script_generator must contain the
        actual error, not just a generic 'try again' signal."""
        monkeypatch.setenv("FOTOOWL_INJECT_COMPILE_ERROR", "1")

        from src.agents import compiler_fixer

        original = compiler_fixer.compile_and_check
        captured = {}

        def spy(state):
            result = original(state)
            if result.get("last_error_context"):
                captured["context"] = result["last_error_context"]
            return result

        monkeypatch.setattr(compiler_fixer, "compile_and_check", spy)

        # Rebuild the graph so it picks up the monkeypatched node function.
        from src.graph import build_graph as _build

        # graph.py imports compile_and_check by reference at module load time,
        # so patch it at the source too for this test.
        import src.graph as graph_module

        monkeypatch.setattr(graph_module, "compile_and_check", spy)
        app = graph_module.build_graph()
        app.invoke({"image_dir": image_dir, "user_prompt": "Cinematic reel", "retry_count": 0})

        assert "context" in captured
        assert "ERROR:" in captured["context"]
        assert "SUGGESTED FIX SNIPPET" in captured["context"]

    def test_hard_retry_cap_produces_graceful_failure(self, image_dir, monkeypatch):
        """If every compile attempt fails, the graph must exit with a
        structured failure report after MAX_RETRIES -- not loop forever
        or raise."""
        import src.agents.compiler_fixer as cf_module

        def always_fail(state):
            from src.state import CompileError, CompileResult

            retry_count = state.get("retry_count", 0)
            result = CompileResult(
                success=False,
                errors=[CompileError(message="synthetic permanent failure", error_type="TestError")],
            )
            return {
                **state,
                "compile_result": result,
                "retry_count": retry_count + 1,
                "last_error_context": "ERROR: synthetic permanent failure\nSUGGESTED FIX SNIPPET:\nnone",
            }

        monkeypatch.setattr(cf_module, "compile_and_check", always_fail)

        import src.graph as graph_module

        monkeypatch.setattr(graph_module, "compile_and_check", always_fail)
        app = graph_module.build_graph()
        state = app.invoke({"image_dir": image_dir, "user_prompt": "Cinematic reel", "retry_count": 0})

        assert state["pipeline_status"] == "failed_compile"
        assert state["retry_count"] >= MAX_RETRIES
        assert state["failure_report"]["reason"] == "compile_retry_limit_exceeded"
        assert "render_result" not in state  # renderer must never have been reached


class TestImageSelection:
    def test_selects_subset_not_all_images(self, image_dir):
        """Spec 2: not all images need to be used."""
        state = _run(image_dir, "Cinematic wedding reel, slow and emotional")
        all_images = [f for f in os.listdir(image_dir) if f.lower().endswith(".jpg")]

        assert len(state["selected_images"]) < len(all_images)
        assert len(state["selected_images"]) > 0

    def test_fast_pacing_selects_more_images_than_slow(self, image_dir):
        slow_state = _run(image_dir, "Cinematic wedding reel, slow and emotional")
        fast_state = _run(image_dir, "Upbeat birthday reel, fast cuts, energetic")

        assert len(fast_state["selected_images"]) >= len(slow_state["selected_images"])
