# One continuous trace

Download **Trace.html** from the [private release](https://github.com/laurentium-cultural-industries/deepseek-director/releases/latest), or run `python build.py` in this folder and open **Trace.html** in a current browser. The file contains the art, controls, typefaces and font licences. It works offline. No build step or model key is required.

A bright strand leaves the turning form and docks under the active study number. The ring and the strand stop together. The same underline stays at the same coordinates when the physical controls appear. Choose 01, 02 or 03 to turn Phase into Fold or Drift. Replay restarts the film with the current study selected. The arrow keys move between studies. Space toggles playback outside a focused button. The site starts in a still state when reduced motion is enabled.

## Source

- `trace.js` projects three parametric surfaces into a field of luminous contours on Canvas 2D. Each shot and the live hero call the same deterministic sampler.
- `shell.html` contains the responsive layout, wordmark, controls and dialog. `type.css` contains Geist and Geist Mono from the Laurentium Director bundle, together with their SIL Open Font Licenses.
- `python build.py` rebuilds the single-file edition.

## Frame contract

Navigate to `Trace.html?frame=0&record=0` and wait for `window.trace`. Call `window.trace.seek(frame, recordIndex)` synchronously. Record indices are zero-based. The returned object gives the frame, study, time, line endpoints, anchor and hold status in CSS pixels. The film spans frames 0 through 149 at 30 fps. The interactive page continues beyond that range.

| Frames | Picture |
| --- | --- |
| 0–33 | Move out of a close view of the light field. |
| 34–89 | A strand draws the path from the contour to the first selected number. |
| 90–95 | Six identical source images. The strand spans the selected number's tap target. |
| 96–119 | The field starts moving again. The header and playback controls appear. |
| 120 onward | The interactive study runs on the same canvas. A full cycle takes 360 frames. |

## Reproduce

For a full PNG render use Python 3.10+, Playwright for Python, Chromium and FFmpeg with ffprobe and libx264. Supply a Chromium path via `CHROME` or `--chrome` if needed. For mobile use `--width 390 --height 844`. Choose a fresh destination.

```sh
python check_trace.py
python phone.py
python render.py film.mp4
```

The phone check produces a three-frame contact sheet at 390 × 844 for the approach, contact and release. The alternate export uses Node.js, Playwright for Node and FFmpeg. It captures Chromium JPEG frames at quality 95 and separately captures lossless PNGs at the same timeline positions for frames 89–96.

```sh
node fast.cjs film.mp4
```

Each path produces a JSON receipt next to the MP4. The SHA-256 hashes compare source PNG pixels and encoding in one Chromium run. Frames 90–95 must match and both neighbors must differ. The H.264 file is lossy. Bit-exact source equality is checked before encoding. The film is intentionally silent.

From this directory, run `python ../../proof.py film.mp4 --preset free --out NEW_FOLDER` to decode the file, inspect frame timestamps and obtain the overview. The responsive checks exercise keyboard navigation, dialog closure, reduced motion, touch targets, font size and baseline at 320 × 568, 390 × 844, 568 × 320 and 1280 × 720.
