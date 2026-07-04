"""
Seed documents for the two Chroma collections.

Chunking strategy (documented fully in README.md "RAG design decisions"):

  style_guides:
    One chunk per (visual_style, facet) pair -- e.g. "cinematic / pacing",
    "cinematic / caption_tone". Style guidance is short, prose, and most
    useful when retrieval can return a narrow facet that matches exactly
    what the storyboard writer needs at that moment (e.g. only pacing
    guidance, not the whole style guide). Chunk size is intentionally
    small (~40-80 tokens) since these are already dense/atomic units --
    splitting further would break coherence, merging would dilute
    retrieval precision.

  remotion_snippets:
    One chunk per component/function, each a complete, runnable usage
    example with a short docstring-style header. Code snippets need to
    stay whole (splitting a <Sequence> example mid-function would produce
    a useless, non-runnable fragment), so chunking here is "one semantic
    unit = one chunk" rather than token-count-based.
"""

STYLE_GUIDES = [
    # --- cinematic ---
    {
        "id": "cinematic-pacing",
        "style": "cinematic",
        "facet": "pacing",
        "text": (
            "Cinematic wedding reels favor slow pacing: 3-5 seconds per scene, "
            "long holds on emotional close-ups, minimal cuts. Let moments breathe "
            "rather than rushing the sequence."
        ),
    },
    {
        "id": "cinematic-visual",
        "style": "cinematic",
        "facet": "visual_treatment",
        "text": (
            "Warm, slightly desaturated color grade. Soft Ken Burns zooms (slow "
            "scale from 1.0 to 1.08 over the scene duration). Vignette at scene "
            "edges. Avoid hard cuts; use crossfades of 400-600ms."
        ),
    },
    {
        "id": "cinematic-caption",
        "style": "cinematic",
        "facet": "caption_tone",
        "text": (
            "Captions are sparse and emotional: short phrases like 'forever begins "
            "here', serif or elegant script font, fades in slowly, placed low-third, "
            "never more than one caption per scene."
        ),
    },
    {
        "id": "cinematic-transition",
        "style": "cinematic",
        "facet": "transition",
        "text": (
            "Crossfade transitions only. No wipes, no flashy zooms between scenes. "
            "Transition duration roughly 15% of the shorter adjacent scene's length."
        ),
    },
    # --- upbeat ---
    {
        "id": "upbeat-pacing",
        "style": "upbeat",
        "facet": "pacing",
        "text": (
            "Upbeat birthday/celebration reels favor fast pacing: 1-2 seconds per "
            "scene, frequent cuts synced to an implied beat, energetic rhythm "
            "throughout."
        ),
    },
    {
        "id": "upbeat-visual",
        "style": "upbeat",
        "facet": "visual_treatment",
        "text": (
            "High saturation, punchy contrast. Quick scale-bounce entrance for each "
            "image (overshoot to 1.1 then settle to 1.0 in under 300ms). Occasional "
            "quick shake/flash accent on beat drops."
        ),
    },
    {
        "id": "upbeat-caption",
        "style": "upbeat",
        "facet": "caption_tone",
        "text": (
            "Bold, chunky sans-serif captions, high contrast color pop, playful "
            "phrasing ('let's gooo!', 'party mode: on'), animated in with a scale "
            "or bounce, can appear multiple times per scene."
        ),
    },
    {
        "id": "upbeat-transition",
        "style": "upbeat",
        "facet": "transition",
        "text": (
            "Dynamic transitions: quick slides, whip-pans, or hard cuts on a beat. "
            "Transition duration under 200ms so energy never dips."
        ),
    },
    # --- corporate ---
    {
        "id": "corporate-pacing",
        "style": "corporate",
        "facet": "pacing",
        "text": (
            "Corporate highlight reels use medium, even pacing: 2-3 seconds per "
            "scene, consistent rhythm, no scene overstays its welcome but nothing "
            "feels rushed either."
        ),
    },
    {
        "id": "corporate-visual",
        "style": "corporate",
        "facet": "visual_treatment",
        "text": (
            "Clean, neutral color grade, no heavy filters. Minimal, subtle Ken "
            "Burns pan (no more than 5% movement). Consistent letterboxing/frame "
            "treatment across all scenes for a polished, uniform look."
        ),
    },
    {
        "id": "corporate-caption",
        "style": "corporate",
        "facet": "caption_tone",
        "text": (
            "Professional, informative captions: names/roles/context ('Keynote — "
            "Product Launch'), clean sans-serif, fades in and out smoothly, "
            "positioned consistently (lower-third band)."
        ),
    },
    {
        "id": "corporate-transition",
        "style": "corporate",
        "facet": "transition",
        "text": (
            "Subtle transitions only: short crossfades or clean cuts. No playful "
            "or high-motion transitions -- consistency and restraint read as "
            "professional."
        ),
    },
]

