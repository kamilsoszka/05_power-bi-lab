from __future__ import annotations

import json
from pathlib import Path

from pbip_validator.validator import main, validate_repository

REPO_ROOT = Path(__file__).resolve().parents[1]


def _build_valid_project(root: Path) -> tuple[Path, Path]:
    model = root / "Sample.SemanticModel"
    report = root / "Sample.Report"

    (model / "definition" / "tables").mkdir(parents=True)
    (report / "definition" / "pages" / "page1" / "visuals" / "vis1").mkdir(parents=True)
    (report / "definition" / "pages" / "page1" / "visuals" / "vis2").mkdir(parents=True)
    (report / "definition" / "pages" / "page2").mkdir(parents=True)

    (model / ".platform").write_text('{"config": {"logicalId": "m1"}}', encoding="utf-8")
    (model / "definition.pbism").write_text('{"version": "4.2"}', encoding="utf-8")
    (model / "definition" / "database.tmdl").write_text(
        "database\n\tcompatibilityLevel: 1702\n", encoding="utf-8"
    )
    (model / "definition" / "model.tmdl").write_text(
        "model Model\n\tculture: en-US\n\nref table 'Sample'\n", encoding="utf-8"
    )
    (model / "definition" / "functions.tmdl").write_text(
        """function 'Sample.Encode' =
\t(svg : STRING) =>
\t\tSUBSTITUTE(SUBSTITUTE(SUBSTITUTE(SUBSTITUTE(SUBSTITUTE(SUBSTITUTE(
\t\t\tsvg, "%", "%25"), "#", "%23"), "&", "%26"), "<", "%3C"), ">", "%3E"), " ", "%20")
\tlineageTag: 11111111-1111-1111-1111-111111111101

function 'Sample.Render' =
\t() =>
\t\tVAR Ts = FORMAT ( UTCNOW (), "dd MMM yyyy HH:mm:ss", "en-US" )
\t\tVAR Hms = FORMAT ( 5, "00" )
\t\tRETURN Sample.Encode ( "<svg>" & Ts & Hms & "</svg>" )
\tlineageTag: 11111111-1111-1111-1111-111111111102
""",
        encoding="utf-8",
    )
    (model / "definition" / "tables" / "Sample.tmdl").write_text(
        """table 'Sample'
\tlineageTag: 11111111-1111-1111-1111-111111111103

\tmeasure 'Sample SVG' = Sample.Render ()
\t\tlineageTag: 11111111-1111-1111-1111-111111111104
\t\tdataCategory: ImageUrl
""",
        encoding="utf-8",
    )

    (report / ".platform").write_text('{"config": {"logicalId": "r1"}}', encoding="utf-8")
    (report / "definition.pbir").write_text(
        json.dumps({"datasetReference": {"byPath": {"path": "../Sample.SemanticModel"}}}),
        encoding="utf-8",
    )
    (report / "definition" / "report.json").write_text("{}", encoding="utf-8")
    (report / "definition" / "version.json").write_text('{"version": "2.0.0"}', encoding="utf-8")
    (report / "definition" / "pages" / "pages.json").write_text(
        json.dumps({"pageOrder": ["page1", "page2"], "activePageName": "page1"}),
        encoding="utf-8",
    )
    (report / "definition" / "pages" / "page1" / "page.json").write_text(
        '{"name": "page1"}', encoding="utf-8"
    )
    (report / "definition" / "pages" / "page2" / "page.json").write_text(
        '{"name": "page2"}', encoding="utf-8"
    )
    (report / "definition" / "pages" / "page1" / "visuals" / "vis1" / "visual.json").write_text(
        json.dumps(
            {
                "visual": {
                    "visualType": "image",
                    "objects": {
                        "image": [
                            {
                                "properties": {
                                    "sourceField": {
                                        "expr": {
                                            "Measure": {
                                                "Expression": {"SourceRef": {"Entity": "Sample"}},
                                                "Property": "Sample SVG",
                                            }
                                        }
                                    }
                                }
                            }
                        ]
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    (report / "definition" / "pages" / "page1" / "visuals" / "vis2" / "visual.json").write_text(
        json.dumps(
            {
                "visual": {
                    "visualType": "actionButton",
                    "visualContainerObjects": {
                        "visualLink": [
                            {
                                "properties": {
                                    "type": {"expr": {"Literal": {"Value": "'PageNavigation'"}}},
                                    "navigationSection": {
                                        "expr": {"Literal": {"Value": "'page2'"}}
                                    },
                                }
                            }
                        ]
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    return model, report


def test_real_repository_passes() -> None:
    result = validate_repository(REPO_ROOT)
    assert result.errors == []
    assert len(result.reports) == 2
    assert len(result.models) == 2


def test_minimal_valid_synthetic_project_passes(tmp_path: Path) -> None:
    _build_valid_project(tmp_path)
    result = validate_repository(tmp_path)
    assert result.is_valid
    assert main(["--root", str(tmp_path)]) == 0


def test_detects_wrong_svg_escape_order(tmp_path: Path) -> None:
    model, _ = _build_valid_project(tmp_path)
    fn_file = model / "definition" / "functions.tmdl"
    updated = (
        fn_file.read_text(encoding="utf-8")
        .replace('"%25"', '"%23_first"')
        .replace('"%23"', '"%25"')
    )
    fn_file.write_text(updated, encoding="utf-8")
    result = validate_repository(tmp_path)
    assert any("%25 must be encoded before %23" in e for e in result.errors)


def test_detects_locale_sensitive_format_without_en_us(tmp_path: Path) -> None:
    model, _ = _build_valid_project(tmp_path)
    fn_file = model / "definition" / "functions.tmdl"
    fn_file.write_text(
        fn_file.read_text(encoding="utf-8").replace(', "en-US"', ""),
        encoding="utf-8",
    )
    result = validate_repository(tmp_path)
    assert any("Locale-sensitive FORMAT()" in e for e in result.errors)


def test_detects_inline_svg_in_table_measure(tmp_path: Path) -> None:
    model, _ = _build_valid_project(tmp_path)
    tbl = model / "definition" / "tables" / "Sample.tmdl"
    tbl.write_text(tbl.read_text(encoding="utf-8") + '\t\t// "<svg>"\n', encoding="utf-8")
    result = validate_repository(tmp_path)
    assert any("Inline <svg found" in e for e in result.errors)


def test_detects_broken_page_navigation_target(tmp_path: Path) -> None:
    _, report = _build_valid_project(tmp_path)
    vis2 = report / "definition" / "pages" / "page1" / "visuals" / "vis2" / "visual.json"
    vis2.write_text(
        vis2.read_text(encoding="utf-8").replace("'page2'", "'missing_page'"),
        encoding="utf-8",
    )
    result = validate_repository(tmp_path)
    assert any("Broken PageNavigation target" in e for e in result.errors)


def test_detects_missing_referenced_measure_in_visual(tmp_path: Path) -> None:
    _, report = _build_valid_project(tmp_path)
    vis1 = report / "definition" / "pages" / "page1" / "visuals" / "vis1" / "visual.json"
    vis1.write_text(
        vis1.read_text(encoding="utf-8").replace("Sample SVG", "Nonexistent Measure"),
        encoding="utf-8",
    )
    result = validate_repository(tmp_path)
    assert any("references missing measure" in e for e in result.errors)


def test_detects_duplicate_lineage_tag(tmp_path: Path) -> None:
    model, _ = _build_valid_project(tmp_path)
    tbl = model / "definition" / "tables" / "Sample.tmdl"
    tbl.write_text(
        tbl.read_text(encoding="utf-8").replace(
            "11111111-1111-1111-1111-111111111104",
            "11111111-1111-1111-1111-111111111103",
        ),
        encoding="utf-8",
    )
    result = validate_repository(tmp_path)
    assert any("Duplicate lineageTag" in e for e in result.errors)


def test_detects_wrong_compatibility_level(tmp_path: Path) -> None:
    model, _ = _build_valid_project(tmp_path)
    (model / "definition" / "database.tmdl").write_text(
        "database\n\tcompatibilityLevel: 1600\n", encoding="utf-8"
    )
    result = validate_repository(tmp_path)
    assert any("compatibilityLevel: 1702" in e for e in result.errors)


def test_detects_broken_by_path(tmp_path: Path) -> None:
    _, report = _build_valid_project(tmp_path)
    (report / "definition.pbir").write_text(
        json.dumps({"datasetReference": {"byPath": {"path": "../Missing.SemanticModel"}}}),
        encoding="utf-8",
    )
    result = validate_repository(tmp_path)
    assert any("Broken datasetReference.byPath" in e for e in result.errors)


def test_detects_hardcoded_jwt_in_yaml(tmp_path: Path) -> None:
    _build_valid_project(tmp_path)
    wf = tmp_path / "secret.yml"
    wf.write_text(
        "token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IlRlc3QifQ."
        "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c\n",
        encoding="utf-8",
    )
    result = validate_repository(tmp_path)
    assert any("Hardcoded JWT detected" in e for e in result.errors)
