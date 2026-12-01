// Read the actual context used by the scene. No additional GPU context,
// external telemetry, debug server, or privileged WebView2 flags.
export type FrameSample={elapsed_ms:number;interval_count:number;fps:number;mean_ms:number;p95_ms:number;max_ms:number;sample_utc:string};
export type RenderDiagnostics={schema:'tribolab-render-diagnostics/1';scene:string;geometry:'G1';context:'WebGL2'|'WebGL'|'unavailable';version:string;shading_language:string;vendor:string;renderer:string;unmasked_vendor:string|null;unmasked_renderer:string|null;software_hint:boolean|null;max_texture_size:number|null;max_renderbuffer_size:number|null;canvas_px:{width:number;height:number};viewport_css:{width:number;height:number};pixel_ratio:number;context_lost:boolean;sample:FrameSample|null};
export function readRenderer(gl:WebGLRenderingContext|WebGL2RenderingContext,label:string):RenderDiagnostics{
  const debug=gl.getExtension('WEBGL_debug_renderer_info');
  const vendor=String(gl.getParameter(gl.VENDOR)||'unavailable'),renderer=String(gl.getParameter(gl.RENDERER)||'unavailable');
  const unmasked_vendor=debug?String(gl.getParameter(debug.UNMASKED_VENDOR_WEBGL)||''):null;
  const unmasked_renderer=debug?String(gl.getParameter(debug.UNMASKED_RENDERER_WEBGL)||''):null;
  const identity=unmasked_renderer||renderer;
  // A positive hint is useful, but a missing hint does NOT establish GPU
  // acceleration. Generic/hidden ANGLE names cannot prove hardware use.
  const software_hint=/swiftshader|llvmpipe|softpipe|software raster|microsoft basic render|\bwarp\b/i.test(identity)?true:null;
  return {schema:'tribolab-render-diagnostics/1',scene:label,geometry:'G1',context:gl instanceof WebGL2RenderingContext?'WebGL2':'WebGL',
    version:String(gl.getParameter(gl.VERSION)||''),shading_language:String(gl.getParameter(gl.SHADING_LANGUAGE_VERSION)||''),vendor,renderer,unmasked_vendor,unmasked_renderer,
    software_hint,max_texture_size:Number(gl.getParameter(gl.MAX_TEXTURE_SIZE)),max_renderbuffer_size:Number(gl.getParameter(gl.MAX_RENDERBUFFER_SIZE)),
    canvas_px:{width:gl.drawingBufferWidth,height:gl.drawingBufferHeight},viewport_css:{width:0,height:0},pixel_ratio:1,context_lost:gl.isContextLost(),sample:null};
}
export function summarizeIntervals(intervals:number[]):FrameSample|null{
  if(!intervals.length||intervals.some(x=>!Number.isFinite(x)||x<=0))return null;
  const elapsed=intervals.reduce((a,b)=>a+b,0);
  if(elapsed<3000)return null;
  const sorted=[...intervals].sort((a,b)=>a-b);
  const rounded=(x:number)=>Math.round(x*100)/100;
  return {elapsed_ms:rounded(elapsed),interval_count:intervals.length,fps:rounded(intervals.length*1000/elapsed),
    mean_ms:rounded(elapsed/intervals.length),p95_ms:rounded(sorted[Math.ceil(sorted.length*.95)-1]),max_ms:rounded(sorted[sorted.length-1]),sample_utc:new Date().toISOString()};
}
