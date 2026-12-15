//! Looping alignment exercise. Edit the phase law or geometry and inspect the timing.
use fframes::{AudioMap, Duration, FFramesContext, Frame, RenderOptions, Svgr, Video};
use std::f32::consts::TAU;

struct Phase;
impl Video for Phase {
    const FPS: usize = 30;
    const WIDTH: usize = 1280;
    const HEIGHT: usize = 720;
    fn duration(&self) -> Duration<'_> { Duration::Seconds(4.0) }
    fn audio(&self) -> AudioMap<'_> { AudioMap::none() }
    fn render_frame(&self, frame: Frame, _: &FFramesContext) -> Svgr<'_> {
        let p = TAU * frame.index as f32 / 120.;
        let x = 640. + 238. * p.cos();
        let y = 360. + 238. * p.sin();
        let phase = p + 0.84 * (p * 2.).sin();
        let a = 640. + 185. * phase.cos();
        let b = 360. + 185. * phase.sin();
        fframes::svgr!(
            <svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
              <rect width="1280" height="720" fill="#090b0c" />
              <circle cx="640" cy="360" r="238" fill="none" stroke="#636c74" stroke-width="1.5"/>
              <circle cx="640" cy="360" r="185" fill="none" stroke="#41464c" stroke-width="1.5"/>
              <line fill="none" x1="116" y1="360" x2="1164" y2="360" stroke="#43484e"/>
              <line fill="none" x1="640" y1="66" x2="640" y2="654" stroke="#43484e"/>
              <line fill="none" x1={x} y1={y} x2={a} y2={b} stroke="#ff5526" stroke-width="4"/>
              <line fill="none" x1={x} y1={y} x2={x} y2="360" stroke="#b7c0c6" />
              <line fill="none" x1={a} y1={b} x2="640" y2={b} stroke="#f85329" />
              <circle cx={x} cy={y} r="12" fill="#ffffff"/>
              <circle cx={a} cy={b} r="17" fill="#ff5526"/>
              <circle cx="640" cy="360" r="4" fill="#ffffff"/>
              <rect x={x - 3.} y="351" width="6" height="18" fill="#ffffff"/>
              <rect x="630" y={b - 3.} width="20" height="6" fill="#ff5526"/>
            </svg>
        )
    }
}
fn main() -> std::process::ExitCode {
    fframes::cli::new(&Phase, RenderOptions {
        video_encoder_options: fframes::EncoderOptions {
            preferred_encoder: Some("libx264"),
            ..Default::default()
        },
        ..Default::default()
    }).run()
}

