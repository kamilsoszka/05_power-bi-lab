from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

JSON_SUFFIXES = {".json", ".pbir", ".pbism", ".platform"}
SECRET_SCAN_SUFFIXES = {
    ".py",
    ".tmdl",
    ".json",
    ".md",
    ".yml",
    ".yaml",
    ".pbir",
    ".pbism",
    ".toml",
}
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
REQUIRED_SVG_TOKENS = ("%25", "%23", "%26", "%3C", "%3E", "%20")
JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}")
LINEAGE_TAG_RE = re.compile(r"(?m)^\s*lineageTag:\s*([0-9a-fA-F-]+)\s*$")
REF_TABLE_RE = re.compile(r"(?m)^ref table\s+(.+?)\s*$")
MEASURE_DEF_RE = re.compile(r"(?m)^\s*measure\s+(?:'([^']+)'|([^\s=]+))\s*=")
INVARIANT_FORMAT_RE = re.compile(r',\s*"(?:0+|HH:mm(?::ss)?)"\s*\)$')


@dataclass
class ValidationResult:
    reports: list[Path] = field(default_factory=list)
    models: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def _strip_dax_literal(value: str | None) -> str | None:
    if not isinstance(value, str):
        return None
    if len(value) >= 2 and value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    return value


def extract_format_calls(text: str) -> list[str]:
    """Extract balanced FORMAT(...) calls from DAX text, respecting string literals."""
    calls: list[str] = []
    for match in re.finditer(r"\bFORMAT\s*\(", text):
        start = match.start()
        idx = match.end() - 1
        depth = 0
        in_string = False
        while idx < len(text):
            ch = text[idx]
            if ch == '"':
                if in_string and idx + 1 < len(text) and text[idx + 1] == '"':
                    idx += 2
                    continue
                in_string = not in_string
            elif not in_string:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        calls.append(text[start : idx + 1])
                        break
            idx += 1
    return calls


def _iter_measure_refs(obj: object) -> Iterable[tuple[str, str]]:
    if isinstance(obj, dict):
        measure = obj.get("Measure")
        if isinstance(measure, dict):
            prop = measure.get("Property")
            entity = measure.get("Expression", {}).get("SourceRef", {}).get("Entity")
            if isinstance(entity, str) and isinstance(prop, str):
                yield entity, prop
        for val in obj.values():
            yield from _iter_measure_refs(val)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_measure_refs(item)


def _collect_model_measures(model_dir: Path) -> dict[str, set[str]]:
    measures_by_table: dict[str, set[str]] = {}
    tables_dir = model_dir / "definition" / "tables"
    if not tables_dir.is_dir():
        return measures_by_table
    for tbl_file in sorted(tables_dir.glob("*.tmdl")):
        table_name = tbl_file.stem
        txt = _read_text(tbl_file)
        found = {m.group(1) or m.group(2) for m in MEASURE_DEF_RE.finditer(txt)}
        measures_by_table[table_name] = found
    return measures_by_table


def _validate_report(
    rep: Path,
    model_measures_cache: dict[Path, dict[str, set[str]]],
    errors: list[str],
) -> None:
    required_files = (
        ".platform",
        "definition.pbir",
        "definition/report.json",
        "definition/version.json",
        "definition/pages/pages.json",
    )
    for req in required_files:
        if not (rep / req).is_file():
            errors.append(f"Missing PBIR file: {rep / req}")

    pbir_path = rep / "definition.pbir"
    linked_model: Path | None = None
    if pbir_path.is_file():
        try:
            pbir = json.loads(_read_text(pbir_path))
            by_path = pbir.get("datasetReference", {}).get("byPath", {}).get("path")
            if by_path:
                candidate = (rep / by_path).resolve()
                if not candidate.is_dir():
                    errors.append(
                        f"Broken datasetReference.byPath in {pbir_path}: {by_path}"
                    )
                else:
                    linked_model = candidate
        except Exception as exc:
            errors.append(f"Cannot inspect {pbir_path}: {exc}")

    pages_file = rep / "definition" / "pages" / "pages.json"
    if not pages_file.is_file():
        return

    try:
        pages_meta = json.loads(_read_text(pages_file))
    except Exception:
        return

    page_order = pages_meta.get("pageOrder", [])
    page_ids = set(page_order)
    active_page = pages_meta.get("activePageName")
    if active_page and active_page not in page_ids:
        errors.append(
            f"activePageName '{active_page}' is not in pageOrder in {pages_file}"
        )

    for pid in page_order:
        page_dir = rep / "definition" / "pages" / pid
        if not (page_dir / "page.json").is_file():
            errors.append(f"Missing page.json for {pid} in {rep}")
            continue

        visuals_dir = page_dir / "visuals"
        if not visuals_dir.is_dir():
            continue

        for visual_file in sorted(visuals_dir.glob("*/visual.json")):
            try:
                vis_data = json.loads(_read_text(visual_file))
            except Exception:
                continue

            links = (
                vis_data.get("visual", {})
                .get("visualContainerObjects", {})
                .get("visualLink", [])
            )
            for link in links:
                props = link.get("properties", {})
                link_type = _strip_dax_literal(
                    props.get("type", {}).get("expr", {}).get("Literal", {}).get("Value")
                )
                target_page = _strip_dax_literal(
                    props.get("navigationSection", {})
                    .get("expr", {})
                    .get("Literal", {})
                    .get("Value")
                )
                if link_type == "PageNavigation" and target_page not in page_ids:
                    errors.append(
                        f"Broken PageNavigation target '{target_page}' in {visual_file}"
                    )

            if linked_model is not None and linked_model in model_measures_cache:
                measures_map = model_measures_cache[linked_model]
                for entity, prop in _iter_measure_refs(vis_data):
                    if entity not in measures_map or prop not in measures_map[entity]:
                        errors.append(
                            f"Visual {visual_file} references missing measure "
                            f"'{entity}'[{prop}] in {linked_model.name}"
                        )


