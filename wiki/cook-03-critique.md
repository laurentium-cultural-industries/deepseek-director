# Cook-03 — critique: GATHERING vs the feed

The build: `.state/cook-03/` — deterministic HyperFrames composition, 360 frames / 12 s / 1920×1080, rendered locally (`renders/cook-03.mp4`, contact sheet `renders/cook-03-sheet.png`, frames 60/180/270/310/355 pulled full-size and inspected). Judged against the [[cook-01-feed-read|feed grammar]] and its own [[cook-03-direction]]: hoarded accent, instrument frame, transformation over cuts, dwell, type as event-state, gravity.

## What landed

- **The arc is legible without a word.** Empty bright sky → motes condense at the edges → stream in on curved paths → knot tightens inside the reticle → one orange drop → fall → empty bright sky. Zero cuts; one mechanism (aggregation) run start to finish — sheet-2's coherence, given the full frame and the full duration the foundry reel never gives it.
- **The telemetry is honest, and it carries the plot.** Every number is computed from the same closed forms that move the picture, verified against pulled frames: f180 CONDENSATE 151 (arrivals counted), f270 ALT 1 549 (1 576 − the 27 m gathering sag, exactly), f310 STAGE 02 / 09 with VEL 92.4 (= 0.55 · 20 · 30 · 0.28, the fall's true derivative), f355 VEL decayed to 0.0 with the drop gone. The counter draining 420 → 000 as the drop grows is the piece's best sentence: the number visibly becomes the object.
- **The accent is hoarded perfectly.** Orange exists in exactly one object in 360 frames. On the bright ground it lands harder than the pendulum's red on black — the drop at f270 is the loudest frame in the cook series relative to its size.
- **The bright-world inversion works.** Ink mono on cloud is not cook-01/02 re-skinned; it's Renau's posture, and it proves the grammar (instrument + one accent + dwell) survives inversion — which was the direction's stated experiment.
- **Dwell discipline held.** Three seconds of near-empty sky before anything gathers; the held breath f258–288 where only the wobble moves; the empty ending held to f359. The caption never freezes the piece — FALLING arrives while the drop is still slow, and the fall completes under it.
- **Determinism is total**, the `__timelines` shim was registered from the start (the [[cook-01-critique|cook-01 lesson]]), and the first render was the real film — contact-sheeted before believing it.

## What didn't

1. **The cloud has no body — the structural shortfall.** The six blurred masses render as a near-flat gradient with a soft blue wash in the lower left. Renau's still is 90% atmosphere with real cloud weight — bright tops, blue-grey bellies, weather you could fall through. Mine is atmosphere as wallpaper: the ground the whole piece stands on is underweight, and the fall's parallax (blobs scrolling at three depths) is too subtle to feel because there's so little texture to move. The piece reads "instrument in a void that happens to be bright" instead of "instrument in a cloud".
2. **The reticle's bottom tick strikes through the caption.** The bottom centre tick (y 666–682) shares the caption's centre column: it crosses the second L of FALLING (f310) and touches the N of GATHERING (f180). A 16 px line, colliding with the only other centred element, in every captioned frame.
3. **The seed dot prints on the drop.** The reticle group renders after the drop group, so the centre seed dot sits on the drop's face for the whole held breath (f258–290) — a small dark blemish at the drop's centre. Once the drop falls it reads correctly again (the reticle keeps the seed; frame 310 is genuinely nice). The drop should cover the dot while it hangs.
4. **The drop is a ball, not a drop.** At rest it's a glossy sphere — a handsome bead, but the surface-tension wobble is nearly invisible at full size (f270 reads still), and the teardrop form only appears via velocity stretch during the fall. A hanging drop should have a neck.
5. **ALT outruns the ruler.** The fall ends at ALT 1 272 but the ruler's scale floor is 1 300; the marker clamps at the base for the last ~10 frames. The instrument's own scale was sized wrong for its event.
6. **Minor: the fall's first ~15 frames are imperceptible.** True to `½at²` and VEL tells the story, but FALLING leads the visible motion by ~10 frames. A judgement call, left on the record.

## What round 2 changes

- **Give the cloud a body (the top fix).** Two blur layers at different scales (broad masses at stdDeviation 58, a nearer broken layer at ~26), darker blue-grey bellies (`#8fa9c4` at higher opacity), brighter tops, and 2–3 masses crossing the reticle's neighbourhood so the fall's parallax has texture to spend. Atmosphere is this piece's ground; it must be built like the pendulum's field was.
- **Drop the bottom reticle tick** (or move the caption to y 692). One line of code; deletes defect 2 outright.
- **Fade the seed dot out as the drop grows** past r ≈ 20, back in once the drop exits — the reticle keeps its seed only while the reticle is empty. (Defect 3.)
- **Author a teardrop path** for the drop (neck at top, swell at bottom) with the wobble applied to the neck; keep the circle's gradient. (Defect 4.)
- **Rescale the ruler** 1600 → 1200 so the marker never clamps inside the piece's own altitude range. (Defect 5.)

## Process note

420 SVG motes made the capture slow: 4 m 42 s for 12 s of film (cook-02's 57 nodes took 42 s). The composition is still fully deterministic and diff-able, but the next particle-heavy cook should budget render time accordingly — or move motes to a single canvas element, which would trade the fleet's inspectable-DOM habit for speed. Not done here; noted for the fleet.

## Verdict

A real piece, and the cook series' first aggregation: the pendulum subtracted a crowd to one survivor; this one gathers a cloud into one drop and lets gravity collect it. The grammar survived inversion to a bright world, the telemetry is the most honest in the series, and the accent discipline is exact. The cloud's faintness is the one structural miss — the event is right, the weather is thin. **Cook-03: pass, with the cloud on the record. Top round-2 fix: give the cloud a body.**
