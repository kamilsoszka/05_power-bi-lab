# Power BI Lab: Advanced DAX and Dynamic SVG Visualizations

[![Validate PBIP & TMDL](https://github.com/kamilsoszka/05_power-bi-lab/actions/workflows/validate-pbip.yml/badge.svg)](https://github.com/kamilsoszka/05_power-bi-lab/actions/workflows/validate-pbip.yml)
[![Power BI](https://img.shields.io/badge/Power_BI-PBIR_%2B_TMDL_1702-F2C811?logo=powerbi&logoColor=black)](#)
[![DAX](https://img.shields.io/badge/DAX-SVG_Data_URIs_%2B_UDFs-blue)](#)
[![Security](https://img.shields.io/badge/Security-Policy-lightgrey)](SECURITY.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Power BI and Microsoft Fabric portfolio repository showcasing dynamic SVG user interfaces rendered purely in DAX, DAX User-Defined Functions (`compatibilityLevel: 1702`), automated Europe/Warsaw CET/CEST timezone calculation, coordinated Light and Dark report pages, PBIR + TMDL source control, and automated GitHub Actions validation.

## Live interactive reports

| Report | Description | Pages & Navigation | Live link |
| --- | --- | --- | --- |
| **Professional Profile** | Self-contained interactive CV rendered as a DAX SVG data URI with an embedded Base64 JPEG portrait, dynamic experience counters, and shared `Profile.*` DAX UDFs. | `Professional Profile SVG Light` ↔ `Professional Profile SVG Dark` (full-canvas `actionButton` with `PageNavigation`) | [Open in Power BI](https://app.powerbi.com/view?r=eyJrIjoiYTJlZWUxYTUtOGQxNS00ODU3LWIxNjktYzIxMDY3ZGIwZWM5IiwidCI6Ijc2NGY3ZmY0LTY2OWQtNDAwYi1iMDY0LTM4NTAyNDAxMTNiYiIsImMiOjl9) |
| **Workday Monitor** | Dynamic workday schedule tracker (`08:00–16:00`, Mon–Fri) displaying current status, elapsed/remaining time, progress percentage, and Europe/Warsaw time via shared `Workday.*` DAX UDFs. | `Workday Monitor SVG Light` ↔ `Workday Monitor SVG Dark` (full-canvas `actionButton` with `PageNavigation`) | [Open in Power BI](https://app.powerbi.com/view?r=eyJrIjoiMjU1NjRiMDktZDVkYS00MWU5LWJmZjYtNTRhM2EzNGUzMjJiIiwidCI6Ijc2NGY3ZmY0LTY2OWQtNDAwYi1iMDY0LTM4NTAyNDAxMTNiYiIsImMiOjl9) |

> [!WARNING]
> The links above use Power BI **Publish to web**. They require no authentication and contain only synthetic or intentionally public portfolio information. See [SECURITY.md](SECURITY.md) before reusing or publishing modified artifacts.

## Architecture

```mermaid
flowchart LR
    subgraph Fabric["Microsoft Fabric Workspace: 05_power-bi-lab"]
        direction TB
        SM1["Semantic Model<br/>Professional Profile<br/>(TMDL 1702 + Profile.* UDFs)"]
        REP1["PBIR Report<br/>Professional Profile<br/>(Light & Dark Pages + PageNavigation)"]
        SM2["Semantic Model<br/>Workday Monitor<br/>(TMDL 1702 + Workday.* UDFs)"]
        REP2["PBIR Report<br/>Workday Monitor<br/>(Light & Dark Pages + PageNavigation)"]
        SM1 --> REP1
        SM2 --> REP2
    end

    subgraph GitHub["GitHub Repository: kamilsoszka/05_power-bi-lab"]
        REPO["main branch<br/>PBIR + TMDL + SECURITY.md"]
        CI["GitHub Actions<br/>validate-pbip.yml"]
        REPO --> CI
    end

    Fabric <-->|"Fabric Git Integration<br/>(main, directory /)"| GitHub
    REP1 --> PUB["Power BI Service<br/>Publish to web"]
    REP2 --> PUB
```

## Project highlights

- **Pure DAX SVG rendering without custom visuals**: Each report page renders a single native Power BI `image` visual (`sourceType: imageData`) bound to a DAX measure with `dataCategory: ImageUrl`.
- **Shared DAX User-Defined Functions (`compatibilityLevel: 1702`)**: Layout geometry, timezone math, string formatting, and SVG URL escaping live once in `definition/functions.tmdl` instead of being duplicated across Light and Dark measures.
- **Zero-data technical helper tables**: Both semantic models use a single disconnected 1-row Power Query helper table (`Placeholder` column, hidden from report view) solely as a home table for measures.
- **Coordinated Light & Dark page switching**: Instead of bookmarks, each report defines coordinated `Light` and `Dark` pages (`610×720` for `Professional Profile`, `640×720` for `Workday Monitor`) with a transparent full-canvas `actionButton` (`z`-ordered above the image) configured with `PageNavigation` and mobile layout metadata (`mobile.json`).
- **Europe/Warsaw DST awareness**: Both `Profile.WarsawTimestamp` and `Workday.WarsawUtcOffset` compute the last Sunday of March and October (`01:00 UTC`) from `UTCNOW()` to switch between `CET (UTC+1)` and `CEST (UTC+2)`.
- **Safe SVG data URI encoding**: `Profile.EncodeSvgDataUri` and `Workday.EncodeSvgDataUri` escape `%` (`%25`) before `#` (`%23`), followed by `&` (`%26`), `<` (`%3C`), `>` (`%3E`), and spaces (`%20`).

## Repository structure

```text
05_power-bi-lab/
├── .github/
│   └── workflows/
│       └── validate-pbip.yml              # Runs ruff, pytest, and pbip_validator CI checks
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
│       ├── model.tmdl                     # culture: en-US, ref table 'Professional Profile'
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
│       ├── model.tmdl                     # culture: en-US, ref table 'Workday Monitor'
│       ├── functions.tmdl                 # 4 Workday.* DAX UDFs (640x720 SVG viewBox)
│       └── tables/
│           └── Workday Monitor.tmdl       # Helper table + SVG Light / SVG Dark measures
├── src/
│   └── pbip_validator/                    # Modular PBIR & TMDL validation package
├── tests/
│   └── test_validator.py                  # Unit & negative-case pytest suite
├── .gitignore
├── LICENSE
├── pyproject.toml
├── README.md
└── SECURITY.md
```

> [!NOTE]
> In Git, both `definition.pbir` files use `datasetReference.byPath` (`../<Model>.SemanticModel`). Inside a connected Microsoft Fabric Workspace, Fabric resolves `definition.pbir` to `datasetReference.byConnection` pointing to the workspace semantic model ID while keeping Git sync clean.

## Semantic model design

### 1. `Professional Profile`

| Object | Type | Purpose |
| --- | --- | --- |
| `'Professional Profile'` | Helper table (M query) | 1-row disconnected table (`Placeholder = "Professional Profile"`). |
| `Placeholder` | Hidden column (`string`) | Technical placeholder column (`isHidden`); not exposed to visuals. |
| `Profile.PhotoDataUri` | DAX UDF | Returns the embedded Base64 JPEG data URI once for reuse across themes. |
| `Profile.FormatExperience` | DAX UDF | Formats tenure/experience durations dynamically from start dates. |
| `Profile.WarsawUtcOffset` | DAX UDF | Returns `1` (CET) or `2` (CEST) based on EU DST transition Sundays in `UTC`. |
| `Profile.WarsawTimestamp` | DAX UDF | Formats `UTCNOW()` in `Europe/Warsaw` (`CET`/`CEST`). |
| `Profile.EncodeSvgDataUri` | DAX UDF | URL-encodes SVG markup into `data:image/svg+xml;utf8,...`. |
| `Profile.RenderSvg` | DAX UDF | Shared SVG card renderer accepting 28 theme color parameters. |
| `Professional Profile SVG Light` | Measure (`ImageUrl`) | Supplies Light theme palette variables to `Profile.RenderSvg`. |
| `Professional Profile SVG Dark` | Measure (`ImageUrl`) | Supplies Dark theme palette variables to `Profile.RenderSvg`. |

### 2. `Workday Monitor`

| Object | Type | Purpose |
| --- | --- | --- |
| `'Workday Monitor'` | Helper table (M query) | 1-row disconnected table (`Placeholder = "Workday Monitor"`). |
| `Placeholder` | Hidden column (`string`) | Technical placeholder column (`isHidden`); not exposed to visuals. |
| `Workday.WarsawUtcOffset` | DAX UDF | Returns `1` (CET) or `2` (CEST) based on EU DST transition Sundays in `UTC`. |
| `Workday.FormatHms` | DAX UDF | Formats non-negative seconds as `HH:MM:SS`. |
| `Workday.EncodeSvgDataUri` | DAX UDF | URL-encodes SVG markup into `data:image/svg+xml;utf8,...`. |
| `Workday.RenderSvg` | DAX UDF | Shared `640×720` SVG renderer `(isDark, workStartHour, workEndHour)`. |
| `Workday Monitor SVG Light` | Measure (`ImageUrl`) | Calls `Workday.RenderSvg ( FALSE (), 8, 16 )`. |
| `Workday Monitor SVG Dark` | Measure (`ImageUrl`) | Calls `Workday.RenderSvg ( TRUE (), 8, 16 )`. |

Default schedule passed by both `Workday Monitor` measures:

```text
Work start: 08:00
Work end:   16:00
Time zone:  Europe/Warsaw (CET UTC+1 / CEST UTC+2)
Workdays:   Monday to Friday
```

## Automated CI validation

Every push or pull request to `main` (and manual `workflow_dispatch`) triggers [`.github/workflows/validate-pbip.yml`](.github/workflows/validate-pbip.yml), which runs `ruff check`, `pytest`, and `python -m pbip_validator --root .` using [`src/pbip_validator`](src/pbip_validator/validator.py) and [`tests/test_validator.py`](tests/test_validator.py):

1. **JSON & PBIR integrity**: valid JSON across `.json`, `.pbir`, `.pbism`, and `.platform`; required PBIR files; valid `datasetReference.byPath` targets; valid `pageOrder` and `activePageName`; verified `PageNavigation` target IDs and visual `Measure` references against the linked SemanticModel.
2. **TMDL & `1702` UDF structure**: required TMDL files (`database.tmdl`, `model.tmdl`, `functions.tmdl`); `compatibilityLevel: 1702`; matching `tables/<Table>.tmdl` files for every `ref table`; balanced ```` ``` ```` blocks; unique `lineageTag` identifiers within each model.
3. **DAX SVG & locale rules**: shared `<svg` inside `functions.tmdl` and zero inline `<svg` inside `definition/tables/*.tmdl`; `"en-US"` culture enforcement on locale-sensitive balanced `FORMAT(...)` calls; required SVG escape tokens (`%25`, `%23`, `%26`, `%3C`, `%3E`, `%20`) with `%25` encoded strictly before `%23`.
4. **Secret hygiene**: scans `.py`, `.tmdl`, `.json`, `.md`, `.yml`, `.yaml`, `.pbir`, `.pbism`, and `.toml` files for hardcoded 3-part JWT tokens (`eyJ...`).

## Restore to a Microsoft Fabric Workspace via Git

This repository does not store a top-level `.pbip` launcher file because items are synced directly via Microsoft Fabric Git Integration (`directoryName: "/"`).

1. Create or open a Fabric-enabled workspace (`Workspace Admin` role required).
2. Open **Workspace settings** → **Git integration** → **GitHub**.
3. Connect to `kamilsoszka/05_power-bi-lab`, branch `main`, directory `/`.
4. Open **Source control** and click **Update all**.
5. Verify the workspace contains the 4 items:
   - `Professional Profile` (`Report` & `SemanticModel`)
   - `Workday Monitor` (`Report` & `SemanticModel`)
6. Refresh both semantic models and verify both `Light` and `Dark` pages plus the full-canvas page-navigation click target.

## Known boundaries

- `UTCNOW()` reflects DAX query/refresh evaluation time rather than a live client-side JavaScript clock.
- Both reports match their SVG `viewBox` aspect ratios on desktop (`Professional Profile`: `1000×1180` inside `610×720`; `Workday Monitor`: `640×720` inside `640×720`), with mobile layouts defined in `mobile.json` (`324×380` and `324×364`).
- Embedding the portrait JPEG as Base64 inside `Profile.PhotoDataUri` removes external hosting dependencies at the cost of a larger `functions.tmdl` (`~34 KB`).
- `Publish to web` links are Power BI Service embed artifacts managed independently of Git integration.

## Security and privacy

See [SECURITY.md](SECURITY.md) for public data disclosure policy and private vulnerability reporting guidelines.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
