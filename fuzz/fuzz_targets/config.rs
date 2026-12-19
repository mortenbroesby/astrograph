#![no_main]
use libfuzzer_sys::fuzz_target;
use std::path::Path;

#[path = "../../src/local_import/config.rs"]
mod config;

fn decision(source: &str, workspace: Option<&str>, base: Option<&str>) -> bool {
    config::config_allows_resolution(
        Path::new("src/file.ts"),
        workspace,
        workspace.is_some(),
        |path| match path.to_str() {
            Some("src/tsconfig.json") => Ok(Some(source.to_owned())),
            Some("src/base.json") => Ok(base.map(str::to_owned)),
            _ => Ok(None),
        },
    )
}

fuzz_target!(|data: &[u8]| {
    if data.len() > 8192 {
        return;
    }
    let Ok(source) = std::str::from_utf8(data) else {
        return;
    };
    let accepted = decision(source, None, None);
    let workspace_accepted = decision(source, Some("pkg"), None);
    let inherited_accepted = decision(r#"{"extends":"./base"}"#, None, Some(source));
    if let Ok(serde_json::Value::Object(object)) = serde_json::from_str(source) {
        if object.contains_key("references") {
            assert!(!accepted, "references admitted");
        }
        if let Some(options) = object.get("compilerOptions") {
            if !options.is_object()
                || [
                    "moduleSuffixes",
                    "rootDirs",
                    "customConditions",
                    "allowArbitraryExtensions",
                    "rewriteRelativeImportExtensions",
                ]
                .iter()
                .any(|key| options.get(*key).is_some())
            {
                assert!(!accepted, "unsupported compiler options admitted");
            }
        }
        if object.is_empty() {
            assert!(accepted, "valid JSON rejected");
        }
    } else {
        assert!(!accepted, "invalid JSON admitted");
        assert!(!workspace_accepted, "invalid workspace JSON admitted");
        assert!(!inherited_accepted, "invalid inherited JSON admitted");
    }
    assert!(decision("{}", None, None));
    assert!(!decision("{/* comment */}", None, None));
    assert!(decision(r#"{"extends":"./base"}"#, None, Some("{}")));
    assert!(!decision(
        r#"{"extends":"./base"}"#,
        None,
        Some(r#"{"references":[]}"#)
    ));
    assert!(decision(
        r#"{"compilerOptions":{"moduleResolution":"bundler"}}"#,
        Some("pkg"),
        None
    ));
    assert!(!decision(
        r#"{"compilerOptions":{"moduleResolution":"node"}}"#,
        Some("pkg"),
        None
    ));
    assert!(!decision(
        r#"{"compilerOptions":{"module":"preserve","paths":{"pkg":["x"]}}}"#,
        Some("pkg"),
        None
    ));
});
