# Self Portrait

A twelve-second film about the machine that renders it, made on 15 December 2026 as the first job on a
freshly wired workstation. The composition is one HTML file with a canvas and a paused GSAP timeline. The
draw pass reads a single number, the current time, so a frame depends on nothing but that number.

## What the film says

It opens on the two-line title and a rule that draws itself, counts the three numbers that describe this
installation, states the working method in three lines, holds a lockup with the delivered raster, and
collapses to one accent bar and a credit. The numbers are the live ones: 34 MCP tools on the OpenMotion
server, 291 templates in its repository catalog, and 168 tests in the supervisor suite.

## Run it

The composition is `SelfPortrait.html`, byte-identical to `index.html` at version 4
(`sha256 49ab3ea91608fe76ed1cb3b3ad6a214d1cfdae9f3b4cb7a5df1badc3f3506972`). The rendered project lives in
the OpenMotion data directory as project `1b8cf217-7fa6-43ae-b52c-448b892d793b`, version 4. Export it
through the local engine, or open the review page beside the film.

`assets/gsap.min.js` (GSAP 3.15.0, `sha256 92bb9a96476f983d212a2bc4f54c889039c1696dd4461d40a736860938570fbb`,
72,927 bytes — the build the render stack shipped beside the project) and its `assets/GSAP-LICENSE.txt`
are vendored in this folder, so the composition opens and seeks from the committed tree alone and no
build or network step is needed. The file is loaded by path, not inlined, so the composition hash above
is unchanged.

```sh
python3 -B creative_mcp.py doctor
# openmotion_export_request on the project above, then compare against the receipt
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames \
  -of default=nk=1:nw=1 "Self Portrait.mp4"
```

## Evidence

`SelfPortrait-Review.html` carries the contact sheet and one still per beat. `receipt.json` records the
project, version, export job, raster, hash and the determinism check.

Two exports of version 4 produced identical bytes: `sha256 51db82d8cba907c91c4a924f0c367296de9a90303f75a1d3cc4b6647ba812df8`,
and a frame-by-frame md5 comparison agreed on all 360 frames. That is a property of the composition, not
of the encoder: the timeline is paused and seeked, and nothing animates outside it.

The first export was rejected. A 150 px title ran past the right edge, and the counters carried zero
padding that read as broken. The rebuild measures each string before drawing, fits it to the column and
reveals it with a clip wipe. The second export was refused for a different reason: the film counted 142
tests, and by the time it was ready to ship the suite ran 168. A film that narrates its own workstation
cannot quote a stale measurement, so the composition was re-measured and rendered again. The film
committed here is version 4.

The film file itself is not committed. `*.mp4` stays out of the repository, as in the other studies.
