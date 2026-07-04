"""
Renderer node.

Only reached once compile_result.success is True. Writes the final TSX
into the Remotion project scaffold and, if FOTOOWL_ATTEMPT_RENDER=1 and a
working Node/Remotion toolchain is available, invokes `npx remotion render`
to produce a real MP4 (spec section 6 bonus, +5 pts).

By default (FOTOOWL_ATTEMPT_RENDER unset) the node performs the file-write
step only and reports the render as skipped with a clear reason, per spec
section 7: "If you get stuck on Remotion rendering specifically, document
what you attempted and submit the storyboard and generated script."
"""

from __future__ import annotations

import os
import shutil
import subprocess

from ..state import PipelineState, RenderResult

REMOTION_PROJECT_DIR = os.environ.get("FOTOOWL_REMOTION_DIR", "./remotion")


def _write_script_into_project(tsx_code: str) -> str:
    src_dir = os.path.join(REMOTION_PROJECT_DIR, "src")
    os.makedirs(src_dir, exist_ok=True)
    out_path = os.path.join(src_dir, "EventReel.tsx")
    with open(out_path, "w") as f:
        f.write(tsx_code)
    return out_path


def _copy_images_into_public(image_dir: str, selected: list[str]) -> None:
    public_images_dir = os.path.join(REMOTION_PROJECT_DIR, "public", "images")
    os.makedirs(public_images_dir, exist_ok=True)
    for fname in selected:
        src = os.path.join(image_dir, fname)
        dst = os.path.join(public_images_dir, fname)
        if os.path.isfile(src) and not os.path.isfile(dst):
            shutil.copy2(src, dst)


def render_video(state: PipelineState) -> PipelineState:
    tsx_code = state["remotion_script"]
    image_dir = state["image_dir"]
    selected = state.get("selected_images", [])

    script_path = _write_script_into_project(tsx_code)
    _copy_images_into_public(image_dir, selected)

    attempt_real_render = os.environ.get("FOTOOWL_ATTEMPT_RENDER") == "1"

    if not attempt_real_render:
        result = RenderResult(
            success=False,
            output_path=None,
            message=(
                f"Render skipped by default (FOTOOWL_ATTEMPT_RENDER not set). "
                f"Script written to {script_path} and is ready to render with: "
                f"`npx remotion render src/index.ts EventReel out/event-reel.mp4` "
                f"from the {REMOTION_PROJECT_DIR} directory once `npm install` has "
                f"been run there."
            ),
        )
        return {**state, "render_result": result, "pipeline_status": "success_no_render"}

    try:
        out_dir = os.path.join(REMOTION_PROJECT_DIR, "out")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "event-reel.mp4")
        proc = subprocess.run(
            ["npx", "remotion", "render", "src/index.ts", "EventReel", out_path],
            cwd=REMOTION_PROJECT_DIR,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if proc.returncode == 0:
            result = RenderResult(success=True, output_path=out_path, message="Render succeeded.")
            return {**state, "render_result": result, "pipeline_status": "success"}
        else:
            result = RenderResult(
                success=False,
                output_path=None,
                message=f"Render process failed (exit {proc.returncode}): {proc.stderr[-2000:]}",
            )
            return {**state, "render_result": result, "pipeline_status": "failed_render"}
    except Exception as exc:  # noqa: BLE001 -- surface any toolchain error into the report
        result = RenderResult(success=False, output_path=None, message=f"Render attempt raised: {exc}")
        return {**state, "render_result": result, "pipeline_status": "failed_render"}
