# Cook-01 — direction cards

Three directions synthesised from the [[cook-01-feed-read|feed read]] and the [[taste-profile]]. Each is a short motion piece buildable as a deterministic HyperFrames composition (pure function of frame, the house `seek(f)` pattern from [[reverse-si-ident|si-ident]]).

---

## Card A — ONE STILL SWINGING

**Idea**: a field of chrome pendulums stills itself, one by one, until the single red pendulum is the only thing left moving — then the world inverts to white around it.

- **Descends from**: sheet-7 (pendulum field, black/chrome/one red, white ending) × si-ident (dwell, arithmetic as event, discipline) × still-renau-cloud (instrument frame, telemetry as framing).
- **Format**: 12 s, 360 frames, 30 fps, 1920×1080 (landscape adaptation of a vertical original).
- **Motion structure**:
  - `0.0–2.0 s` — black. Pendulums fade in staggered across the field; HUD types in at the edges. Nothing has swung yet that you can measure.
  - `2.0–7.0 s` — the full field swings: 27 pendulums, near-equal periods slightly detuned, so the field breathes in and out of unison (a pendulum wave). HUD counter counts the red one's swings.
  - `7.0–10.0 s` — the stilling: chrome amplitudes decay one by one (staggered, edges first), chrome fades toward ghost. The red keeps its full swing. The counter stops being about the field and becomes about the survivor: `STILL MOVING 27 → 1`.
  - `10.0–12.0 s` — ground crossfades black → bone. Only the red pendulum, still swinging, on white. Caption locks: `ONE STILL SWINGING`. Held to the last frame — the swing never stops for the caption.
- **Type**: instrument register only — letterspaced mono-style micro-type at the edges (ALT-style telemetry: `N 27 · ONE RED`, swing counter, frame counter), one bone/black caption at the end. No wordmark; the object is the name.
- **Palette**: black, chrome silver, bone — and exactly one red (#c8102e, the house red). The inversion spends the *ground*, not a new colour.

## Card B — THE PROOF

**Idea**: an orbital instrument assembles a proof around an absence — annotations accumulate step by step until the rings converge into a single glowing ring and one word.

- **Descends from**: sheet-1 (KRONOS-5: orbital rings, annotation-as-proof, viewer chrome) × si-ident (the climbing counter as the only event).
- **Format**: 12 s, 360 frames, 1920×1080.
- **Motion structure**:
  - `0–3 s` — concentric wireframe rings fade in one by one, counter-rotating; a counter climbs in the corner.
  - `3–8 s` — annotations land one per beat at the ring's edge (`−z = +0.68`, `gcd(2, 3) = 1`, `(2, 3)`) — each arrival nudges the rings' precession, as if the proof is tightening the instrument.
  - `8–10 s` — the rings converge/coalesce into one bright cyan ring; the counter reaches its final value and stops.
  - `10–12 s` — the ring holds, breathing once; one word locks beneath it: `PROVEN.` — or the house word. Dwell out.
- **Type**: KRONOS's two registers — tiny mono annotations, one huge grotesk word at the end.
- **Palette**: near-black blue, silver wire, one cyan.

## Card C — STROKE ORDER

**Idea**: a single hanzi draws itself stroke by stroke; every landed stroke sheds a slow drift of particles that circle like koi before settling — calligraphy as a body of water.

- **Descends from**: sheet-2 (hanzi stroke-order study, per-stroke metadata) × sheet-8 (koi: organic drift, secondary motion, warm-in-cold) × si-ident (one mechanism, held).
- **Format**: 10 s, 300 frames, 1920×1080.
- **Motion structure**:
  - `0–1 s` — black-teal dark; a faint grid ghost (the calligrapher's box) fades in.
  - `1–7 s` — strokes draw in true stroke order, one at a time; per-stroke metadata ticks in the margin (`stroke 3 / 14`). Each completed stroke exhales a few particles that orbit slowly and fade.
  - `7–9 s` — the character complete; the particle drift settles into a slow mutual orbit around it, koi-like.
  - `9–10 s` — caption: `STROKE ORDER IS CHOREOGRAPHY`. Hold.
- **Type**: the hanzi *is* the type; margin metadata in the instrument register; one caption line.
- **Palette**: deep teal-black water, cyan strokes, amber particles (the koi's warmth spent once).

---

## The pick: **Card A — ONE STILL SWINGING**

Why A:

1. **It synthesises rather than quotes.** B stays dangerously close to KRONOS cosplay — rings + annotations + cyan is one specific piece's costume. A takes sheet-7's *narrative* (one red among chrome, found by subtraction), si-ident's *discipline* (dwell, arithmetic as event), and Renau's *frame* (telemetry) — three sheets, three different layers, no costume.
2. **The arc is real.** Population → unison → decay → survivor → inversion. It has a plot the viewer can feel without a word of exposition, and the ending (white ground, red still moving) is the feed's own boldest moment, earned rather than copied.
3. **It is honestly buildable, deterministically.** A pendulum is a sine of the frame number with per-ball phase, period and an amplitude envelope — pure functions, exactly the house `seek(f)` pattern, zero simulation risk, frame-exact rendering. C's stroke order needs true glyph stroke-path data I don't have on disk (faking 算's strokes would be a lie in the piece's own subject), and its particle drift fights determinism. A risks nothing it can't prove.
4. **It spends the grammar, all of it.** Hoarded accent (one red), instrument frame (HUD), transformation over cuts (the stilling), dwell (the held ending), gravity as the verb (the whole piece *is* gravity).

Build log + critique: [[cook-01-critique]].
