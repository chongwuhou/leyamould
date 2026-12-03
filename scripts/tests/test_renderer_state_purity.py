from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_renderer_state_domains_are_pure_composers():
    for name in ("renderer_state_catalog_state.py", "renderer_state_content_snapshot.py"):
        source = (ROOT / name).read_text(encoding="utf-8")
        assert "def configure(" not in source, name
        assert "global " not in source, name


def test_state_assembly_has_no_runtime_rebinding_or_in_place_text_mutation():
    source = (ROOT / "renderer_state_assembly.py").read_text(encoding="utf-8")
    assert "_catalog_domain.configure" not in source
    assert "_content.configure" not in source
    assert 'TEXT["en"].update' not in source
    assert "english_overrides=" in source