def _validate_model(mod: Path, errors: list[str]) -> None:
    required_files = (
        ".platform",
        "definition.pbism",
        "definition/database.tmdl",
        "definition/model.tmdl",
        "definition/functions.tmdl",
    )
    for req in required_files:
        if not (mod / req).is_file():
            errors.append(f"Missing TMDL file: {mod / req}")

    db_file = mod / "definition" / "database.tmdl"
    if db_file.is_file() and "compatibilityLevel: 1702" not in _read_text(db_file):
        errors.append(f"{db_file} must use compatibilityLevel: 1702")

    model_file = mod / "definition" / "model.tmdl"
    if model_file.is_file():
        model_text = _read_text(model_file)
        for m in REF_TABLE_RE.finditer(model_text):
            tname = m.group(1).strip().strip("'")
            if not (mod / "definition" / "tables" / f"{tname}.tmdl").is_file():
                errors.append(f"Missing table TMDL for ref table '{tname}' in {mod}")

    seen_tags: dict[str, Path] = {}
    def_dir = mod / "definition"
    if def_dir.is_dir():
        for tf in sorted(def_dir.rglob("*.tmdl")):
            txt = _read_text(tf)
            if txt.count("```") % 2 != 0:
                errors.append(f"Unbalanced ``` block in {tf}")
            for tag_match in LINEAGE_TAG_RE.finditer(txt):
                tag = tag_match.group(1).lower()
                if tag in seen_tags:
                    errors.append(
                        f"Duplicate lineageTag '{tag}' in {tf} (already in {seen_tags[tag]})"
                    )
                else:
                    seen_tags[tag] = tf

    fn_file = mod / "definition" / "functions.tmdl"
    if fn_file.is_file():
        fn_text = _read_text(fn_file)
        if "<svg" not in fn_text:
            errors.append(f"Expected shared <svg> renderer in {fn_file}")

        for call in extract_format_calls(fn_text):
            compact = " ".join(call.split())
            if '"en-US"' not in compact and not INVARIANT_FORMAT_RE.search(compact):
                errors.append(
                    f'Locale-sensitive FORMAT() without "en-US" in {fn_file}: {compact}'
                )

        for token in REQUIRED_SVG_TOKENS:
            if token not in fn_text:
                errors.append(f"Missing SVG encoding token {token} in {fn_file}")

        if (
            "%25" in fn_text
            and "%23" in fn_text
            and fn_text.index("%25") > fn_text.index("%23")
        ):
            errors.append(f"%25 must be encoded before %23 in {fn_file}")

    tables_dir = mod / "definition" / "tables"
    if tables_dir.is_dir():
        for tbl in sorted(tables_dir.glob("*.tmdl")):
            if "<svg" in _read_text(tbl):
                errors.append(
                    f"Inline <svg found in {tbl}; move SVG rendering to functions.tmdl"
                )


def validate_repository(root: Path) -> ValidationResult:
    root = root.resolve()
    reports = sorted(p for p in root.glob("*.Report") if p.is_dir())
    models = sorted(p for p in root.glob("*.SemanticModel") if p.is_dir())
    errors: list[str] = []

    if not reports or not models:
        errors.append("Missing *.Report or *.SemanticModel directories.")

    for base in reports + models:
        for jf in sorted(base.rglob("*")):
            if jf.is_file() and jf.suffix.lower() in JSON_SUFFIXES:
                try:
                    json.loads(_read_text(jf))
                except Exception as exc:
                    errors.append(f"Invalid JSON in {jf}: {exc}")

    model_measures_cache = {mod.resolve(): _collect_model_measures(mod) for mod in models}

    for mod in models:
        _validate_model(mod, errors)

    for rep in reports:
        _validate_report(rep, model_measures_cache, errors)

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SECRET_SCAN_SUFFIXES:
            content = path.read_text(encoding="utf-8", errors="ignore")
            if JWT_RE.search(content):
                errors.append(f"Hardcoded JWT detected in {path}")

    return ValidationResult(reports=reports, models=models, errors=errors)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate PBIR and TMDL 1702 repository.")
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root path")
    args = parser.parse_args(argv)

    result = validate_repository(args.root)
    if not result.is_valid:
        print("\n".join(f"ERROR: {err}" for err in result.errors))
        return 1

    print(
        f"OK: validated {len(result.reports)} reports and "
        f"{len(result.models)} semantic models."
    )
    return 0
