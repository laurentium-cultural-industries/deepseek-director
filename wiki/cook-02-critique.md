# Cook-02 — critique: ONE STILL SWINGING, round 2

The build: `.state/cook-02/` — deterministic HyperFrames composition, 360 frames / 12 s / 1920×1080 / 30 fps, rendered locally (`renders/cook-02.mp4`, contact sheet `renders/cook-02-sheet.png`, frames 180 + 355 pulled full-size and inspected). Cook-01 preserved untouched as v1. Round 2 applies the exact fix list from [[cook-01-critique]]; alex's verdict on v1 was "yeah shit that looks quite good", so this round fixes defects, it does not redesign.

## What changed (the four fixes)

1. **The ending's wire survives.** All wires lerp bone → `#3a3a3a` across the inversion (now f315–350), the red wire firms from 0.34 to 0.85 opacity and is drawn at 1.5 px. Ghost opacity is multiplied by `(1 − inv)`, so the 18 stilled chrome fade fully out during the inversion instead of ghosting on bone. Frame 355 is sheet-7's exact sentence: one red sphere *hanging* from a visible dark wire, bone world, caption, HUD reading `STILL MOVING 1`. The floating ball and the white-on-bone bubbles are both gone — verified at full size, not inferred.
2. **The field sprawls.** Wire lengths 560–899 by formula, two forced near-full-height (980, 955). Ball centres run y500–920; at frame 180 balls sit in the lower third and two hang just above the bottom rule. The mobile-over-emptiness read is gone.
3. **Fewer, larger balls.** 19 instead of 27, radii 14–32 (red 32, centre). Chrome reads as metal at full size and survives the contact sheet far better than v1's pearl dots. Every counter is computed, never typed: HUD `N` and the caption sub (`19 PENDULUMS · 18 STILLED · 1 RED`) are built from `P.length` in JS; `SWING` is the red pendulum's true zero-crossings; `STILL MOVING` counts live decay envelopes (sheet shows 19 → 5 at f300 → 1 at f330).
4. **Beats rebalanced.** Fade-in 0–2.0 s, field 2.0–8.0 s (a full second longer than v1), stilling 8.0–10.5 s (edges first, decayStart f240→276 by distance from the red, 38-frame decays, last chrome stilled ~f314), inversion 10.5–12 s (f315–350, held to f359), caption f330–352 while the swing continues. No cuts, one hoarded red, instrument frame preserved, pure function of frame throughout.

## What landed

- The final frame is the piece's best frame now, not its defect: dark wire, red sphere mid-swing left of centre, bone field, caption locked under it. The inversion spends the ground *and* re-inks the field.
- The longer field beat lets the detuned periods breathe in and out of unison — the pendulum-wave movement v1 cut short.
- Determinism and counter honesty carried over intact; `window.__timelines["cook-02"]` shim registered from the start (the [[cook-01-critique|cook-01 all-black lesson]]), first render was the real film, contact-sheeted before believing it.

## Honest remaining defects

- **Balls pass through each other.** No collision in the physics (true in v1 too): at frame 180 a small ball overlaps a large one at left and two chrome merge at right. In motion it reads as a crowd crossing; frozen, it reads as interpenetration. Fixing it means real pendulum collision response, which fights the pure-function-of-frame discipline — a round-3 question, not a silent patch.
- **Mid-inversion ghosts are visible as faint grey dots** on the grey ground around f330 (contact-sheet tile 12). They are dissolving, not bubbling, and are fully out by f350 — but for ~15 frames the bone world is not yet empty. Shortening the ghost fade relative to the ground lerp would clean it; it also risks a visible pop. Judgement call left on the record.
- **Chrome is still pearl-leaning at thumbnail scale.** Bigger balls helped; the gradient's highlight is large and the dark terminator thin. A tighter highlight / darker lower stop would metal it up, at some risk to the soft feed look alex liked.
- **Wire crossings** make X-patterns at frame left during the field beat. Sheet-7's wires rule diagonally in order; ours cross because anchors are near-evenly spaced while phases detune. It reads as line-work, mostly — occasionally as tangle.
- The dim HUD lines (`N 19 · ONE RED`, frame counter) go low-contrast grey on bone in the ending. Readable, deliberately quiet, but the weakest type in the piece.

## Verdict vs cook-01

Strictly better, and better in the exact places v1's critique named: the ending is fixed outright (wire visible, ghosts gone), the field fills its frame, the chrome survives downscaling, the best beat got its extra second. Nothing alex liked was traded away — same arc, same accent discipline, same instrument frame, same refusal to freeze for the caption. **Cook-02: pass. The remaining defects are taste-level (collisions, chrome gradient, ghost dissolve timing), not structural — round 3 only if alex wants one.**
