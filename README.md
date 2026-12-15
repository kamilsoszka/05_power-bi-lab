# Power BI Lab: Pure DAX `1702` UDFs, Dynamic SVG UIs & Automated PBIR CI

[![Validate PBIP & TMDL](https://github.com/kamilsoszka/05_power-bi-lab/actions/workflows/validate-pbip.yml/badge.svg)](https://github.com/kamilsoszka/05_power-bi-lab/actions/workflows/validate-pbip.yml)
[![CI](https://img.shields.io/badge/CI-ruff_%2B_pytest_%2B_pbip__validator-3776AB?logo=python&logoColor=white)](#automated-ci-validation)
[![Power BI](https://img.shields.io/badge/Power_BI-PBIR_%2B_TMDL_1702-F2C811?logo=powerbi&logoColor=black)](#)
[![DAX](https://img.shields.io/badge/DAX-Pure_SVG_%2B_UDFs-blue)](#)
[![Security](https://img.shields.io/badge/Security-Policy-lightgrey)](SECURITY.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A zero-database Power BI & Microsoft Fabric engineering showcase demonstrating **dynamic SVG user interfaces rendered purely in DAX**, **DAX User-Defined Functions (`compatibilityLevel: 1702`)**, **deterministic `Europe/Warsaw` (`CET`/`CEST`) timezone math**, **bookmark-free Light/Dark PBIR navigation**, and a **modular Python CI quality gate** (`ruff`, `pytest`, and a custom AST/bracket-aware PBIR & TMDL validator).

> **Why this repository stands out:** No external databases, no custom visuals from AppSource, and no duplicated Light/Dark UI markup. All layout geometry, theming, DST logic, and SVG encoding live once as reusable DAX UDFs in TMDL, verified on every push by automated unit and negative tests.

---

## Live interactive reports

| Report | Engineering & Visual Scope | Pages & Theme Switching | Canvas / SVG | Live Link |
| --- | --- | --- | --- | --- |
| **Professional Profile** | Self-contained interactive CV rendered as a DAX SVG data URI with an embedded Base64 JPEG portrait, dynamic tenure counters, and 6 shared `Profile.*` DAX UDFs. | `Professional Profile SVG Light` ↔ `Professional Profile SVG Dark` (full-canvas `actionButton` with `PageNavigation`) | `610×720` (`1000×1180` `viewBox`), mobile `324×380` | [Open in Power BI](https://app.powerbi.com/view?r=eyJrIjoiYTJlZWUxYTUtOGQxNS00ODU3LWIxNjktYzIxMDY3ZGIwZWM5IiwidCI6Ijc2NGY3ZmY0LTY2OWQtNDAwYi1iMDY0LTM4NTAyNDAxMTNiYiIsImMiOjl9) |
| **Workday Monitor** | Dynamic workday schedule tracker (`08:00–16:00`, Mon–Fri) computing live status, elapsed/remaining time, progress percentage, and Warsaw time via 4 shared `Workday.*` DAX UDFs. | `Workday Monitor SVG Light` ↔ `Workday Monitor SVG Dark` (full-canvas `actionButton` with `PageNavigation`) | `640×720` 1:1 (`640×720` `viewBox`), mobile `324×364` | [Open in Power BI](https://app.powerbi.com/view?r=eyJrIjoiMjU1NjRiMDktZDVkYS00MWU5LWJmZjYtNTRhM2EzNGUzMjJiIiwidCI6Ijc2NGY3ZmY0LTY2OWQtNDAwYi1iMDY0LTM4NTAyNDAxMTNiYiIsImMiOjl9) |

> [!WARNING]
> The links above use Power BI **Publish to web**. They require no authentication and contain only synthetic or intentionally public portfolio information. Review [SECURITY.md](SECURITY.md) before reusing or publishing modified artifacts.

---

## Architecture

```mermaid
flowchart LR
    subgraph Fabric["Microsoft Fabric Workspace: 05_power-bi-lab"]
        direction TB
        SM1["Semantic Model<br/>Professional Profile<br/>(TMDL 1702 + 6 Profile.* UDFs)"]
        REP1["PBIR Report<br/>Professional Profile<br/>(Light & Dark Pages + PageNavigation)"]
        SM2["Semantic Model<br/>Workday Monitor<br/>(TMDL 1702 + 4 Workday.* UDFs)"]
        REP2["PBIR Report<br/>Workday Monitor<br/>(Light & Dark Pages + PageNavigation)"]
        SM1 --> REP1
        SM2 --> REP2
    end

    subgraph GitHub["GitHub Repository: kamilsoszka/05_power-bi-lab"]
        REPO["main branch<br/>PBIR + TMDL + src/pbip_validator + tests"]
        CI["GitHub Actions (validate-pbip.yml)<br/>ruff + 11 pytest tests + pbip_validator"]
        REPO --> CI
    end

    Fabric <-->|"Fabric Git Integration<br/>(main, directory /)"| GitHub
    REP1 --> PUB["Power BI Service<br/>Publish to web"]
    REP2 --> PUB
```

---

## Key engineering highlights

- **Pure DAX SVG rendering without custom visuals:** Each report page renders a single native Power BI `image` visual (`sourceType: imageData`) bound to an `ImageUrl` DAX measure—eliminating third-party visual dependencies and HTML/SVG table-visual workarounds.
- **DRY architecture via `1702` DAX User-Defined Functions:** Layout geometry, theme color injection, DST offset calculation, string formatting, and SVG URL escaping live once in `definition/functions.tmdl` (documented with `///` comments and unique `lineageTag` metadata), rather than being duplicated across Light and Dark measures.
- **Zero-data disconnected helper models:** Both semantic models contain only a 1-row M query helper table (`Placeholder` column, `isHidden`) as a measure home, with Auto Date/Time explicitly disabled (`__PBI_TimeIntelligenceEnabled = 0` in `model.tmdl`).
- **Synchronized `Europe/Warsaw` DST calculation (`CET`/`CEST`):** Both **`Profile.WarsawUtcOffset`** and **`Workday.WarsawUtcOffset`** compute the last Sundays of March and October (`01:00 UTC`) directly from `UTCNOW()` to switch between `UTC+1` (`CET`) and `UTC+2` (`CEST`). In `Professional Profile`, both `CurrentDate` (`Profile.RenderSvg`) and `GeneratedTimestamp` (`Profile.WarsawTimestamp`) derive from `Profile.WarsawUtcOffset`, preventing UTC/local date drift around midnight.
- **Bookmark-free Light ↔ Dark switching:** Instead of brittle report bookmarks, each report pairs coordinated `Light` and `Dark` PBIR pages with a full-canvas transparent `actionButton` (`z = 1000` layered cleanly above the `z = 500` SVG image) wired to `PageNavigation`, backed by consistent `mobile.json` (`fit: 'Fit'`) layouts.
- **Defensive DAX hardening:**
  - `Profile.EncodeSvgDataUri` and `Workday.EncodeSvgDataUri` strictly escape `%` (`%25`) **before** `#` (`%23`), followed by `&` (`%26`), `<` (`%3C`), `>` (`%3E`), and spaces (`%20`).
  - All locale-sensitive `FORMAT(...)` calls explicitly pin `"en-US"`.
  - `Workday.RenderSvg` validates schedule bounds (`0..23` start / `1..24` end), preventing `TIME(25,0,0)` wrap-around bugs.

---

## Semantic model design

### 1. `Professional Profile`

| Object | Type | Purpose |
| --- | --- | --- |
| `'Professional Profile'` | Helper table (M query) | 1-row disconnected table (`Placeholder = "Professional Profile"`). |
| `Placeholder` | Hidden column (`string`) | Technical placeholder column (`isHidden`); excluded from report visuals. |
| `Profile.PhotoDataUri` | DAX UDF | Stores the embedded Base64 JPEG portrait data URI once for reuse across themes. |
| `Profile.FormatExperience` | DAX UDF | Dynamically formats tenure/experience durations from start dates. |
| `Profile.WarsawUtcOffset` | DAX UDF | Returns `1` (`CET`) or `2` (`CEST`) from EU DST transition Sundays in `UTC`. |
| `Profile.WarsawTimestamp` | DAX UDF | Formats `UTCNOW()` into local `Europe/Warsaw` (`CET`/`CEST`) using `Profile.WarsawUtcOffset`. |
| `Profile.EncodeSvgDataUri` | DAX UDF | Escapes raw SVG markup into `data:image/svg+xml;utf8,...` (`%25` before `%23`). |
| `Profile.RenderSvg` | DAX UDF | Shared `1000×1180` SVG card renderer accepting 28 theme palette parameters and `Profile.WarsawUtcOffset`. |
| `Professional Profile SVG Light` | Measure (`ImageUrl`) | Supplies Light theme palette variables to `Profile.RenderSvg`. |
| `Professional Profile SVG Dark` | Measure (`ImageUrl`) | Supplies Dark theme palette variables to `Profile.RenderSvg`. |

### 2. `Workday Monitor`

| Object | Type | Purpose |
| --- | --- | --- |
| `'Workday Monitor'` | Helper table (M query) | 1-row disconnected table (`Placeholder = "Workday Monitor"`). |
| `Placeholder` | Hidden column (`string`) | Technical placeholder column (`isHidden`); excluded from report visuals. |
| `Workday.WarsawUtcOffset` | DAX UDF | Returns `1` (`CET`) or `2` (`CEST`) from EU DST transition Sundays in `UTC`. |
| `Workday.FormatHms` | DAX UDF | Formats non-negative seconds as `HH:MM:SS`. |
| `Workday.EncodeSvgDataUri` | DAX UDF | Escapes raw SVG markup into `data:image/svg+xml;utf8,...` (`%25` before `%23`). |
| `Workday.RenderSvg` | DAX UDF | Shared `640×720` SVG renderer `(isDark, workStartHour, workEndHour)` with `0..23` / `1..24` hour bounds validation. |
| `Workday Monitor SVG Light` | Measure (`ImageUrl`) | Calls `Workday.RenderSvg ( FALSE (), 8, 16 )`. |
| `Workday Monitor SVG Dark` | Measure (`ImageUrl`) | Calls `Workday.RenderSvg ( TRUE (), 8, 16 )`. |

Default schedule passed by both `Workday Monitor` measures:

```text
Work start: 08:00
Work end:   16:00
Time zone:  Europe/Warsaw (CET UTC+1 / CEST UTC+2)
Workdays:   Monday to Friday
```

---

## Automated CI validation

Every push or pull request to `main` (and manual `workflow_dispatch`) triggers [`.github/workflows/validate-pbip.yml`](.github/workflows/validate-pbip.yml), executing linting, unit/negative tests, and custom PBIR/TMDL validation via [`src/pbip_validator/`](src/pbip_validator/) and [`tests/test_validator.py`](tests/test_validator.py):

```bash
ruff check src tests
pytest
python -m pbip_validator --root .
```

The validator suite (covered by **11 positive and negative `pytest` tests**) enforces:

1. **JSON & PBIR cross-artifact integrity:** valid JSON across `.json`, `.pbir`, `.pbism`, and `.platform`; required PBIR files; valid `datasetReference.byPath` targets; valid `pageOrder` and `activePageName`; verified `PageNavigation` target page IDs; and cross-checked `visual.json` `Measure` references against the linked SemanticModel `.tmdl`.
2. **TMDL & `1702` UDF structure:** required files (`database.tmdl`, `model.tmdl`, `functions.tmdl`); `compatibilityLevel: 1702`; matching `tables/<Table>.tmdl` files for every `ref table`; balanced `` ``` `` code fences; and unique `lineageTag` identifiers per model.
3. **DAX SVG & locale safety:** shared `<svg` markup restricted to `functions.tmdl` (zero inline `<svg` inside `definition/tables/*.tmdl`); `"en-US"` culture pinning inside balanced parenthesis-parsed `FORMAT(...)` calls; and required SVG escape tokens (`%25`, `%23`, `%26`, `%3C`, `%3E`, `%20`) with `%25` encoded strictly before `%23`.
4. **Secret hygiene:** scans `.py`, `.tmdl`, `.json`, `.md`, `.yml`, `.yaml`, `.pbir`, `.pbism`, and `.toml` files for hardcoded 3-part JWT tokens (`eyJ...`).

---

## Repository structure

```text
05_power-bi-lab/
├── .github/
│   └── workflows/
│       └── validate-pbip.yml              # CI: ruff check, pytest, and pbip_validator
├── Professional Profile.Report/
│   ├── .platform
│   ├── definition.pbir                    # References ../Professional Profile.SemanticModel via byPath
│   ├── StaticResources/
│   │   └── SharedResources/
│   │       ├── BaseThemes/Fluent2-CY26SU09.json
│   │       └── BuiltInThemes/Divergent.json
│   └── definition/
│       ├── report.json
│       ├── version.json
│       └── pages/
│           ├── pages.json
│           ├── 3934142a36087c92eced/      # Page: Professional Profile SVG Light (610x720 + mobile.json)
│           └── dfac04470c411ade6396/      # Page: Professional Profile SVG Dark (610x720 + mobile.json)
├── Professional Profile.SemanticModel/
│   ├── .platform
│   ├── definition.pbism                   # Semantic model definition v4.2
│   └── definition/
│       ├── database.tmdl                  # compatibilityLevel: 1702
│       ├── model.tmdl                     # culture: en-US, __PBI_TimeIntelligenceEnabled = 0
│       ├── functions.tmdl                 # 6 Profile.* DAX UDFs + embedded Base64 photo URI
│       └── tables/
│           └── Professional Profile.tmdl  # Helper table + SVG Light / SVG Dark measures
├── Workday Monitor.Report/
│   ├── .platform
│   ├── definition.pbir                    # References ../Workday Monitor.SemanticModel via byPath
│   ├── StaticResources/
│   │   └── SharedResources/
│   │       ├── BaseThemes/Fluent2-CY26SU09.json
│   │       └── BuiltInThemes/Divergent.json
│   └── definition/
│       ├── report.json
│       ├── version.json
│       └── pages/
│           ├── pages.json
│           ├── 74a1ea0252d733a76478/      # Page: Workday Monitor SVG Light (640x720 + mobile.json)
│           └── 89207809e24b38c8edb2/      # Page: Workday Monitor SVG Dark (640x720 + mobile.json)
├── Workday Monitor.SemanticModel/
│   ├── .platform
│   ├── definition.pbism                   # Semantic model definition v4.2
│   └── definition/
│       ├── database.tmdl                  # compatibilityLevel: 1702
│       ├── model.tmdl                     # culture: en-US, __PBI_TimeIntelligenceEnabled = 0
│       ├── functions.tmdl                 # 4 Workday.* DAX UDFs (640x720 SVG viewBox)
│       └── tables/
│           └── Workday Monitor.tmdl       # Helper table + SVG Light / SVG Dark measures
├── src/
│   └── pbip_validator/                    # Modular Python PBIR & TMDL validation package
├── tests/
│   └── test_validator.py                  # 11 positive & negative pytest cases
├── .gitignore
├── LICENSE
├── pyproject.toml
├── README.md
└── SECURITY.md
```

> [!NOTE]
> In Git, both `definition.pbir` files use `datasetReference.byPath` (`../<Model>.SemanticModel`). Inside a connected Microsoft Fabric Workspace, Fabric resolves `definition.pbir` to `datasetReference.byConnection` pointing to the workspace semantic model ID while keeping Git sync clean.

---

## Restore to a Microsoft Fabric Workspace via Git

This repository intentionally omits a top-level `.pbip` launcher file because artifacts sync directly via Microsoft Fabric Git Integration (`directoryName: "/"`).

1. Create or open a Fabric-enabled workspace (`Workspace Admin` role required).
2. Open **Workspace settings** → **Git integration** → **GitHub**.
3. Connect to `kamilsoszka/05_power-bi-lab`, branch `main`, directory `/`.
4. Open **Source control** and click **Update all**.
5. Verify the workspace contains all 4 items:
   - `Professional Profile` (`Report` & `SemanticModel`)
   - `Workday Monitor` (`Report` & `SemanticModel`)
6. Refresh both semantic models and verify `Light` ↔ `Dark` full-canvas page navigation on desktop and mobile.

---

## Known boundaries

- `UTCNOW()` reflects DAX query/refresh evaluation time rather than a continuously ticking client-side JavaScript clock.
- Desktop pages match their SVG `viewBox` aspect ratios (`Professional Profile`: `1000×1180` inside `610×720`; `Workday Monitor`: `640×720` inside `640×720`), with mobile layouts configured in `mobile.json` (`324×380` and `324×364`, `fit: 'Fit'`).
- Embedding the portrait JPEG as Base64 inside `Profile.PhotoDataUri` removes external image-hosting dependencies at the cost of a larger `functions.tmdl` (`~34 KB`).
- `Publish to web` embed codes are Power BI Service artifacts managed independently of Git integration.

## Security and privacy

See [SECURITY.md](SECURITY.md) for public data disclosure policy and private vulnerability reporting guidelines.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
