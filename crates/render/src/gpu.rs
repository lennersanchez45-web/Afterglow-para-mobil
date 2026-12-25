//! Thin wgpu helpers: explicit layouts from compact lists, so bind groups never drift out of step with shaders.
use wgpu::*;

#[derive(Clone, Copy)]
pub enum B { Uni, Ro, Rw, T2, T2u, T2a, T3, Cube, D2, D2a, Samp, Cmp, W2(TextureFormat), W2a(TextureFormat), W3(TextureFormat) }
pub fn layout(d: &Device, vis: ShaderStages, e: &[(u32, B)]) -> BindGroupLayout {
    let tex = |st, dim| BindingType::Texture { sample_type: st, view_dimension: dim, multisampled: false };
    let f = TextureSampleType::Float { filterable: true };
    let st = |format, view_dimension| BindingType::StorageTexture { access: StorageTextureAccess::WriteOnly, format, view_dimension };
    let buf = |ty| BindingType::Buffer { ty, has_dynamic_offset: false, min_binding_size: None };
    use TextureViewDimension as D;
    let entries: Vec<_> = e.iter().map(|(b, k)| BindGroupLayoutEntry { binding: *b, visibility: vis, count: None, ty: match *k {
        B::Uni => buf(BufferBindingType::Uniform), B::Ro => buf(BufferBindingType::Storage { read_only: true }), B::Rw => buf(BufferBindingType::Storage { read_only: false }),
        B::T2 => tex(f, D::D2), B::T2u => tex(TextureSampleType::Float { filterable: false }, D::D2), B::T2a => tex(f, D::D2Array), B::T3 => tex(f, D::D3), B::Cube => tex(f, D::Cube),
        B::D2 => tex(TextureSampleType::Depth, D::D2), B::D2a => tex(TextureSampleType::Depth, D::D2Array), B::Samp => BindingType::Sampler(SamplerBindingType::Filtering), B::Cmp => BindingType::Sampler(SamplerBindingType::Comparison),
        B::W2(x) => st(x, D::D2), B::W2a(x) => st(x, D::D2Array), B::W3(x) => st(x, D::D3),
    } }).collect();
    d.create_bind_group_layout(&BindGroupLayoutDescriptor { label: None, entries: &entries })
}
pub enum R<'a> { B(&'a Buffer), T(&'a TextureView), S(&'a Sampler) }
pub fn group(d: &Device, l: &BindGroupLayout, r: &[(u32, R)]) -> BindGroup {
    let entries: Vec<_> = r.iter().map(|(b, r)| BindGroupEntry { binding: *b, resource: match r { R::B(b) => b.as_entire_binding(), R::T(t) => BindingResource::TextureView(t), R::S(s) => BindingResource::Sampler(s) } }).collect();
    d.create_bind_group(&BindGroupDescriptor { label: None, layout: l, entries: &entries })
}
pub fn shader(d: &Device, name: &str, parts: &[&str]) -> ShaderModule {
    d.create_shader_module(ShaderModuleDescriptor { label: Some(name), source: ShaderSource::Wgsl(format!("diagnostic(off, derivative_uniformity);\n{}", parts.concat()).into()) })
}
#[derive(Clone)]
pub struct Tex { pub t: Texture, pub v: TextureView, pub mips: Vec<TextureView> }
#[allow(clippy::too_many_arguments)]
pub fn tex(d: &Device, label: &str, w: u32, h: u32, layers: u32, mips: u32, dim: TextureDimension, vd: TextureViewDimension, f: TextureFormat, u: TextureUsages) -> Tex {
    let t = d.create_texture(&TextureDescriptor { label: Some(label), size: Extent3d { width: w.max(1), height: h.max(1), depth_or_array_layers: layers }, mip_level_count: mips, sample_count: 1, dimension: dim, format: f, usage: u, view_formats: &[], texture_binding_view_dimension: Some(vd) });
    let v = t.create_view(&TextureViewDescriptor { dimension: Some(vd), ..Default::default() });
    let mips = if dim == TextureDimension::D2 && layers == 1 { (0..mips).map(|m| t.create_view(&TextureViewDescriptor { base_mip_level: m, mip_level_count: Some(1), ..Default::default() })).collect() } else { vec![] };
    Tex { t, v, mips }
}
pub fn tex2(d: &Device, label: &str, w: u32, h: u32, f: TextureFormat, store: bool) -> Tex {
    let u = TextureUsages::TEXTURE_BINDING | if store { TextureUsages::STORAGE_BINDING } else { TextureUsages::RENDER_ATTACHMENT } | TextureUsages::COPY_SRC;
    tex(d, label, w, h, 1, 1, TextureDimension::D2, TextureViewDimension::D2, f, u)
}
pub struct Rp<'a> { pub m: &'a ShaderModule, pub vs: &'a str, pub fs: Option<&'a str>, pub layouts: &'a [&'a BindGroupLayout], pub vb: Option<VertexBufferLayout<'a>>, pub targets: &'a [(TextureFormat, Option<BlendState>, ColorWrites)], pub depth: Option<(TextureFormat, bool, CompareFunction)>, pub cull: Option<Face>, pub bias: i32, pub strip: bool }
pub fn render(d: &Device, label: &str, p: Rp) -> RenderPipeline {
    let ls: Vec<_> = p.layouts.iter().map(|l| Some(*l)).collect();
    let pl = d.create_pipeline_layout(&PipelineLayoutDescriptor { label: None, bind_group_layouts: &ls, immediate_size: 0 });
    let t: Vec<_> = p.targets.iter().map(|(f, b, w)| Some(ColorTargetState { format: *f, blend: *b, write_mask: *w })).collect();
    let vb = p.vb;
    d.create_render_pipeline(&RenderPipelineDescriptor {
        label: Some(label), layout: Some(&pl), vertex: VertexState { module: p.m, entry_point: Some(p.vs), compilation_options: Default::default(), buffers: if vb.is_some() { std::slice::from_ref(&vb) } else { &[] } },
        primitive: PrimitiveState { topology: if p.strip { PrimitiveTopology::TriangleStrip } else { PrimitiveTopology::TriangleList }, cull_mode: p.cull, ..Default::default() },
        depth_stencil: p.depth.map(|(format, w, c)| DepthStencilState { format, depth_write_enabled: Some(w), depth_compare: Some(c), stencil: Default::default(), bias: DepthBiasState { constant: p.bias, slope_scale: if p.bias != 0 { 1.0 } else { 0.0 }, clamp: 0.0 } }),
        multisample: Default::default(), fragment: p.fs.map(|e| FragmentState { module: p.m, entry_point: Some(e), compilation_options: Default::default(), targets: &t }), multiview_mask: None, cache: None,
    })
}
pub fn compute(d: &Device, m: &ShaderModule, e: &str, layouts: &[&BindGroupLayout]) -> ComputePipeline {
    let ls: Vec<_> = layouts.iter().map(|l| Some(*l)).collect();
    let pl = d.create_pipeline_layout(&PipelineLayoutDescriptor { label: None, bind_group_layouts: &ls, immediate_size: 0 });
    d.create_compute_pipeline(&ComputePipelineDescriptor { label: Some(e), layout: Some(&pl), module: m, entry_point: Some(e), compilation_options: Default::default(), cache: None })
}

