// Geometry is sampled from the agent's unmodified blade(a,u,t). Both renderers share it.
;(()=>{
 const tau=Math.PI*2, blades=64, rows=48
 const section=[[-1.0,-.22,-1,-.13],[-1,-.06,-1,0],[-.977,.006,-.6,.8],[-.926,.027,-.18,.99],[-.6,.068,-.13,1],[0,.094,0,1],[.6,.068,.13,1],[.926,.027,.18,.99],[.977,.006,.6,.8],[1,-.06,1,0],[1,-.22,1,-.1]]
 const n=section.length
 const vertex=`#version 300 es
 precision highp float;
 layout(location=0) in vec3 point;
 layout(location=1) in vec3 normal;
 layout(location=2) in vec2 uv;
 uniform vec2 size;
 uniform float phase;
 out vec3 N;
 out vec3 W;
 out vec2 tex;
 void main(){
  float p=phase*6.2831853;
  float ax=0.465+0.104*sin(p-0.6),ay=-0.22+0.185*sin(p+0.4);
  mat3 m=mat3(cos(ay),0,-sin(ay),0,1,0,sin(ay),0,cos(ay))*
    mat3(1,0,0,0,cos(ax),sin(ax),0,-sin(ax),cos(ax));
  W=m*point;
  N=m*normal;
  tex=uv;
  vec2 projected=W.xy*min(size.x,size.y)/size*.917;
  gl_Position=vec4(projected,-W.z*.46,1.-W.z*.17);
 }`
 const fragment=`#version 300 es
 precision highp float;
 in vec3 N;
 in vec3 W;
 in vec2 tex;
 uniform int material;
 out vec4 color;
 float ribbon(float x,float w,float blur){return 1.-smoothstep(w,w+blur,abs(x));}
 float grain(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
 void main(){
  vec3 V=normalize(vec3(0.,0.,5.88)-W);
  vec3 n=normalize(N);
  float nv=abs(dot(n,V));
  vec3 r=reflect(-V,n);
  vec3 pigment=material==0?vec3(.83,.87,.945):material==1?vec3(.077,.257,.975):vec3(1.,.468,.085);
  float key=dot(r,normalize(vec3(.97,-.32,.11)));
  float g=dot(r,normalize(vec3(.18,.9,.37)));
  float side=dot(r,normalize(vec3(.82,.15,-.7)));
  float top=dot(r,normalize(vec3(-.66,.97,.27)));
  float l=.038+.23*max(0.,g+.64)+.08*max(0.,-key);
  l+=.56*ribbon(g+.42,.012,.23)+.48*ribbon(side-.52,.024,.29);
  l+=.24*ribbon(top-.14,.01,.47)+.22*ribbon(g-.8,.05,.06);
  l*=1.-.83*ribbon(key-.18,.073,.12);
  l*=1.-.67*ribbon(g+.12,.025,.056);
  float strip=.85*ribbon(key+.47,.057,.17)+.84*ribbon(g+.63,.012,.072)
              +.68*ribbon(top+.67,.023,.12)+.70*ribbon(side+.15,.024,.033)
              +.47*ribbon(key-.33,.004,.022);
  float lip=1.-smoothstep(.0,.007,min(tex.y,1.-tex.y));
  float edge=smoothstep(.875,.999,abs(tex.x));
  float gloss=pow(1.-nv,3.);
  float ao=.54+.46*smoothstep(.0,.44,tex.y);
  vec3 base=pigment*(l+.16*gloss);
  vec3 light=mix(pigment,vec3(.99,1.,1.),.23+.42*gloss);
  base+=light*strip;
  base*=ao*(1.-.24*edge);
  base+=light*(lip*.31+edge*(.045+gloss*.32));
  base+=smoothstep(.84,1.47,l+strip)*.24*vec3(1.,.97,.95);
  base+=(grain(gl_FragCoord.xy)-.5)*.024;
  color=vec4(base,1.);
 }`
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
 const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]]
 const unit=a=>{const r=1/Math.max(1e-9,Math.hypot(...a));return [a[0]*r,a[1]*r,a[2]*r]}
 function setup(gl){
  function compile(type,src){
   const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s)
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s))
   return s
  }
  const p=gl.createProgram()
  gl.attachShader(p,compile(gl.VERTEX_SHADER,vertex));gl.attachShader(p,compile(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(p)
  if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p))
  gl.useProgram(p)
  const size=gl.getUniformLocation(p,'size'),phase=gl.getUniformLocation(p,'phase'),material=gl.getUniformLocation(p,'material')
  const coords=new Float32Array(blades*(rows+1)*n*8)
  const ids=[]
  for(let i=0;i<blades;i++)for(let j=0;j<rows;j++)for(let k=0;k<n-1;k++){
   const a=(i*(rows+1)+j)*n+k
   ids.push(a,a+n,a+n+1,a,a+n+1,a+1)
  }
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer())
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(ids),gl.STATIC_DRAW)
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer())
  gl.bufferData(gl.ARRAY_BUFFER,coords.byteLength,gl.DYNAMIC_DRAW)
  for(const [i,w,offset] of [[0,3,0],[1,3,12],[2,2,24]]){
   gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,w,gl.FLOAT,false,32,offset)
  }
  gl.enable(gl.DEPTH_TEST)
  let previous
  return function draw(t,finish){
   if(previous!==t){
    let out=0
    for(let i=0;i<blades;i++){
     const a=i*tau/blades
     const lines=[]
     for(let j=0;j<=rows;j++){
      const u=j/rows,d=tau/blades*.464
      const left=blade(a-d,u,t),right=blade(a+d,u,t)
      lines.push([blade(a,u,t),sub(right,left)])
     }
     for(let j=0;j<=rows;j++){
      const [center,w]=lines[j],u=j/rows
      const f=unit(sub(lines[Math.min(j+1,rows)][0],lines[Math.max(j-1,0)][0]))
      const z=unit(cross(f,w)),s=unit(cross(z,f))
      const scale=.5*Math.hypot(...w)
      for(const [l,h,ns,nz] of section){
       const lift=h+.168*l
       for(let v=0;v<3;v++) coords[out++]=center[v]+.5*w[v]*l+z[v]*lift*scale
       for(let v=0;v<3;v++) coords[out++]=z[v]*nz+s[v]*(ns-.168*nz)
       coords[out++]=l;coords[out++]=u
      }
     }
    }
    gl.bufferSubData(gl.ARRAY_BUFFER,0,coords)
    previous=t
   }
   const w=gl.drawingBufferWidth,h=gl.drawingBufferHeight
   gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
   gl.uniform2f(size,w,h);gl.uniform1f(phase,t);gl.uniform1i(material,finish)
   gl.drawElements(gl.TRIANGLES,ids.length,gl.UNSIGNED_SHORT,0)
  }
 }
 const renderers=new WeakMap()
 window.drawIris=(c,t,m)=>{
  let draw=renderers.get(c)
  if(!draw){
   let gl=null
   if(new URLSearchParams(location.search).get('renderer')!=='cpu')gl=c.getContext('webgl2',{alpha:true,antialias:true,preserveDrawingBuffer:true})
   draw=gl?setup(gl):((t,m)=>drawIrisCPU(c,t,m))
   c.dataset.renderer=gl?'webgl2':'canvas2d'
   if(gl){c.addEventListener('webglcontextlost',e=>e.preventDefault())
          c.addEventListener('webglcontextrestored',()=>{renderers.delete(c);const s=window.player.state;window.drawIris(c,s.frame/240,s.material)},{once:true})}
   renderers.set(c,draw)
  }
  draw(t,m)
 }
})()
