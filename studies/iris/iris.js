// Laurentium "Iris" — 64 polished titanium ribbon blades around a living aperture.
// blade(a,u,t) -> [x,y,z] world-space centreline. Camera on +z looking toward origin.
// a = base azimuth (rad), u = 0 inner lip .. 1 outer rim, t = 0..1 over the seamless 8 s loop.
// Choreography: closed spiral bud (t=0) -> wide optical bloom (t~0.45) -> tight grip/tension
// (t~0.585) -> rebound bloom (t~0.69) -> smooth return. All phases are integer multiples of a
// and 2*pi*t, so position and velocity are exactly periodic in both a and t.
function blade(a, u, t) {
  const p = 2 * Math.PI * t;
  const o = 0.5 - 0.5 * Math.cos(p);                    // bloom envelope (0 closed, 1 at t=0.5)
  const G = Math.exp(-8 * (1 - Math.cos(p - 3.676)));   // grip / tension pulse near t=0.585
  const R = Math.exp(-14 * (1 - Math.cos(p - 4.335)));  // rebound swell near t=0.690
  const q = o - 0.38 * G + 0.10 * R;                    // aperture openness
  const sw = 0.20 * o + 0.10 * G;                       // shared wind-up of the whole ring
  // Lip (8-petal iris) and rim (6-petal bloom) radii: aperture ~0.16..0.55, silhouette ~0.86..1.04
  const rIn = 0.16 + q * (0.385 + 0.02 * Math.cos(8 * a + 2 * sw));
  const rOut = 0.86 + o * (0.156 + 0.026 * Math.cos(6 * a - p + 0.5)) + 0.012 * R - 0.018 * G;
  const rho = u + 0.28 * u * (1 - u);                   // monotone radial ramp, rho(0)=0, rho(1)=1
  const r = rIn + (rOut - rIn) * rho;                   // dr/du = (rOut-rIn)(1.28-0.56u) > 0
  // Azimuth: ring wind-up + nautilus twist (tight closed/gripping, relaxed in bloom) + 3-fold ripple
  const twist = 1.10 - 0.62 * o + 0.42 * G - 0.10 * R;
  const th = a + sw + twist * u + 0.09 * o * Math.sin(3 * a - p + 2.2) * u;
  // Depth: cupped rim lift + rolling 3-fold wave + gentle 2-fold warp (all |z| < 0.50)
  const z = u * u * (0.04 + 0.06 * o + 0.16 * G + 0.02 * R + 0.20 * o * Math.sin(3 * a - p + 0.8))
          + 0.05 * u * Math.sin(2 * a + p);
  return [r * Math.cos(th), r * Math.sin(th), z];
}
