# Tide

A folded sheet opens into a fan and curls into a crest. The near and far edges follow different phases. The motion stops for six frames as the strand lands beneath **04**. Switch studies with the arrow keys or the numbered controls.

From this folder run `python build.py` and open **Tide.html**. The file includes the fonts and licences from [Trace](../trace). It opens the fourth study. Use `?record=0&frame=120` to inspect Phase, or `window.trace.seek(90,3)` to check the Tide landing. The four indices are 0–3 at 30 fps.

Run `python verify.py` with Python Playwright and Chromium installed. Set `CHROME` to the browser executable if necessary. The script checks the default study, wrapping navigation, URL parameters, phone controls and source PNG equality across frames 90–95. Its screenshots and JSON report stay local.

## Production note

The live DeepSeek session stalled without editing the study. The supervisory team built this version separately and reviewed it on desktop and mobile. The session remained failed. See [the validation log](../../VALIDATION.md).
