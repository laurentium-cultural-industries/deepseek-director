# Review a motion cut

Start with advice. Use a fresh output directory each time.

```sh
python -B proof.py cut.mp4 --preset free --out review-01 --continuity
```

1. Play the cut at normal speed. Scrub the transitions identified in `proof.json` under `continuity`. Frame numbers start at zero and include both ends. Use `frames.tsv` for exact presentation times.
2. Open `seam.png`. It places the final two frames beside the first two. Check timing, position, direction, easing and any playback controls that reset. A hard cut back to the beginning is often appropriate for a title or product reveal.
3. If present, open `continuity.png`. It shows the edges of the two longest exact holds and two longest quiet intervals with available neighboring frames. Compare deliberate pauses to the shot plan. The report counts all intervals and lists the eight longest per category.

## Require a loop or limit holds

For an animated loop, test the seam. Here the delivery contract also allows no more than two identical frames in succession.

```sh
python -B proof.py iris.mp4 --preset free --out review-loop --loop --max-hold-frames 2
```

For a film with a planned end card, allow its inclusive frame range. Repeat `--allow-hold` for up to 16 ranges. Each range must refer to at least two existing frames.

```sh
python -B proof.py film.mp4 --preset free --out review-film --max-hold-frames 3 --allow-hold 180-239
```

Any of these flags enables the measurements. Without them the ordinary proof workflow is unchanged. A failed gate returns exit code 1 and records the reason under `failures`. A successful technical check still requires human review.

| Signal | Interpretation |
|---|---|
| `exact_holds` | Consecutive frames with identical decoded frame hashes. A run of two counts as two frames. Only `--max-hold-frames N` limits these runs. Planned ranges exempt transitions strictly within the hold, keeping its entry and exit visible. The One Turn preset exempts frames 2640–2699 and independently requires its existing 60-frame hold. |
| `near_static` | At least six frames with average RGB changes of at most 0.25 per step, excluding fully identical runs and planned holds. Advisory only. This can be slow movement, a text reveal, compression noise or an unintended freeze. |
| `seam` | Compares the last frame to the first. The jump is flagged when the average change exceeds the larger of 1 and four times the median local change across up to eight adjacent transitions per end. The `--loop` gate rejects this jump, clips shorter than three frames and clips with only one unique decoded frame. |

Each change is the mean absolute difference over all RGB channels on a scale of 0–255. FFmpeg area-scales every frame to 64 × 36 for this comparison. Allow temporary disk space of 6,912 bytes per frame. The exact hold test uses the original decoded hashes at full resolution. The seam and quiet thresholds are review heuristics. Small local changes, changes of velocity, a duplicated endpoint, uneven playback and audio discontinuities may slip through. Review the full-resolution film with sound.
