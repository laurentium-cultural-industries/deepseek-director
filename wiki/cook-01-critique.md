# Cook-01 — critique: ONE STILL SWINGING vs the feed

The build: `.state/cook-01/` — deterministic HyperFrames composition, 360 frames / 12 s / 1920×1080, rendered locally (`renders/cook-01.mp4`, contact sheet `renders/cook-01-sheet.png`, frames 180 + 355 pulled full-size). Judged against the [[cook-01-feed-read|feed grammar]]: hoarded accent, instrument frame, transformation over cuts, dwell, type as matter, gravity.

## What landed

- **The arc is legible without a word.** Field swings in near-unison (f60–210), the stilling eats it from the edges in (f210–300, `STILL MOVING 27 → 15 → 1` on the HUD), the ground inverts, one red ball keeps swinging under the locked caption. A viewer who reads nothing still gets the plot: population → subtraction → survivor.
- **The instrument frame works.** Renau/KRONOS register — `SWING 007`, `F 355 / 360`, the bottom hairline with `GRAVITY · PHASE · ONE RED` — frames the spectacle as measurement, and the counters are honest: the swing count is the red pendulum's true zero-crossings, the survivor count is computed from the decay envelopes, not typed in.
- **The red is hoarded correctly.** One red object in 360 frames; chrome, bone, black do everything else. At frame 180 the chrome gradient reads as real metal and the red sits in the field like a fact.
- **Dwell discipline held.** No cuts anywhere; the only transition is the 30-frame ground inversion. The caption arrives *while the swing continues* — the piece refuses to freeze for its own title, which is the si-ident lesson applied.
- **Determinism is total.** Every state is a pure function of frame (pendulum = sine with per-ball period/phase/envelope). Re-renders are frame-identical; the piece can be diffed, which is the house standard.

## What didn't

1. **The ending's wire vanishes — the one true defect.** Wires are stroked bone (`#f2ede6`); on the inverted bone ground they disappear. Frame 355: the red ball *floats*, unattached, and sheet-7's whole point — a sphere *hanging* — is lost. Worse, the 26 ghosts at 10% opacity become white-on-bone blobs: not stilled chrome, just faint bubbles. The inversion spends the ground but forgets the ink of the field itself.
2. **The field hangs in a band.** Wire lengths 470–850 put every ball in the upper two-thirds; the lower third is void until the caption. At full res it reads as negative space; at contact-sheet scale it reads as a mobile over emptiness. Sheet-7's field sprawls diagonally and fills its frame — mine is more sedate than the source.
3. **Chrome flattens at small scale.** The radial gradient is honest metal at 1080p, pearl at thumbnail. The feed's chrome (sheet-7) survives downscaling because its balls are bigger and fewer per frame.
4. **The stilling beat is ~0.5 s long.** f210–300 plus inversion f318–348 makes the last third all departure; the full-field beat (the piece's best movement — detuned periods breathing in and out of unison) could hold another second.

## What round 2 changes

- **Wires lerp with the inversion** (bone → #3a3a3a across f318–348), and **ghosts fade fully out during the inversion** instead of ghosting on bone — the final frame becomes sheet-7's exact sentence: one red sphere, one dark wire, white world, caption. (Fix for defect 1, and it deletes the bubble problem rather than shading it.)
- **Lengthen the wires** (lengths 560–980, two balls near-full-height) so the field reaches into the lower third and the composition sprawls instead of hanging. (Defect 2.)
- **Fewer, larger balls** — 19 instead of 27, radii 14–32 — so the chrome survives thumbnail scale. (Defect 3.)
- **Rebalance the beats**: field 2.0–8.0 s, stilling 8.0–10.5 s, inversion 10.5–12 s. (Defect 4.)

## Process note for the fleet (worth more than the piece)

The first render came out **all black** and `hyperframes check` passed anyway. Cause: a composition driven only by `window.__seek` is never advanced by the producer — without a `window.__timelines[<id>]` registration the runtime has nothing to drive, so every captured frame is frame 0 (which, for a fade-in piece, is black). The fix is the paused-timeline shim from the reverse-flagship rebuild (totalTime → frame → seek). `data-no-timeline` makes the lint quiet and the render wrong. **Any future cook: register the shim, and contact-sheet your render before believing it.** The check gate checks the page, not the film.

## Verdict

A real piece, honestly built from the feed's grammar — not a copy of any sheet, and its best beat (the stilling, counted live on the HUD) is its own. The ending is 80% there: the inversion is the right idea executed one colour short. Round 2 is a small, known fix list, not a rescue. **Cook-01: pass, with the wire defect on the record.**
