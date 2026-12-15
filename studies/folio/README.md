# Folio

A 24-second identity film for Laurentium Cultural Industries. Listen for the page turns that grow into the pulse of the score. Watch the red I in FOLIO as it becomes the travelling stripe and resolves into the mark.

[Watch the Windows master](https://github.com/laurentium-cultural-industries/deepseek-director/releases/download/v3.2.0/Folio.mp4) · [Open the offline review after downloading](https://github.com/laurentium-cultural-industries/deepseek-director/releases/download/v3.2.0/Folio-Review.html) · [Get the production files](https://github.com/laurentium-cultural-industries/deepseek-director/releases/download/v3.2.0/Folio-Source.zip)

## What ran on 15 December 2026

Director prepared two independent [handoffs](../../HANDOFF.md) with a shared cue sheet. The supervisor assigned two Codex agents, reviewed the boards, supplied Geist under its [included licence](fonts/OFL.txt), directed the revision and mastered the soundtrack against the picture. The film and score use original procedural work. The three-blade mark is a study for this film.

| Assignment | Output |
|---|---|
| codex-director · [picture brief](video-brief.md) | [film/folio.py](film/folio.py), a custom C++ paper renderer, typography, lighting, edit and render launcher |
| codex-composer · [music brief](audio-brief.md) | [audio/score.py](audio/score.py), a 120 BPM stereo score named Crease with generated paper sounds, glass, bass and bowed timbres |
| Supervisor | [gate.py](gate.py), [master.py](master.py), [desktop.py](desktop.py), independent review and release |

The first board cropped the sculpture through most of its turn. A 283-byte correction requested a wider shot on frames 395–455, the travelling orange stripe and three blades at the end. See [steer.md](steer.md). Both jobs started with zero bytes of automatic memory. The agents worked in separate Git worktrees. No DeepSeek token counts apply to these assignments.

| Time | Picture and sound |
|---|---|
| 0–4 s | Type printed across a curling sheet, with the four-note motif on top |
| 4–8 s | The cover separates into a fan of 50 leaves |
| 8–12 s | A red band travels through a white wave |
| 12–16 s | The camera moves back to show the turbine as the strings widen |
| 16–20 s | Accelerating macro cuts land on the mark |
| 20–24 s | The final chord decays during a planned reading hold |

## Rebuild from this folder

Use Python 3.10+, Pillow with FreeType, NumPy, SciPy, a C++17 compiler with OpenMP, FFmpeg with libx264 and AAC, and ffprobe on PATH. Use a fresh working copy. The picture and score scripts write into outputs. They can replace earlier intermediate files. The master step refuses to overwrite an existing movie.

```sh
python -B audio/score.py
python -B film/folio.py --boards
python -B film/folio.py --aa 2
python -B master.py
```

On Windows use `python -B desktop.py` in place of the two film commands. It runs GCC and the renderer in WSL and pipes the picture to Windows FFmpeg. The Windows launcher expects WSL drive mounts under /mnt. Keep source, output, fonts and audio directories together. A lighter Linux export can use --aa 1. The Windows render samples each axis twice. Compiler, font rasterizer, sampling and encoder differences affect image hashes.

Run these from a Director checkout to inspect a fresh master. The complete film ends on its signature. A large end-to-start change is intended. A loop gate would be inappropriate.

```sh
python -B ../../proof.py outputs/Folio.mp4 --preset free --max-hold-frames 4 --allow-hold 600-719 --out outputs/review
python -B ../../screening.py outputs/Folio.mp4 --proof outputs/review/proof.json --out outputs/Folio-Review.html
```

## Release receipt

The Windows master contains 720 frames at 1920 × 1080, 30 fps, H.264 with stereo 48 kHz AAC. The measured mix is −14.01 LUFS integrated, −3.47 dBTP. The full decode found no disallowed holds longer than four frames. The review page embeds 358 silent preview frames. Play the MP4 for timing, detail and audio.

SHA-256 of the Windows MP4 is `5068927eade761cbc3a55e96a669b879dc4467592334896144815d8d39d680d0`. The two renders share the same 24-bit PCM score, SHA-256 `c559e044afc8b2af0f1909cf1946372385642bf8afb81fb1605f58671daebced`.
