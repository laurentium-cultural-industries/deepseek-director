// Software path for browsers with no WebGL. The same blade() drives both meshes.
// A single offscreen depth buffer handles self-intersection and occlusion.
function drawIrisCPU(canvas,phase,material) {
  const ctx=canvas.getContext('2d');
  if (!ctx) return;
  const side=Math.min(canvas.width,canvas.height);
  if (side<1) return;
  const size=Math.min(1152,Math.ceil(side*1.5));
  const count=64, rows=25, cols=8, tau=2*Math.PI;
  let cache=drawIrisCPU.cache;
  if(!cache) {
    const map=new Uint16Array(256*256);
    // Mirror a soft studio through the local surface normal, including the
    // black flags between strip lights and one narrow overhead diffuser.
    const lobe=Float64Array.from({length:1024},(_,i)=>Math.exp(-(i*i)/65536));
    const light=(x,w)=>lobe[Math.min(1023,(Math.abs(x)*256/w)|0)];
    for(let j=0;j<256;j++) for(let i=0;i<256;i++) {
      const nx=i/127.5-1,ny=j/127.5-1,nz=Math.sqrt(Math.max(0,1-nx*nx-ny*ny));
      const x=2*nx*nz,y=2*ny*nz,z=2*nz*nz-1;
      const r=.88*x-.46*y+.08*z, h=.94*y+.34*x-.22*z;
      const a= .052 + .16*(.5+.5*z) + .29*light(h-.27,.4)
        + .99*light(r+.64,.09)+.49*light(r+.45,.22)
        + .73*light(h+.18,.041)+.53*light(h+.23,.22)
        + .92*light(r-.51,.027)+.21*light(r-.56,.14)
        + .73*light(h-.69,.09)+.5*light(h-.79,.047)
        + .42*light(h+.89,.064)+.31*(1-nz)**5;
      map[j*256+i]=Math.round(480*a);
    }
    cache=drawIrisCPU.cache={map,surface:document.createElement('canvas'),palette:new Uint32Array(2048),
       frame:new Float64Array(count*(rows+1)*3), mesh:new Float64Array((rows+1)*cols*6)};
  }
  const {surface,map,palette,frame,mesh}=cache;
  if (surface.width!==size||!cache.depth) {
    surface.width=surface.height=size;
    cache.image=surface.getContext('2d').createImageData(size,size);
    cache.depth=new Float32Array(size*size);
    cache.pixels=new Uint32Array(cache.image.data.buffer);
  }
  if(cache.material!==material||!cache.ready) {
    cache.material=material;cache.ready=true;
    const base=[[.89,.945,1],[.095,.39,1.16],[1.16,.575,.146]][material]||[.89,.945,1];
    const pixel=new Uint8ClampedArray(4), word=new Uint32Array(pixel.buffer);
    for(let i=0;i<palette.length;i++) {
      const l=i/512, white=Math.max(0,l-.84);
      for(let j=0;j<3;j++) pixel[j]=255*(l*base[j]+white*(1.18-base[j]));
      pixel[3]=255; palette[i]=word[0];
    }
  }
  const {pixels,depth}=cache;
  depth.fill(-Infinity); pixels.fill(0);
  // Interpolate position, matcap coordinates and self-shadow down a scanline.
  function tri(a,b,c) {
    let tmp;
    if(mesh[b+1]<mesh[a+1]){tmp=a;a=b;b=tmp}
    if(mesh[c+1]<mesh[b+1]){tmp=b;b=c;c=tmp}
    if(mesh[b+1]<mesh[a+1]){tmp=a;a=b;b=tmp}
    const x0=mesh[a], y0=mesh[a+1], by=mesh[b+1], cy=mesh[c+1];
    const dx=mesh[b]-x0,dy=by-y0,ex=mesh[c]-x0,ey=cy-y0;
    const area=dx*ey-dy*ex;
    if(Math.abs(area)<1e-6) return;
    const iz=((mesh[b+2]-mesh[a+2])*ey-(mesh[c+2]-mesh[a+2])*dy)/area;
    const ix=((mesh[b+3]-mesh[a+3])*ey-(mesh[c+3]-mesh[a+3])*dy)/area;
    const iy=((mesh[b+4]-mesh[a+4])*ey-(mesh[c+4]-mesh[a+4])*dy)/area;
    const iv=((mesh[b+5]-mesh[a+5])*ey-(mesh[c+5]-mesh[a+5])*dy)/area;
    const sz=(mesh[c+2]-mesh[a+2])/ey,sx=(mesh[c+3]-mesh[a+3])/ey;
    const sy=(mesh[c+4]-mesh[a+4])/ey,sv=(mesh[c+5]-mesh[a+5])/ey;
    const l0=ex/ey,l1=dy?dx/dy:0,l2=cy>by?(ex-dx)/(cy-by):0;
    for(let y=Math.max(0,Math.ceil(y0)),end=Math.min(size,Math.ceil(cy));y<end;y++) {
      const d=y-y0, left=x0+l0*d,right=y<by?x0+l1*d:mesh[b]+l2*(y-by);
      const start=Math.max(0,Math.ceil(Math.min(left,right))),fin=Math.min(size,Math.ceil(Math.max(left,right)));
      const offset=start-left;
      let z=mesh[a+2]+sz*d+iz*offset,nx=mesh[a+3]+sx*d+ix*offset;
      let ny=mesh[a+4]+sy*d+iy*offset,v=mesh[a+5]+sv*d+iv*offset;
      for(let p=y*size+start,stop=y*size+fin;p<stop;p++) {
        if(z>depth[p]) {
          depth[p]=z;
          pixels[p]=palette[Math.min(2047,(map[((ny|0)<<8)+(nx|0)]*v)|0)];
        }
        z+=iz;nx+=ix;ny+=iy;v+=iv;
      }
    }
  }
  const tilt=24*tau/360,yaw=-10*tau/360,ca=Math.cos(tilt),sa=Math.sin(tilt),cb=Math.cos(yaw),sb=Math.sin(yaw);
  const stride=3*(rows+1);
  for(let i=0;i<count;i++) for(let j=0;j<=rows;j++) {
    const u=j/rows,p=i*stride+j*3;
    const [x,y,z]=blade(i*tau/count,u,phase);
    const h=sa*y+ca*z;
    frame[p]=cb*x+sb*h;frame[p+1]=ca*y-sa*z;frame[p+2]=cb*h-sb*x;
  }
  // Taper the bevel to a continuous rounded highlight on each side.
  const widths=[-1,-.98,-.9,-.58,.58,.90,.99,1];
  const heights=[-.22,-.036,.009,.041,.041,.009,-.046,-.22];
  const slopes=[-1.5,-.86,-.19,-.07,.07,.19,.89,1.47];
  const shine=[.43,.81,1.2,.96,.9,1.22,.74,.39];
  for(let i=0;i<count;i++) {
    const fold=.42+.08*Math.sin(i*tau*3/count+phase*tau);
    const cosines=slopes.map(a=>Math.cos(a+Math.atan(fold)));
    const sines=slopes.map(a=>Math.sin(a+Math.atan(fold)));
    for(let j=0;j<=rows;j++) {
      const p=i*stride+j*3,pa=j?p-3:p,pb=j<rows?p+3:p;
      const l=(i?i-1:count-1)*stride+j*3,r=(i===count-1?0:i+1)*stride+j*3;
      let tx=frame[pb]-frame[pa],ty=frame[pb+1]-frame[pa+1],tz=frame[pb+2]-frame[pa+2];
      const tl=1/(Math.sqrt(tx*tx+ty*ty+tz*tz)||1);
      tx*=tl;ty*=tl;tz*=tl;
      let wx=.26*(frame[r]-frame[l]),wy=.26*(frame[r+1]-frame[l+1]),wz=.26*(frame[r+2]-frame[l+2]);
      let nx=ty*wz-tz*wy,ny=tz*wx-tx*wz,nz=tx*wy-ty*wx;
      const len=Math.sqrt(nx*nx+ny*ny+nz*nz)||1;
      nx/=len;ny/=len;nz/=len;
      const bx=ny*tz-nz*ty,by=nz*tx-nx*tz,bz=nx*ty-ny*tx;
      for(let k=0;k<cols;k++) {
        const w=widths[k],d=(heights[k]-w*fold)*len;
        const x=frame[p]+w*wx+d*nx,y=frame[p+1]+w*wy+d*ny,z=frame[p+2]+w*wz+d*nz;
        const scale=size*.438/(1-z*.11);
        const at=(j*cols+k)*6;
        mesh[at]=.5*size+x*scale; mesh[at+1]=.5*size-y*scale; mesh[at+2]=z;
        const cos=cosines[k],sin=sines[k];
        const front=nz*cos+bz*sin>=0?1:-1;
        mesh[at+3]=127.5+front*127*(nx*cos+bx*sin);
        mesh[at+4]=127.5+front*127*(ny*cos+by*sin);
        mesh[at+5]=shine[k]*(.86+.14*j/rows+.2*z)*(front===1?1:.69);
        if(j&&k) {
          const back=at-cols*6;
          tri(at,at-6,back);tri(back,back-6,at-6);
        }
      }
    }
  }
  surface.getContext('2d').putImageData(cache.image,0,0);
  ctx.clearRect(0,0,canvas.width,canvas.height);
  ctx.imageSmoothingEnabled=true;
  ctx.imageSmoothingQuality='high';
  ctx.drawImage(surface,(canvas.width-side)/2,(canvas.height-side)/2,side,side);
}
