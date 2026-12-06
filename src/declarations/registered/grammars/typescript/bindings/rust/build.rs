fn main() {
    let mut digest = blake3::Hasher::new();
    for path in [
        "typescript/src/parser.c",
        "typescript/src/scanner.c",
        "typescript/src/tree_sitter/alloc.h",
        "typescript/src/tree_sitter/array.h",
        "typescript/src/tree_sitter/parser.h",
        "tsx/src/parser.c",
        "tsx/src/scanner.c",
        "tsx/src/tree_sitter/alloc.h",
        "tsx/src/tree_sitter/array.h",
        "tsx/src/tree_sitter/parser.h",
        "common/scanner.h",
    ] {
        println!("cargo:rerun-if-changed={path}");
        let bytes =
            std::fs::read(path).unwrap_or_else(|error| panic!("cannot read {path}: {error}"));
        digest.update(&(bytes.len() as u64).to_le_bytes());
        digest.update(&bytes);
    }
    println!(
        "cargo:rustc-env=ASTROGRAPH_GRAMMAR_INPUT_DIGEST={}",
        digest.finalize()
    );

    let root_dir = std::path::Path::new(".");
    let typescript_dir = root_dir.join("typescript").join("src");
    let tsx_dir = root_dir.join("tsx").join("src");
    let common_dir = root_dir.join("common");

    let mut config = cc::Build::new();
    config.include(&typescript_dir);
    config
        .flag_if_supported("-std=c11")
        .flag_if_supported("-Wno-unused-parameter");

    for path in &[
        typescript_dir.join("parser.c"),
        typescript_dir.join("scanner.c"),
        tsx_dir.join("parser.c"),
        tsx_dir.join("scanner.c"),
    ] {
        config.file(path);
        println!("cargo:rerun-if-changed={}", path.to_str().unwrap());
    }

    println!(
        "cargo:rerun-if-changed={}",
        common_dir.join("scanner.h").to_str().unwrap()
    );

    config.compile("tree-sitter-typescript");
}
