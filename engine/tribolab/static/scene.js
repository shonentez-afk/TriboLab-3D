/* Dependency-free diagnostic WebGL2 renderer, not the final CAD/Three.js layer.
   Nominal geometry only. Grease sectors illustrate fill ratio, not flow or actual volume. */
const TAU=2*Math.PI;
const mul=(a,b)=>{let r=new Float32Array(16);for(let c=0;c<4;c++)for(let row=0;row<4;row++)for(let k=0;k<4;k++)r[c*4+row]+=a[k*4+row]*b[c*4+k];return r;};
const ident=()=>new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
const rz=a=>new Float32Array([Math.cos(a),Math.sin(a),0,0,-Math.sin(a),Math.cos(a),0,0,0,0,1,0,0,0,0,1]);
const rx=a=>new Float32Array([1,0,0,0,0,Math.cos(a),Math.sin(a),0,0,-Math.sin(a),Math.cos(a),0,0,0,0,1]);
const ry=a=>new Float32Array([Math.cos(a),0,-Math.sin(a),0,0,1,0,0,Math.sin(a),0,Math.cos(a),0,0,0,0,1]);
function ortho(aspect,zoom){const w=1.35/zoom*Math.max(1,aspect),h=1.35/zoom*Math.max(1,1/aspect);return new Float32Array([1/w,0,0,0,0,1/h,0,0,0,0,-.2,0,0,0,0,1]);}
function triangle(out,a,b,c){const u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]);let n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];const len=Math.hypot(...n);if(len<1e-10)return;n=n.map(x=>x/len);for(const p of [a,b,c])out.push(...p,...n);}
function quad(o,a,b,c,d){triangle(o,a,b,c);triangle(o,a,c,d);}
const point=(r,t,z)=>[r*Math.cos(t),r*Math.sin(t),z];
function annulus(r1,r2,z1,z2,start=0,end=TAU,steps=80){const o=[];if(end-start<.00001||z2-z1<.00001)return o;const n=Math.max(2,Math.ceil(steps*(end-start)/TAU));for(let i=0;i<n;i++){let a=start+(end-start)*i/n,b=start+(end-start)*(i+1)/n;let A=point(r1,a,z1),B=point(r2,a,z1),C=point(r2,b,z1),D=point(r1,b,z1),E=point(r1,a,z2),F=point(r2,a,z2),G=point(r2,b,z2),H=point(r1,b,z2);quad(o,A,D,C,B);quad(o,E,F,G,H);quad(o,B,C,G,F);quad(o,D,A,E,H);if(i===0&&end-start<TAU-1e-6)quad(o,A,B,F,E);if(i===n-1&&end-start<TAU-1e-6)quad(o,C,D,H,G);}return o;}
function roller(radius,length,rc,zmid,angle,tilt){const o=[];const rows=10,sides=20;const radial=[Math.cos(angle),Math.sin(angle),0],tangent=[-Math.sin(angle),Math.cos(angle),0],axis=[Math.sin(tilt)*radial[0],Math.sin(tilt)*radial[1],Math.cos(tilt)],perp=[Math.cos(tilt)*radial[0],Math.cos(tilt)*radial[1],-Math.sin(tilt)];const center=[rc*radial[0],rc*radial[1],zmid];const p=(i,j)=>{let z=length*(i/rows-.5),r=radius*(.86+.14*Math.sin(Math.PI*i/rows)),a=TAU*j/sides;return center.map((c,k)=>c+z*axis[k]+r*(Math.cos(a)*perp[k]+Math.sin(a)*tangent[k]));};for(let i=0;i<rows;i++)for(let j=0;j<sides;j++)quad(o,p(i,j),p(i,j+1),p(i+1,j+1),p(i+1,j));for(let j=0;j<sides;j++){let lo=center.map((c,k)=>c-length*.5*axis[k]),hi=center.map((c,k)=>c+length*.5*axis[k]);triangle(o,lo,p(0,j+1),p(0,j));triangle(o,hi,p(rows,j),p(rows,j+1));}return o;}
function shader(gl,type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
const VERT=`#version 300 es
precision highp float; in vec3 position; in vec3 normal; uniform mat4 mv; uniform mat4 proj; out vec3 n; out vec3 p; void main(){vec4 q=mv*vec4(position,1.);p=q.xyz;n=mat3(mv)*normal;gl_Position=proj*q;}`;
const FRAG=`#version 300 es
precision highp float; in vec3 n; in vec3 p; uniform vec3 color; out vec4 frag; void main(){vec3 N=normalize(n);vec3 L=normalize(vec3(-.6,.8,1.));float d=max(dot(N,L),0.);float s=pow(max(dot(reflect(-L,N),vec3(0.,0.,1.)),0.),22.);vec3 c=color*(.40+.6*d)+vec3(.23)*s;frag=vec4(c,1.);}`;
class View {
 constructor(canvas,control){this.canvas=canvas;this.control=control;this.gl=canvas.getContext('webgl2',{antialias:true,alpha:false});if(!this.gl)throw Error('WebGL2 unavailable');const g=this.gl;this.program=g.createProgram();g.attachShader(this.program,shader(g,g.VERTEX_SHADER,VERT));g.attachShader(this.program,shader(g,g.FRAGMENT_SHADER,FRAG));g.linkProgram(this.program);if(!g.getProgramParameter(this.program,g.LINK_STATUS))throw Error(g.getProgramInfoLog(this.program));this.loc={pos:g.getAttribLocation(this.program,'position'),normal:g.getAttribLocation(this.program,'normal'),mv:g.getUniformLocation(this.program,'mv'),proj:g.getUniformLocation(this.program,'proj'),color:g.getUniformLocation(this.program,'color')};g.enable(g.DEPTH_TEST);g.disable(g.CULL_FACE);g.clearColor(.061,.098,.137,1);this.meshes=[];this.bind();canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();this.lost=true;canvas.setAttribute('aria-label','WebGL context lost; reload');});this.resize=new ResizeObserver(()=>control.dirty=true);this.resize.observe(canvas);}
 bind(){let drag=null;const c=this.canvas,s=this.control;c.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY];c.setPointerCapture(e.pointerId);});c.addEventListener('pointermove',e=>{if(!drag)return;s.yaw+=(e.clientX-drag[0])*.009;s.pitch=Math.max(-1.4,Math.min(1.4,s.pitch+(e.clientY-drag[1])*.009));drag=[e.clientX,e.clientY];s.dirty=true;});for(const evt of ['pointerup','pointercancel','lostpointercapture'])c.addEventListener(evt,()=>drag=null);c.addEventListener('wheel',e=>{e.preventDefault();s.zoom=Math.min(2.4,Math.max(.65,s.zoom*Math.exp(-e.deltaY*.001)));s.dirty=true;},{passive:false});}
 mesh(vertices,color,spin=false){if(!vertices.length)return;const g=this.gl,buffer=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,buffer);g.bufferData(g.ARRAY_BUFFER,new Float32Array(vertices),g.STATIC_DRAW);this.meshes.push({buffer,count:vertices.length/6,color,spin});}
 build(input,fill){if(this.lost)return;const g=this.gl;for(const m of this.meshes)g.deleteBuffer(m.buffer);this.meshes=[];const ri=input.bore_mm/input.outer_mm,ro=1,w=input.width_mm/input.outer_mm*2,wall=(ro-ri)*.18,rin=ri+wall,rout=ro-wall,rc=(rin+rout)/2,gap=rout-rin;const cut=this.control.cut;const sectorStart=cut?Math.PI*.20:0,sectorEnd=cut?TAU-Math.PI*.25:TAU;
 this.mesh(annulus(ri,rin,-w/2,w/2),[.58,.68,.74],true);
 if(this.control.outer)this.mesh(annulus(rout,ro,-w/2,w/2,sectorStart,sectorEnd),[.48,.61,.69]);
 const R=Math.min(gap*.40,w*.18),len=w*.36,zc=w*.25,tilt=.085;
 // A symbolic double-row spherical roller layout. Counts are not catalog geometry.
 const count=Math.max(8,Math.min(18,Math.floor(TAU*rc/(2.45*R))));let roll=[];for(let row of [-1,1])for(let i=0;i<count;i++){const a=i*TAU/count+(row===1?Math.PI/count:0);roll.push(...roller(R,len,rc,row*zc,a,row*tilt));}this.mesh(roll,[.72,.80,.85],true);
 const innerC=rin+gap*.07,outerC=rout-gap*.07;
 this.mesh(annulus(innerC,innerC+gap*.06,-w*.025,w*.025,sectorStart,sectorEnd),[.43,.48,.54],true);
 // Draw volume ratio in the reserved axial clearance bands, where it cannot overlap roller envelopes.
 // This is a glyph: the assumed 200 cm3 capacity is not inferred from these bands.
 let f=Math.max(0,Math.min(1,fill/100));let start=-Math.PI/2-Math.PI*f,end=-Math.PI/2+Math.PI*f;
 for(const row of [-1,1]){let z1=row>0?w*.455:-w*.49,z2=row>0?w*.49:-w*.455;this.mesh(annulus(innerC,outerC,z1,z2,start,end),[.83,.56,.14]);}
 // The additional central band is intentionally outside the rollers' nominal axial span.
 this.mesh(annulus(innerC+gap*.08,outerC,-w*.045,w*.045,start,end),[.83,.56,.14]);this.control.dirty=true;
 }
 draw(){if(this.lost)return;const g=this.gl,c=this.canvas,s=this.control,rect=c.getBoundingClientRect();if(!rect.width||!rect.height)return;const ratio=Math.min(window.devicePixelRatio||1,2),w=Math.max(1,Math.round(rect.width*ratio)),h=Math.max(1,Math.round(rect.height*ratio));if(c.width!==w)c.width=w;if(c.height!==h)c.height=h;g.viewport(0,0,w,h);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);g.useProgram(this.program);g.uniformMatrix4fv(this.loc.proj,false,ortho(w/h,s.zoom));const view=mul(rx(s.pitch),ry(s.yaw));for(const m of this.meshes){const mv=mul(view,m.spin?rz(s.angle):ident());g.uniformMatrix4fv(this.loc.mv,false,mv);g.uniform3fv(this.loc.color,m.color);g.bindBuffer(g.ARRAY_BUFFER,m.buffer);g.enableVertexAttribArray(this.loc.pos);g.enableVertexAttribArray(this.loc.normal);g.vertexAttribPointer(this.loc.pos,3,g.FLOAT,false,24,0);g.vertexAttribPointer(this.loc.normal,3,g.FLOAT,false,24,12);g.drawArrays(g.TRIANGLES,0,m.count);}}
}
export function createScenes(canvases,onError){const control={pitch:.38,yaw:-.58,zoom:.95,angle:0,playing:false,cut:true,outer:true,dirty:true,rpm:0};let views=[];for(const c of canvases){try{views.push(new View(c,control));}catch(e){views.push(null);onError(String(e));}}let data=null,percent=[0,0];function rebuild(){if(data)views.forEach((v,i)=>v?.build(data,percent[i]));}
 let last=performance.now();function tick(now){let dt=Math.min(.05,Math.max(0,(now-last)/1000));last=now;if(control.playing&&control.rpm>0){ // display speed compressed; not a physical timebase
 control.angle=(control.angle+dt*Math.min(3,control.rpm*.003))%TAU;control.dirty=true;}
 if(control.dirty){for(const v of views)v?.draw();control.dirty=false;}requestAnimationFrame(tick);}requestAnimationFrame(tick);
 return {update(i,p){data=i;percent=p;control.rpm=i.rpm;rebuild();},setPlaying(v){control.playing=v;},cut(v){control.cut=v;rebuild();},outer(v){control.outer=v;rebuild();},resetCamera(){control.pitch=.38;control.yaw=-.58;control.zoom=.95;control.angle=0;control.dirty=true;},redraw(){control.dirty=true;},ready:views.every(Boolean)};
}
