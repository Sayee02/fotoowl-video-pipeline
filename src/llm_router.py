"""
Multi-model routing layer.

Cost/quality rationale (documented in full in README.md section
"Model selection rationale"):

    Node                | Dev model         | Final-submission model
    --------------------|--------------------|------------------------
    image_analyser      | claude-haiku-4-5   | claude-haiku-4-5
    storyboard_writer    | claude-haiku-4-5   | claude-sonnet-5
    script_generator     | claude-haiku-4-5   | claude-sonnet-5
    compiler_fixer       | claude-haiku-4-5   | claude-haiku-4-5
    renderer (no LLM call -- deterministic tool invocation)

Reasoning: image_analyser and compiler_fixer are high-volume,
narrow-output tasks (per-image tags, per-error patches) where a cheap,
fast model is sufficient and keeps iteration cost down while testing
against 8-12 images per run. storyboard_writer and script_generator
are the two nodes whose output quality most directly determines the
final video's narrative coherence and whether the generated code
compiles on the first attempt -- these get the stronger model for the
graded/final run, trading a few cents of API cost for materially fewer
compiler_fixer retry loops.

All calls go through `structured_call`, which enforces a Pydantic
response model -- there is no free-text parsing anywhere in the
pipeline (spec section 3.4).
"""

from __future__ import annotations

import json
import os
from typing import Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def _load_env_file(path: str = ".env") -> None:
    if not os.path.exists(path):
        return

    try:
        with open(path, encoding="utf-8") as env_file:
            for raw_line in env_file:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue

                key, value = line.split("=", 1)
                key = key.strip()
                if not key or key in os.environ:
                    continue

                os.environ[key] = value.strip().strip('"').strip("'")
    except OSError:
        return


_load_env_file()

USE_MOCK = os.environ.get("FOTOOWL_USE_MOCK_LLM", "1") == "1"

# Node -> model name used when FOTOOWL_FINAL_SUBMISSION=1
DEV_MODEL = "gemini-2.5-flash"
FINAL_MODEL_OVERRIDES = {
    "storyboard_writer": "gemini-2.5-pro",
    "script_generator": "gemini-2.5-pro",
}


def model_for_node(node_name: str) -> str:
    if os.environ.get("FOTOOWL_FINAL_SUBMISSION") == "1":
        return FINAL_MODEL_OVERRIDES.get(node_name, DEV_MODEL)
    return DEV_MODEL


def _gemini_api_key() -> str:
    return os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GOOGLE_API_KEY", "")


def _parse_json_response(text: str, response_model: Type[T]) -> T:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if "\n" in cleaned:
            cleaned = cleaned.split("\n", 1)[1].strip()

    return response_model.model_validate_json(cleaned)


def structured_call(
    node_name: str,
    system_prompt: str,
    user_content: str,
    response_model: Type[T],
    mock_factory=None,
) -> T:
    """
    Calls the routed model for `node_name` and returns a validated instance
    of `response_model`.

    In mock mode (default, and always true under pytest so the test suite
    needs no API key -- spec section 3.5), `mock_factory` is called instead
    of hitting the network. `mock_factory` is a zero-arg callable supplied
    by each agent module that returns a plausible, input-aware instance of
    `response_model`.
    """
    model = model_for_node(node_name)

    if USE_MOCK or mock_factory is not None and os.environ.get("FOTOOWL_FORCE_MOCK") == "1":
        if mock_factory is None:
            raise RuntimeError(
                f"No mock_factory provided for node '{node_name}' while running in mock mode."
            )
        return mock_factory()

    api_key = _gemini_api_key()
    if not api_key:
        raise RuntimeError("Missing Gemini API key. Set GEMINI_API_KEY in your environment or .env file.")

    import google.generativeai as genai
    from google.generativeai.types import GenerationConfig

    genai.configure(api_key=api_key)
    client = genai.GenerativeModel(model_name=model, system_instruction=system_prompt)
    response = client.generate_content(
        user_content,
        generation_config=GenerationConfig(
            temperature=0,
            response_mime_type="application/json",
        ),
    )

    response_text = getattr(response, "text", "") or ""
    if not response_text:
        raise RuntimeError("Gemini did not return any text for structured output.")

    try:
        return _parse_json_response(response_text, response_model)
    except Exception as exc:
        raise RuntimeError(f"Gemini returned invalid structured JSON: {response_text}") from exc
