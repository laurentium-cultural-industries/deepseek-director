# Unison

One red pendulum leads 28 polished steel ones. Look along their common axis at 20 seconds and the row becomes a single dot. The lettering arrives around it. In the score a five-note chord resolves at the same instant.

[Watch the revised film](Unison-Preview.mp4) · [Compare the marked frames](Unison-Review.html) · [Read the original notes](notes.json)

The 720p viewing copy runs 24 seconds at 30 fps. The review refers to the 1080p masters. The smaller file has its own fingerprint and cannot stand in for the original during an import.

## Rebuild

Use Linux or WSL with GCC, OpenMP, Git, FFmpeg with libx264 and AAC, ffprobe, and Python 3.12. The build uses the two licensed Geist weights in fonts. Run these commands from this folder in a fresh copy.

```sh
python -m pip install -r requirements.txt
python -B rebuild.py both --proof
```

Choose `score`, `cards`, `wide` or `phone` for a single step or cut. Originals are 30 fps and use one temporal sample. Set SAMPLES=2 to try a wider shutter. Outputs go into out. Timing is fixed. Encoder, compiler and font library versions can change the resulting bytes.

| Source | What to change |
| --- | --- |
| film/kinetic.cpp | swing sets the periods and amplitude. camera defines ten shots, with distinct framing in portrait. Scene handles the wires, bob intersections, depth and reflections. |
| audio/score.py | The crossings, tempo accents, chord sequence, bell partials, stereo positions and room response. No sampled music. |
| master.py | The red sphere lands over the i, the title and publisher arrive, and the master encodes. |
| boards/plates.py | Chooses from the cue map and extracts frames from the encoded landscape cut. |
| evidence | Trial, retrieval comparisons, MCP session summary and delivery measurements. |

The model of the swing uses sinusoidal angular motion on fixed-length arcs. Each pendulum adds 0.025 Hz to its predecessor, starting at 0.5 Hz. The camera edit includes slow-motion inserts. Musical cues follow the underlying 20-second clock. They are not a beat-by-beat transcript of every retimed shot. At frame 600, sample 960,000, both clocks meet. The remaining four seconds give the chord and title space.

## What the run taught Director

The shipped Folio selector could request more distinct placements than the available frame numbers. Its duplicate input stalled a 250 ms bounded test. The repaired selector collapses duplicate positions and repeatedly splits the largest remaining gap. It matched 303 earlier examples and 3,006 additional comparisons with a separate exhaustive selector. A 120,000-entry case yielded 2,400 unique frames.

Director staged the repair as a rule with an exception. The score received that trial explicitly. Its 1,015 crossings landed on 488 unique video frames. It selected 48 accents, preserved all 29 identities at the common crossing and played five notes there. A separate contact sheet job automatically received the approved pair in 380 bytes. It selected 11 cue frames plus the final title. An editorial correction clarified the time units.

The routing exercise in evidence contains six related prompts and 21 negative controls including three prompts for another lane. The original matcher added the lesson to 12 unrelated prompts. The edited matcher requires at least two shared terms for rules with eight or more subject terms. All six related prompts matched and none of the controls did. The prompts were selected during development. This test measures the retrieval decision, not artistic quality or the superiority of any model.

Codex performed the worker and supervisor roles in this run. The MCP server carried the work, and the local supervisor ran the compiler, renderer, audio tools, gates and reviews. No other provider was invoked. Each role has a separate record. Review was by the same agent. The example timing lesson is available through the optional --with-unison setup switch.

## Compare the revision

Download [Unison-Review.html](Unison-Review.html) and open it in your browser. At frame 621 the new title finishes appearing when the dot lands. At 719 the publisher credit is larger. Frame 120 is a check on the unchanged opening. The viewer stores six JPEGs and the [three original notes](notes.json). The correction is bound to the original film.

The two 24-second landscape exports share 720 timestamps, the first 540 decoded frames and the entire AAC stream. The second cut starts its new encode at the last keyframe before the title. To rebuild both versions, make the wide cut first and then run python -B revision.py in this directory. A fresh encode will usually have new file hashes. Create new notes for those exports.

The earlier MCP run in evidence used a development worker. Use the current [worker instructions](../../AGENT-TOOLS.md) for new jobs.
