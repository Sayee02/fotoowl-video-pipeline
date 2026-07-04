"""
Script Generator node.

Generates a runnable Remotion composition (TSX) from the storyboard.
Retrieves Remotion API context from the `remotion_snippets` collection
before writing code. On a retry pass (state["retry_count"] > 0), the
Compiler & Fixer has already populated state["last_error_context"] with
the most relevant API/error snippet -- the generator uses that as a
targeted-fix instruction rather than regenerating blindly from scratch.
"""

from __future__ import annotations

from ..llm_router import structured_call
from ..rag.vector_store import retrieve_remotion_context
from ..state import PipelineState, Storyboard
from pydantic import BaseModel


class RemotionScript(BaseModel):
    tsx_code: str
    notes: str


SYSTEM_PROMPT = """You are a Remotion code generator. Given a Storyboard and retrieved \
Remotion API snippets, write a single, complete, runnable EventReel.tsx composition \
component. Use <Sequence>, <Img>, <AbsoluteFill>, and interpolate/spring per the \
storyboard's animation_note and transition_in fields. If given a prior compile error \
and a targeted fix snippet, patch only what the error indicates -- do not rewrite \
unrelated parts of the script."""


def _fps() -> int:
    return 30


def _render_scene_tsx(scene, index: int, fps: int) -> str:
    start_frame = int(round(scene.start_time_seconds * fps))
    duration_frames = int(round(scene.duration_seconds * fps))
    caption_block = (
        f"""
      <AbsoluteFill style={{{{justifyContent: 'flex-end', padding: 48}}}}>
        <h1 style={{{{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}}}>
          {scene.caption}
        </h1>
      </AbsoluteFill>"""
        if scene.caption
        else ""
    )
    return f"""
  <Sequence from={{{start_frame}}} durationInFrames={{{duration_frames}}} name="{scene.scene_id}">
    <SceneWithKenBurns src={{staticFile('images/{scene.image_filename}')}} durationInFrames={{{duration_frames}}}>{caption_block}
    </SceneWithKenBurns>
  </Sequence>"""


def _mock_script(storyboard: Storyboard, remotion_context: list[str], fix_note: str | None) -> RemotionScript:
    fps = _fps()
    scenes_tsx = "".join(_render_scene_tsx(s, i, fps) for i, s in enumerate(storyboard.scenes))
    total_frames = int(round(storyboard.total_duration_seconds * fps)) + fps  # small pad

    header_note = f"// Fix applied: {fix_note}\n" if fix_note else ""

    tsx = f"""{header_note}// @ts-nocheck
  import React from 'react';
import {{
  AbsoluteFill,
  Img,
  Sequence,
  staticFile,
  useCurrentFrame,
  interpolate,
}} from 'remotion';

const SceneWithKenBurns: React.FC<{{
  src: string;
  durationInFrames: number;
  children?: React.ReactNode;
}}> = ({{src, durationInFrames, children}}) => {{
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, durationInFrames], [1, 1.08], {{
    extrapolateRight: 'clamp',
  }});
  return (
    <AbsoluteFill>
      <div style={{{{transform: `scale(${{scale}})`, width: '100%', height: '100%'}}}}>
        <Img src={{src}} style={{{{width: '100%', height: '100%', objectFit: 'cover'}}}} />
      </div>
      {{children}}
    </AbsoluteFill>
  );
}};

export const EventReel: React.FC = () => {{
  return (
    <AbsoluteFill style={{{{backgroundColor: 'black'}}}}>
      {scenes_tsx}
    </AbsoluteFill>
  );
}};

// total composition length (frames): {total_frames}
export const EVENT_REEL_DURATION_IN_FRAMES = {total_frames};
export const EVENT_REEL_FPS = {fps};
"""
    return RemotionScript(
        tsx_code=tsx,
        notes=f"Generated from {len(storyboard.scenes)} scenes using {len(remotion_context)} retrieved API snippets."
        + (f" Applied targeted fix: {fix_note}" if fix_note else ""),
    )


def generate_script(state: PipelineState) -> PipelineState:
    storyboard = state["storyboard"]
    retry_count = state.get("retry_count", 0)
    fix_note = state.get("last_error_context")

    query = "Sequence Img AbsoluteFill interpolate Ken Burns crossfade"
    if fix_note:
        query = fix_note[:200]
    remotion_context = retrieve_remotion_context(query, n_results=3)

    result = structured_call(
        node_name="script_generator",
        system_prompt=SYSTEM_PROMPT,
        user_content=(
            f"Storyboard: {storyboard.model_dump_json()}\n"
            f"Retry count: {retry_count}\n"
            f"Prior error / fix context: {fix_note}\n"
            f"Remotion context:\n" + "\n---\n".join(remotion_context)
        ),
        response_model=RemotionScript,
        mock_factory=lambda: _mock_script(storyboard, remotion_context, fix_note),
    )

    return {
        **state,
        "remotion_script": result.tsx_code,
        "remotion_api_context": remotion_context,
    }
