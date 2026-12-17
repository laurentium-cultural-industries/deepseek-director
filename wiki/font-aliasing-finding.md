# Finding: HyperFrames aliases system font stacks to Inter

Discovered during [[reverse-si-ident]] (2026-12-16, supervisor diagnosis after the frozen team's v1 diff passed thresholds but visibly mismatched).

**Mechanism** (in the vendored HyperFrames compiler): a `FONT_ALIAS_MAP` maps Helvetica / Arial / Liberation Sans / DejaVu Sans → Inter, and `injectDeterministicFontFaces` injects Inter `@font-face` rules *under the authored family names* — unless the family is declared in an authored `@font-face`, in which case injection stands down for it.

**Fix**: ship the real font files (LiberationSans-Regular.ttf, DejaVuSans.ttf) in the composition's assets and declare authored `@font-face` blocks for every family in the stack; add `text-rendering: auto`.

**Evidence**: v1 (Inter) SSIM mean 0.9913, counter ink span 667–1109 px vs original 744–1177. v2 (real fonts) SSIM mean **0.9996**, ink span identical 744–1177.

**Warning for future reverses**: any original typeset in a system stack will be silently re-typeset in Inter by a naive rebuild. Passing diff thresholds is NOT a match — check glyph ink spans. Full write-up: `.state/reverse-flagship/native/REVERSE.md`.
