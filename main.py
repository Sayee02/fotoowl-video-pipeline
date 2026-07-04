"""
Entry point: run the full pipeline on the provided image folder + a prompt.

Usage:
    python main.py --images ./images --prompt "Cinematic wedding reel, slow and emotional" --out ./sample_output/run1
"""

from __future__ import annotations

import argparse
import json
import os

from src.graph import build_graph, render_mermaid
from src.state import PipelineState


def _serialize_state(state: dict) -> dict:
    out = {}
    for k, v in state.items():
        if hasattr(v, "model_dump"):
            out[k] = v.model_dump()
        elif isinstance(v, list) and v and hasattr(v[0], "model_dump"):
            out[k] = [item.model_dump() for item in v]
        else:
            out[k] = v
    return out


def run(image_dir: str, prompt: str, out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)

    app = build_graph()
    initial_state: PipelineState = {
        "image_dir": image_dir,
        "user_prompt": prompt,
        "retry_count": 0,
    }
    final_state = app.invoke(initial_state)

    serializable = _serialize_state(final_state)

    with open(os.path.join(out_dir, "final_state.json"), "w") as f:
        json.dump(serializable, f, indent=2, default=str)

    with open(os.path.join(out_dir, "storyboard.json"), "w") as f:
        json.dump(serializable.get("storyboard"), f, indent=2, default=str)

    with open(os.path.join(out_dir, "EventReel.tsx"), "w") as f:
        f.write(final_state.get("remotion_script", ""))

    render_mermaid(os.path.join(out_dir, "graph_diagram.mmd"))

    print(f"Pipeline status: {final_state.get('pipeline_status')}")
    print(f"Retry count: {final_state.get('retry_count', 0)}")
    print(f"Selected images: {final_state.get('selected_images')}")
    print(f"Output written to: {out_dir}")

    return final_state


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", default="./images")
    parser.add_argument("--prompt", default="Cinematic wedding reel, slow and emotional, warm tones, minimal text")
    parser.add_argument("--out", default="./sample_output/run")
    args = parser.parse_args()

    run(args.images, args.prompt, args.out)
