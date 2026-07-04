# FotoOwl — Image-to-Video Multiagent Pipeline

A LangGraph-orchestrated multiagent pipeline that turns a folder of event
photos plus a free-text style prompt into a rendered Remotion video reel.
Built for the FotoOwl AI Engineer take-home task.

Run against the 11 sample wedding photos in `images/`, this pipeline
demonstrably produces different pacing, captions, and animation treatment
for the same image set depending on the prompt — see
[Sample output](#sample-output) below.

## 1. Setup

Requires Python 3.11+ and Node.js (for Remotion; only needed if you want
to actually render).

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in GEMINI_API_KEY only if you want real LLM calls
```

By default the pipeline runs **fully mocked** (`FOTOOWL_USE_MOCK_LLM=1`),
so it works immediately with no API key — this is also how the test suite
runs. To use real Gemini models, set `GEMINI_API_KEY` and
`FOTOOWL_USE_MOCK_LLM=0`.

## 2. Run it

```bash
python main.py \
  --images ./images \
  --prompt "Cinematic wedding reel, slow and emotional, warm tones, minimal text" \
  --out ./sample_output/my_run
```

This writes `final_state.json`, `storyboard.json`, `EventReel.tsx`, and
`graph_diagram.mmd` into `--out`, and also writes the generated script +
copies the selected images into `./remotion/` so it's ready to render.

Try the other two example prompts from the task spec to see the pipeline
behave differently on the same photos:

```bash
python main.py --images ./images --prompt "Upbeat birthday reel, fast cuts, bold captions, energetic" --out ./sample_output/upbeat_run
python main.py --images ./images --prompt "Clean corporate highlights, professional tone, subtle transitions" --out ./sample_output/corporate_run
```

### Rendering an actual video (bonus)

```bash
cd remotion
npm install
npm run render
```

Or set `FOTOOWL_ATTEMPT_RENDER=1` before running `main.py` and the
pipeline's `renderer` node will invoke `npx remotion render` itself and
report the result in `final_state.json`.

### Tests

```bash
pytest tests/ -v
```

Runs fully mocked — no API key required.

## 3. LangGraph graph diagram

```mermaid
graph TD;
    __start__([__start__]):::first
    intent_parser(intent_parser)
    image_analyser(image_analyser)
    storyboard_writer(storyboard_writer)
    script_generator(script_generator)
    compiler_fixer(compiler_fixer)
    renderer(renderer)
    report_failure(report_failure)
    __end__([__end__]):::last

    __start__ --> intent_parser
    intent_parser --> image_analyser
    image_analyser --> storyboard_writer
    storyboard_writer --> script_generator
    script_generator --> compiler_fixer
    compiler_fixer -.->|success| renderer
    compiler_fixer -.->|fail, retries left| script_generator
    compiler_fixer -.->|fail, retries exhausted| report_failure
    renderer --> __end__
    report_failure --> __end__
```

(Raw Mermaid source is also written to `graph_diagram.mmd` on every run,
via `src.graph.render_mermaid()`.)

**The retry loop, concretely:** `compiler_fixer` never just tells
`script_generator` "try again." On failure it retrieves the most relevant
Remotion API/error snippet from the `remotion_snippets` Chroma collection
and writes `ERROR: ... \nSUGGESTED FIX SNIPPET: ...` into
`state["last_error_context"]`. `script_generator`'s next pass is
instructed to patch only what that error indicates, not regenerate from
scratch. A hard cap (`state.MAX_RETRIES = 3`) routes to `report_failure`
instead of looping forever — see `tests/test_pipeline.py::TestCompilerFixerRetryLoop`
for both the "one retry then succeeds" and "cap exceeded → graceful exit"
cases, exercised via the `FOTOOWL_INJECT_COMPILE_ERROR=1` demo flag
(`sample_output/retry_loop_demo/`).

## 4. Model selection rationale

| Node | Dev model | Final-submission model | Why |
|---|---|---|---|
| `intent_parser` | gemini-2.5-flash | gemini-2.5-flash | Single small structured extraction; no quality pressure. |
| `image_analyser` | gemini-2.5-flash | gemini-2.5-flash | Runs once per image (8-12x per run) — high call volume, narrow structured output (tags/quality score). Cheap model keeps iteration cost down. |
| `storyboard_writer` | gemini-2.5-flash | **gemini-2.5-pro** | Narrative sequencing quality directly determines whether the reel *feels* coherent — this is the highest-leverage node for output quality, so it gets upgraded for the graded run. |
| `script_generator` | gemini-2.5-flash | **gemini-2.5-pro** | Code-generation correctness on the first attempt directly reduces `compiler_fixer` retry loops (each retry costs another script-gen + compile round-trip), so a stronger model here pays for itself. |
| `compiler_fixer` | gemini-2.5-flash | gemini-2.5-flash | Retrieval-augmented, narrow patch task (fix one reported error) — doesn't need the strongest model. |
| `renderer` | *(no LLM call)* | *(no LLM call)* | Deterministic file I/O + subprocess invocation. |

Toggle with `FOTOOWL_FINAL_SUBMISSION=1` (see `src/llm_router.py:model_for_node`).
Every call goes through `structured_call()`, which forces a Pydantic
response model via tool-use — there is no free-text parsing anywhere in
the pipeline.

## 5. RAG design decisions

Two local Chroma collections (`src/rag/vector_store.py`), persisted to
`./.chroma`:

**`style_guides`** — one chunk per `(visual_style, facet)` pair (e.g.
`cinematic / pacing`, `upbeat / caption_tone`). Style guidance is already
short, dense prose; splitting further would break coherence, and merging
facets together would dilute retrieval precision when `storyboard_writer`
wants *only* pacing guidance at that moment. Retrieval is filtered by
`where={"style": intent.visual_style}` so it only ever pulls from the
requested style's facets.

**`remotion_snippets`** — one chunk per component/function/error pattern,
each a complete, runnable usage example (not split mid-function, since a
half-a-`<Sequence>` example is useless). `script_generator` retrieves
generically on first pass (`"Sequence Img AbsoluteFill interpolate..."`);
`compiler_fixer` retrieves using the *actual error message* as the query
on a retry pass, so the snippet returned is targeted to the specific
failure (see `common-error-*` entries in `src/rag/seed_data.py`).

**Embedding function:** a small, fully offline hashing-based bag-of-words
embedder (`LocalHashingEmbeddingFunction` in `vector_store.py`) instead of
Chroma's default sentence-transformers embedder. The default downloads an
ONNX model from the model hub on first use; this environment has no route
to that host, and spec section 7 only requires the store to "run locally
without a cloud account." **Known limitation:** this is lexical-overlap
retrieval, not deep semantic similarity — swapping in a real local
sentence-embedding model (e.g. `all-MiniLM-L6-v2` loaded from a
pre-downloaded local path) would improve retrieval quality with no other
code changes, since it sits behind the same `EmbeddingFunction` interface.

## 6. Known limitations / what I'd do differently with more time

- **Vision model is mocked with per-filename lookup data**, not a real
  image API call — swapping `_mock_analysis` in
  `src/agents/image_analyser.py` for a real multimodal call (passing
  base64 image bytes) is the one node most worth de-mocking first.
- **Retrieval is lexical, not semantic** (see above) — fine for this
  small, curated corpus, would degrade on a larger/messier one.
- **Compiler is a static validator**, not a real `tsc`/Remotion bundler
  invocation, so it only catches structural issues (unbalanced braces,
  missing imports/exports, missing asset files) — not deeper TypeScript
  type errors. A follow-up would shell out to `tsc --noEmit` against the
  written file for real compiler diagnostics.
- **Rendering is off by default** (`FOTOOWL_ATTEMPT_RENDER=0`) since it
  requires `npm install`-ing Remotion's fairly heavy dependency tree.
  The pipeline always writes a ready-to-render project to `./remotion/`;
  `cd remotion && npm install && npm run render` produces the actual MP4.
- **Image selection** is a simple quality/tag-based ranking + pacing-driven
  cap — a stronger version would jointly optimize selection *and*
  sequencing rather than selecting first and sequencing second.

## 7. Repository contents

```
main.py                    entry point
src/
  state.py                 shared TypedDict state + all Pydantic schemas
  intent_parser.py          raw prompt -> VideoIntent
  llm_router.py              multi-model routing + mockable structured_call()
  graph.py                    LangGraph StateGraph assembly + retry routing
  agents/
    image_analyser.py
    storyboard_writer.py
    script_generator.py
    compiler_fixer.py
    renderer.py
  rag/
    seed_data.py             style guide + Remotion snippet corpus
    vector_store.py           Chroma wrapper + offline embedding function
remotion/                  Remotion project scaffold (renderer writes into this)
tests/
  test_pipeline.py            3 scenarios + retry loop + image selection
  test_llm_judge.py            LLM-as-judge narrative coherence test
sample_output/
  cinematic_run/ upbeat_run/ corporate_run/    three prompt scenarios
  retry_loop_demo/                              retry loop exercised end-to-end
images/                    the 11 provided event photos
.env.example
requirements.txt
```

## 8. Live-review readiness

The graph is intentionally modular (`graph.py` is ~15 lines of node/edge
wiring) so that adding a node (e.g. an "audio/music sync" step between
`storyboard_writer` and `script_generator`) or changing routing logic
(e.g. adding a second conditional branch after `image_analyser` for
"too few good images, ask for more") is a small, local diff — new node
function, one `add_node`, rewire the adjacent edges.