/// GPU stopwatch: names every pass and averages its time. Off unless asked for.
pub struct Prof { set: &'static QuerySet, res: Buffer, read: Buffer, names: Vec<String>, n: u32, live: bool, busy: std::sync::Arc<std::sync::atomic::AtomicU32>, period: f32, sent: Vec<String>, pub sum: std::collections::BTreeMap<String, (f32, u32)>, pub each: Vec<(f32, std::collections::BTreeMap<String, f32>)> }
thread_local! { pub static PROF: std::cell::RefCell<Option<Prof>> = const { std::cell::RefCell::new(None) }; }
const STAMPS: u32 = 128;
pub fn prof_start(d: &Device, q: &Queue) {
    if !d.features().contains(Features::TIMESTAMP_QUERY) { return; }
    let set = Box::leak(Box::new(d.create_query_set(&QuerySetDescriptor { label: None, ty: QueryType::Timestamp, count: STAMPS })));
    let b = |usage| d.create_buffer(&BufferDescriptor { label: None, size: STAMPS as u64 * 8, usage, mapped_at_creation: false });
    let p = Prof { set, res: b(BufferUsages::QUERY_RESOLVE | BufferUsages::COPY_SRC), read: b(BufferUsages::COPY_DST | BufferUsages::MAP_READ), names: vec![], n: 0, live: false, busy: Default::default(), period: q.get_timestamp_period(), sent: vec![], sum: Default::default(), each: vec![] };
    PROF.with(|x| *x.borrow_mut() = Some(p));
}
/// Start of a frame: collect finished numbers and arm the stopwatch if the read-back buffer is free.
pub fn prof_begin() {
    use std::sync::atomic::Ordering::SeqCst;
    PROF.with(|x| if let Some(p) = x.borrow_mut().as_mut() {
        if p.busy.load(SeqCst) == 2 {
            if let Ok(v) = p.read.slice(..).get_mapped_range() {
                let t: &[u64] = bytemuck::cast_slice(&v);
// Passes overlap on tile-based GPUs, so each is charged only for the time it adds after the ones that ended before it.
                let mut o: Vec<usize> = (0..p.sent.len()).collect(); o.sort_by_key(|i| t[i * 2 + 1]);
                let mut one = std::collections::BTreeMap::new();
                let mut end = t[..p.sent.len() * 2].iter().step_by(2).copied().min().unwrap_or(0);
                for i in o { let ms = t[i * 2 + 1].saturating_sub(end.max(t[i * 2])) as f32 * p.period * 1e-6; end = end.max(t[i * 2 + 1]); let e = p.sum.entry(p.sent[i].clone()).or_insert((0.0, 0)); e.0 += ms; e.1 += 1; *one.entry(p.sent[i].clone()).or_insert(0.0) += ms; }
                p.each.push((one.values().sum(), one)); if p.each.len() > 4000 { p.each.clear(); }
            }
            p.read.unmap();
            p.busy.store(0, SeqCst);
        }
        p.live = p.busy.load(SeqCst) == 0; p.n = 0; p.names.clear();
    });
}
pub fn prof_on() -> bool { PROF.with(|x| x.borrow().is_some()) }
fn stamp(label: &str) -> Option<(&'static QuerySet, u32)> {
    PROF.with(|x| { let mut x = x.borrow_mut(); let p = x.as_mut()?; if !p.live || p.n + 2 > STAMPS { return None; } let i = p.n; p.n += 2; p.names.push(label.into()); Some((p.set, i)) })
}
pub fn stamp_r(label: &str) -> Option<RenderPassTimestampWrites<'static>> { stamp(label).map(|(query_set, i)| RenderPassTimestampWrites { query_set, beginning_of_pass_write_index: Some(i), end_of_pass_write_index: Some(i + 1) }) }
pub fn stamp_c(label: &str) -> Option<ComputePassTimestampWrites<'static>> { stamp(label).map(|(query_set, i)| ComputePassTimestampWrites { query_set, beginning_of_pass_write_index: Some(i), end_of_pass_write_index: Some(i + 1) }) }
pub fn prof_resolve(e: &mut CommandEncoder) { PROF.with(|x| if let Some(p) = x.borrow_mut().as_mut() { if p.live && p.n > 0 { e.resolve_query_set(p.set, 0..p.n, &p.res, 0); e.copy_buffer_to_buffer(&p.res, 0, &p.read, 0, STAMPS as u64 * 8); } }); }
pub fn prof_end() {
    use std::sync::atomic::Ordering::SeqCst;
    PROF.with(|x| if let Some(p) = x.borrow_mut().as_mut() { if p.live && p.n > 0 { p.busy.store(1, SeqCst); p.sent = std::mem::take(&mut p.names); let b = p.busy.clone(); p.read.slice(..).map_async(MapMode::Read, move |r| b.store(if r.is_ok() { 2 } else { 0 }, SeqCst)); } });
}
/// Average milliseconds per frame for each pass name, slowest first.
pub fn prof_report() -> String {
    PROF.with(|x| x.borrow().as_ref().map_or(String::new(), |p| {
        let frames = p.sum.get("final").map_or(1, |f| f.1).max(1) as f32;
        let mut v: Vec<_> = p.sum.iter().map(|(k, (t, _))| (t / frames, k)).collect();
        v.sort_by(|a, b| b.0.total_cmp(&a.0));
        format!("gpu {:.2} ms: ", v.iter().map(|x| x.0).sum::<f32>()) + &v.iter().map(|(t, k)| format!("{k} {t:.2}")).collect::<Vec<_>>().join(", ") + &{
            // The slowest tenth of all frames, which is what a player feels.
            let mut e: Vec<_> = p.each.iter().skip(20).collect(); e.sort_by(|a, b| b.0.total_cmp(&a.0)); let k = (e.len() / 10).max(1).min(e.len()); let mut m = std::collections::BTreeMap::new();
            for (_, o) in &e[..k] { for (n, t) in o { *m.entry(n).or_insert(0.0f32) += t / k as f32; } }
            let mut v: Vec<_> = m.into_iter().collect(); v.sort_by(|a, b| b.1.total_cmp(&a.1));
            format!("\nslowest tenth {:.2} ms: ", v.iter().map(|x| x.1).sum::<f32>()) + &v.iter().take(12).map(|(n, t)| format!("{n} {t:.2}")).collect::<Vec<_>>().join(", ")
        }
    }))
}
