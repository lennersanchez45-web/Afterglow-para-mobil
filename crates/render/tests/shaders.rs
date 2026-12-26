//! Every shader must parse and validate, with readable errors.
fn check(name: &str, files: &[&str]) -> bool {
    let src: String = std::iter::once("diagnostic(off, derivative_uniformity);\n".to_string()).chain(files.iter().map(|f| if f.contains(' ') { f.to_string() } else { std::fs::read_to_string(format!("shaders/{f}.wgsl")).unwrap() })).collect();
    let m = match naga::front::wgsl::parse_str(&src) { Ok(m) => m, Err(e) => { eprintln!("== {name}\n{}", short(&e.emit_to_string(&src))); return false; } };
    match naga::valid::Validator::new(naga::valid::ValidationFlags::all(), naga::valid::Capabilities::default()).validate(&m) { Ok(_) => true, Err(e) => { eprintln!("== {name}\n{}", short(&e.emit_to_string(&src))); false } }
}
/// Shader lines are long; keep the part around the marker.
fn short(s: &str) -> String {
    let l: Vec<&str> = s.lines().collect();
    let mark = l.iter().find_map(|x| x.find('^')).unwrap_or(0);
    l.iter().map(|x| if x.len() > 260 { x.chars().skip(mark.saturating_sub(110)).take(240).collect::<String>() } else { x.to_string() }).collect::<Vec<_>>().join("\n")
}
#[test]
fn shaders_are_valid() {
    let ok = [("gen", &["gen"][..]), ("mip", &["mip"]), ("half", &["common", "half"]), ("damp", &["common", "damp"]), ("mist", &["common", "mist"]), ("flame", &["common", "fire", "flame"]), ("tiles", &["common", "tiles"]), ("shade", &["common", "shade"]), ("conv", &["common", "conv"]), ("convcube", &["common", "convcube"]), ("resolve", &["common", "resolve"]), ("scene", &["common", "scene"]), ("cube", &["common", "scene", "cube"]), ("water", &["common", "water"]), ("decal", &["common", "decal"]), ("gi", &["common", "gi"]), ("screen", &["common", "fire_over", "screen"]), ("light", &["const FIRE = true;\n", "common", "fire", "mirror", "light", "sky"]), ("light, no flame", &["const FIRE = false;\n", "common", "fire", "mirror", "light", "sky"]), ("panes", &["common", "scene", "mirror", "pane"]), ("pano", &["common", "pano", "sky"]), ("atmo", &["common", "atmo"]), ("cloudgen", &["cloudgen"]), ("smokegen", &["smokegen"]), ("clouds", &["common", "clouds"]), ("fx", &["common", "fire", "fx"]), ("post", &["common", "fire_over", "post"])].map(|(n, f)| check(n, f));
    assert!(ok.iter().all(|x| *x));
}
/// The language wants brackets where a shift meets `&`, `|` or `^`. The parser here lets that pass; Safari refuses the whole shader.
#[test]
fn shifts_have_brackets() {
    let bad = |l: &str| l.match_indices(">> ").chain(l.match_indices("<< ")).any(|(i, _)| {
        let rest = l[i + 3..].trim_start_matches(|c: char| c.is_alphanumeric() || c == '_' || c == '.');
        [" & ", " | ", " ^ "].iter().any(|o| rest.starts_with(o))
    });
    assert!(bad("(k + 1) >> 1u & 1") && !bad("((k + 1) >> 1u) & 1"));
    for f in std::fs::read_dir("shaders").unwrap() {
        let f = f.unwrap().path();
        for (n, l) in std::fs::read_to_string(&f).unwrap().lines().enumerate() { assert!(!bad(l), "{}:{}", f.display(), n + 1); }
    }
}
