//! squeeze OUT_DIR FILE...   packs files for the way to the player: models are put in an order that zips well, then everything is zipped.
//! x.agp -> OUT_DIR/x.agp.z and so on. Checks that each one comes out as it went in. Files that have not changed since are left alone.
use afterglow_render::pack::{fold, unfold};
use std::{io::{Read, Write}, path::Path, process::{Command, Stdio}};

fn gzip(b: &[u8], how: &str) -> Vec<u8> {
    let mut p = Command::new("gzip").arg(how).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().expect("gzip");
    let (mut i, mut o, mut out) = (p.stdin.take().unwrap(), p.stdout.take().unwrap(), vec![]);
    std::thread::scope(|s| { s.spawn(move || i.write_all(b).unwrap()); o.read_to_end(&mut out).unwrap(); });
    assert!(p.wait().unwrap().success(), "gzip failed");
    out
}
fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let time = |p: &Path| std::fs::metadata(p).and_then(|m| m.modified()).ok();
    let me = time(&std::env::current_exe().unwrap());
    std::thread::scope(|s| for f in &a[1..] { let a = &a; s.spawn(move || {
        let to = Path::new(&a[0]).join(format!("{}.z", Path::new(f).file_name().unwrap().to_str().unwrap()));
        if time(&to) > time(Path::new(f)) && time(&to) > me { return; }
        let b = std::fs::read(f).unwrap();
        let model = b.starts_with(b"AGP2");
        let z = gzip(&if model { fold(&b, &|x| gzip(x, "-6n").len()) } else { b.clone() }, "-9n");
        let back = gzip(&z, "-dc");
        assert!(if model { unfold(&back) } else { back } == b, "{f} does not come out as it went in");
        std::fs::write(&to, &z).unwrap();
        println!("{:>9} -> {:>9}  {f}", b.len(), z.len());
    }); });
}
