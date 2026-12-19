//! Screening-room viewing copies. Each film is re-rendered frame for frame through FFrames:
//! the source frame is drawn full-bleed at the web size, with its own sound. No frame is added,
//! dropped or retimed, so a frame number on the site is a frame number of the master.
use fframes::{AudioMap, AudioTimestamp::*, AudioTrack, Clip, Duration, FFramesContext, Frame,
              MediaDirectory, RenderOptions, Svgr, Video};

macro_rules! film {
    ($name:ident, $file:literal, $w:literal, $h:literal, $secs:literal, $sound:expr) => {
        struct $name { clip: Clip<'static> }
        impl Video for $name {
            const FPS: usize = 30;
            const WIDTH: usize = $w;
            const HEIGHT: usize = $h;
            fn duration(&self) -> Duration<'_> { Duration::Seconds($secs) }
            fn audio(&self) -> AudioMap<'_> {
                if $sound { AudioMap::from([AudioTrack::new($file, Second(0.)..Eof)]) } else { AudioMap::none() }
            }
            fn render_frame<'a>(&'a self, frame: Frame, ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
                let Some(image) = self.clip.image(&frame, ctx) else { return Svgr::empty() };
                fframes::svgr!(
                    <svg xmlns="http://www.w3.org/2000/svg" width={$w} height={$h} viewBox={format!("0 0 {} {}", $w, $h)}>
                      <image href={image.href()} x="0" y="0" width={$w} height={$h} preserveAspectRatio="xMidYMid slice"/>
                    </svg>
                )
            }
        }
    };
}
film!(Folio, "folio.mp4", 1280, 720, 24.0, true);
film!(Iris, "iris.mp4", 1280, 800, 8.0, false);
film!(Unison, "unison.mp4", 1280, 720, 24.0, true);

fn run<V: Video + Send + Sync>(video: &V) -> std::process::ExitCode {
    let dir = MediaDirectory::read_folder("media").expect("media folder");
    let media = dir.process_media_source().expect("media");
    let options = RenderOptions {
        media: Some(Box::leak(Box::new(media))),
        video_encoder_options: fframes::EncoderOptions { preferred_encoder: Some("libx264"), ..Default::default() },
        ..Default::default()
    };
    fframes::cli::new(video, options).run()
}

fn main() -> std::process::ExitCode {
    match std::env::var("FILM").as_deref() {
        Ok("folio") => run(&Folio { clip: Clip::new("folio.mp4", 0.0..) }),
        Ok("iris") => run(&Iris { clip: Clip::new("iris.mp4", 0.0..) }),
        Ok("unison") => run(&Unison { clip: Clip::new("unison.mp4", 0.0..) }),
        _ => { eprintln!("Set FILM=folio|iris|unison"); std::process::ExitCode::from(2) }
    }
}
