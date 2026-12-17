# Reverse: si-ident (the flagship calibration)

Original: `~/workspace/si-ident-renders/si-ident.mp4` — 12 s, 1920×1080, 30 fps, 360 frames. Rebuild lives in `.state/reverse-flagship/native/rebuild/`.

**Verdict: PASS** — official frame diff over all 360 frames: SSIM mean 0.9996, p05 0.9993, worst-cell p05 0.9946; cuts matched; durations exact.

The interesting story is the [[font-aliasing-finding]]: the first rebuild passed the thresholds (0.9913) while being visibly wrong — wrong typeface, wrong ink. Thresholds passing is not identity.

Status: delivery (REVERSE.md + result.md) completed Muse-side 2026-12-16 after the DeepSeek session froze on an empty balance; supervisor gate + acceptance follow. Next: the [[contact-sheet-feed|hard slate]].
