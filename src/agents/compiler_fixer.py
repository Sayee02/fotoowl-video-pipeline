"""
Compiler & Fixer node.

Statically validates the generated Remotion TSX (balanced braces, required
imports/exports present, every staticFile() image reference actually exists
on disk). On failure, the structured CompileError is NOT just retried
blindly: it's used to retrieve the most relevant Remotion API/error snippet
from the `remotion_snippets` collection (spec 3.3), which is written to
`state["last_error_context"]` for the Script Generator's next, targeted
pass (spec 3.1's "structured context so the generator can produce a
targeted fix, not just retry blindly").

A hard retry cap (state.state.MAX_RETRIES) is enforced by the graph's
conditional edge in graph.py, not here -- this node only reports success/
failure and increments the counter.
"""

from __future__ import annotations

import os
import re

from ..rag.vector_store import retrieve_remotion_context
from ..state import CompileError, CompileResult, PipelineState

REQUIRED_IMPORTS = ["Sequence", "Img", "AbsoluteFill", "staticFile"]
REQUIRED_EXPORT = "export const EventReel"

_STATIC_FILE_RE = re.compile(r"staticFile\(['\"]images/([^'\"]+)['\"]\)")


def _validate(tsx_code: str, image_dir: str) -> CompileResult:
    errors: list[CompileError] = []

    if tsx_code.count("{") != tsx_code.count("}"):
        errors.append(CompileError(message="Unbalanced curly braces in generated TSX.", error_type="SyntaxError"))
    if tsx_code.count("(") != tsx_code.count(")"):
        errors.append(CompileError(message="Unbalanced parentheses in generated TSX.", error_type="SyntaxError"))

    for imp in REQUIRED_IMPORTS:
        if imp not in tsx_code:
            errors.append(CompileError(message=f"Missing required import/usage: {imp}", error_type="ImportError"))

    if REQUIRED_EXPORT not in tsx_code:
        errors.append(CompileError(message="Missing 'export const EventReel' composition component.", error_type="ExportError"))

    referenced = set(_STATIC_FILE_RE.findall(tsx_code))
    on_disk = set(os.listdir(image_dir)) if os.path.isdir(image_dir) else set()
    for fname in referenced:
        if fname not in on_disk:
            errors.append(
                CompileError(
                    message=f"staticFile() references '{fname}' which was not found in {image_dir}.",
                    error_type="AssetNotFoundError",
                )
            )

    return CompileResult(success=len(errors) == 0, errors=errors)


def compile_and_check(state: PipelineState) -> PipelineState:
    tsx_code = state["remotion_script"]
    image_dir = state["image_dir"]
    retry_count = state.get("retry_count", 0)

    # Test/demo hook: allows deterministically exercising the retry loop
    # without needing a real flaky compiler. Off by default.
    if os.environ.get("FOTOOWL_INJECT_COMPILE_ERROR") == "1" and retry_count == 0:
        tsx_code = tsx_code.replace(
            "staticFile('images/", "staticFile('images/MISSING_"
        )

    result = _validate(tsx_code, image_dir)

    new_state: PipelineState = {**state, "compile_result": result}

    if result.success:
        new_state["last_error_context"] = None
        return new_state

    # Retrieve the most relevant snippet for the *first* error to seed a
    # targeted fix next pass.
    top_error = result.errors[0]
    context_chunks = retrieve_remotion_context(top_error.message, n_results=1)
    fix_context = context_chunks[0] if context_chunks else top_error.message

    new_state["retry_count"] = retry_count + 1
    new_state["last_error_context"] = f"ERROR: {top_error.message}\nSUGGESTED FIX SNIPPET:\n{fix_context}"
    return new_state