REMOTION_SNIPPETS = [
    {
        "id": "sequence-basic",
        "topic": "Sequence",
        "text": (
            "// Sequence places a child at a specific frame offset and duration.\n"
            "import {Sequence} from 'remotion';\n"
            "<Sequence from={30} durationInFrames={90}>\n"
            "  <MyScene />\n"
            "</Sequence>"
        ),
    },
    {
        "id": "img-component",
        "topic": "Img",
        "text": (
            "// Img loads a static asset and waits for it before rendering the frame.\n"
            "import {Img, staticFile} from 'remotion';\n"
            "<Img src={staticFile('photos/DSC_1234.jpg')} style={{width: '100%', height: '100%', objectFit: 'cover'}} />"
        ),
    },
    {
        "id": "ken-burns-zoom",
        "topic": "interpolate zoom (Ken Burns)",
        "text": (
            "// Ken Burns slow zoom using interpolate + useCurrentFrame.\n"
            "import {useCurrentFrame, interpolate} from 'remotion';\n"
            "const frame = useCurrentFrame();\n"
            "const scale = interpolate(frame, [0, durationInFrames], [1, 1.08], {extrapolateRight: 'clamp'});\n"
            "<div style={{transform: `scale(${scale})`}}><Img .../></div>"
        ),
    },
    {
        "id": "abs-fill-caption",
        "topic": "AbsoluteFill caption overlay",
        "text": (
            "// AbsoluteFill layers a caption over the image.\n"
            "import {AbsoluteFill} from 'remotion';\n"
            "<AbsoluteFill>\n"
            "  <Img ... />\n"
            "  <AbsoluteFill style={{justifyContent: 'flex-end', padding: 40}}>\n"
            "    <h1 style={{color: 'white', fontSize: 48}}>{caption}</h1>\n"
            "  </AbsoluteFill>\n"
            "</AbsoluteFill>"
        ),
    },
    {
        "id": "crossfade-transition",
        "topic": "crossfade between scenes",
        "text": (
            "// Crossfade: overlap two Sequences and fade opacity across the overlap window.\n"
            "import {interpolate, useCurrentFrame} from 'remotion';\n"
            "const opacity = interpolate(frame, [0, transitionFrames], [0, 1], {extrapolateRight: 'clamp'});\n"
            "<div style={{opacity}}><Img .../></div>"
        ),
    },
    {
        "id": "spring-bounce",
        "topic": "spring bounce entrance (upbeat style)",
        "text": (
            "// spring() gives a bouncy scale-in, good for upbeat pacing.\n"
            "import {spring, useCurrentFrame, useVideoConfig} from 'remotion';\n"
            "const frame = useCurrentFrame();\n"
            "const {fps} = useVideoConfig();\n"
            "const scale = spring({frame, fps, config: {damping: 8, stiffness: 120}});\n"
            "<div style={{transform: `scale(${scale})`}}>...</div>"
        ),
    },
    {
        "id": "composition-register",
        "topic": "registering a Composition",
        "text": (
            "// Root.tsx registers the composition Remotion will render.\n"
            "import {Composition} from 'remotion';\n"
            "export const RemotionRoot: React.FC = () => (\n"
            "  <Composition id=\"EventReel\" component={EventReel} durationInFrames={900} fps={30} width={1080} height={1920} />\n"
            ");"
        ),
    },
    {
        "id": "common-error-undefined-staticfile",
        "topic": "error: staticFile path not found",
        "text": (
            "// Error: 'Content not found for staticFile()' usually means the path is\n"
            "// relative to the /public directory, not the project root. Fix: move\n"
            "// images into /public/photos and reference as staticFile('photos/x.jpg')."
        ),
    },
    {
        "id": "common-error-hooks-outside-component",
        "topic": "error: hooks called outside component",
        "text": (
            "// Error: 'Invalid hook call' when useCurrentFrame()/useVideoConfig() are\n"
            "// called inside a plain function instead of a React functional component.\n"
            "// Fix: wrap the logic in a component (capitalized name) and call the hook\n"
            "// at its top level."
        ),
    },
    {
        "id": "common-error-durationinframes-mismatch",
        "topic": "error: sequence exceeds composition duration",
        "text": (
            "// Error: 'Sequence duration exceeds parent composition' -- the sum of a\n"
            "// Sequence's `from` + `durationInFrames` is larger than the root\n"
            "// Composition's durationInFrames. Fix: recompute total frames as\n"
            "// fps * total_duration_seconds and pass that to the Composition, or trim\n"
            "// the offending Sequence."
        ),
    },
]
