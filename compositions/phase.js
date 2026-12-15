// One deterministic projection shared by both renderers. No wall clock or random state.
globalThis.phasePortrait = function phasePortrait(t) {
  const tau = Math.PI * 2, angle = t * tau, {sin,cos} = Math;
  const pitch = 0.56 + 0.32 * sin(angle), roll = -.55 + .23 * sin(angle * 2);
  const strands = [];
  for (let k = 0; k < 76; k++) {
    const u = tau * k / 76, r = 63 + 19 * cos(3*u-angle);
    const path = [];
    for (let j = 0; j <= 48; j++) {
      const v = j * tau / 48, a = (159 + r*cos(v)), x = a*cos(u), y = a*sin(u),
        z = r*sin(v) + 34*sin(3*u-angle), yy = y*sin(pitch) + z*cos(pitch),
        depth = y*cos(pitch) - z*sin(pitch), f = 930/(930-depth);
      path.push((j?'L':'M')+(625+(x*cos(roll)-yy*sin(roll))*f).toFixed(2)+' '+
                (265+(x*sin(roll)+yy*cos(roll))*f).toFixed(2));
    }
    const active = Math.round(t*76)%76 === k;
    strands.push({z:sin(u),s:'<path d="'+path.join('')+'Z" stroke="'+
      (active?'#ff7439':'#b1c3d6')+'" opacity="'+(active?1:.53+.38*sin(u))+'" stroke-width="'+(active?3:1.2)+'"/>'});
  }
  let ticks='';
  for(let i=0;i<73;i++) ticks+='<path d="M'+(48+i*12)+' 488v-'+(i%6?4:10)+'" stroke="#b1c3d6" opacity=".72"/>';
  return '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540" viewBox="0 0 960 540" style="display:block;background:#0b0d10;font-family:Geist,sans-serif"><g fill="none">'+
    strands.sort((a,b)=>a.z-b.z).map(x=>x.s).join('')+ticks+
    '<path d="M48 466h864" stroke="#b1c3d6" opacity=".3"/><circle cx="'+(480-432*cos(angle))+'" cy="466" r="5" fill="#ff7439"/></g>'+
    '<g fill="#f3f6fb"><text x="48" y="60" font-size="14" letter-spacing="3" font-weight="560">LAURENTIUM</text>'+
    '<text x="42" y="285" font-size="110" letter-spacing="-7" font-weight="550">Phase</text>'+
    '<text x="48" y="321" font-size="15" fill="#b1c3d6" letter-spacing="2">MOTION STUDY / 01</text>'+
    '<text x="48" y="432" font-size="22" font-weight="550" fill="#ff7439">'+String(Math.floor(t*360)).padStart(3,'0')+'°</text></g></svg>';
};
