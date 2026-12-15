# Iris playback

Open the assembled HTML in a browser. Select a metal to keep the current pose while changing the finish. Drag the scale to stop on a frame. Full screen hides the controls. Move the pointer or tap to reveal the exit. Devices that block fullscreen still show the artwork across the browser window.

| Control | Action |
|---|---|
| Space | Toggle playback. On a focused button, activate that button. |
| Left or right | Step one frame. On a focused swatch, switch finishes. |
| Shift + left or right | Step one second while the timeline has focus. |
| 1, 2, 3 | Select Silver, Cobalt or Amber. |
| F / Escape | Toggle art view / leave art view. |

The display reads elapsed seconds to hundredths. The cycle contains 240 frames at 30 fps. Playback starts paused for reduced motion or when the URL specifies a frame. The artwork uses the same clock as the interactive controls.

## Capture

Append `?frame=90&material=1` to open Cobalt at 3 seconds. Add `&art=1` for a clean frame. Keep the pointer outside the canvas during art captures. Wait for `window.player` and call `window.player.seek(90, 1)` to synchronously paint a frame and pause. Frames are zero-based from 0 to 239. Material values are 0, 1 and 2 in display order. Read `window.player.state` for frame, material, art mode and playback status. Use `window.player.setArt(true)` for a full-viewport canvas without browser fullscreen.

To assemble from the shell, inline the licensed font CSS at `/* FONT */` and the renderer at `/* ENGINE */`. The renderer provides `window.drawIris(canvas, phase, material)`. Phase is the frame divided by 240. The canvas backing resolution follows the viewport at up to 2× device scale.
