# Screening room

The front page of laurentium-director.vercel.app. It plays Folio, Iris and Unison frame by frame, with a film-strip scrubber, frame stepping and a hard cut from each film's last frame to the next.

Every frame on the page comes from FFrames. `cutter/` is a small FFrames 1.4.4 crate that draws each master full-bleed and writes the H.264 web copy, the 12-frame strip and the poster:

```
cd cutter && mkdir -p media   # put folio.mp4, iris.mp4 and unison.mp4 here
FFMPEG_FORCE_BUILD=1 cargo build --release   # builds FFmpeg against the local libx264
FILM=iris ../../../target/release/screening-cutter render -o out/iris.mp4
FILM=iris ... strip -n 12 --columns 12 --width 200
FILM=iris ... frame 50% -o out/poster-iris
```

`FFMPEG_FORCE_BUILD=1` matters: the prebuilt FFmpeg that ffmpeg-sys-fframes downloads expects x264 ABI 163 and fails to link against newer system x264.

`Screening.template.html` holds the page; `studies/loom/Screening.html` is the template with the film list filled in, and `studies/loom/build.cjs` publishes it as `index.html`, with the Loom tool at `/tools`.
