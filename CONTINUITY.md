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
| `pops` | Only with `--max-pop RATIO`. Fails a 4-frame burst of change of at least 6 that exceeds RATIO times the median change of the 10 transitions on each side, skipping 2 next to the burst, with that median floored at 0.2. 20 caught a room that popped then held. A planned hard cut inside one clip also trips it. |
| `seam` | Compares the last frame to the first. The jump is flagged when the average change exceeds the larger of 1 and four times the median local change across up to eight adjacent transitions per end. The `--loop` gate rejects this jump, clips shorter than three frames and clips with only one unique decoded frame. |

Each change is the mean absolute difference over all RGB channels on a scale of 0–255. FFmpeg area-scales every frame to 64 × 36 for this comparison. Allow temporary disk space of 6,912 bytes per frame. The exact hold test uses the original decoded hashes at full resolution. The seam and quiet thresholds are review heuristics. Small local changes, changes of velocity, a duplicated endpoint, uneven playback and audio discontinuities may slip through. Review the full-resolution film with sound.

## Make notes in the browser

```sh
python -B screening.py cut.mp4 --proof review-01/proof.json --out cut-review.html
```

Open the HTML locally. Use Space, arrow keys, the scrubber or thumbnails. **Compare seam** wipes between the final and first previews. Drag horizontally or focus the divider and use the arrow keys. Double-click to centre it. Choose **Back to cut** to add a note. Up to eight notes fit within a shared 1,024-byte correction. Add each note before moving on. Save before closing. No network or model is required.

All frames are included for cuts of at most 360 frames. Longer cuts use up to 360 sampled frames, retaining the seam and edges of the reported long holds. The player uses downscaled JPEGs, source frame numbers and presentation times. It omits sound. The proof and original movie remain authoritative.

**Save notes for agent** downloads a JSON file. Read the actual correction before sharing, especially if someone else made the notes. Substitute your downloaded filename below. The first command only previews it. Pick either steer for a live assignment or resume after delivery. Resume may use the original model account.

```sh
python -B screening.py cut.mp4 --notes notes.json
python -B director.py steer JOB --notes notes.json cut.mp4
python -B director.py resume JOB --notes notes.json cut.mp4
```

The importer checks the source hash and frame count and rejects repeated or out-of-range frames. You choose the job. The hash binds the film to the notes, not the film to a particular agent. The correction consists of the short hash, frame numbers and your text. Handoff workers still need their host to tell them to check STEER.md.
