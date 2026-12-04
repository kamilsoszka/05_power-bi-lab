# 05_power-bi-lab — Power BI & Fabric SVG Portfolio

[![Validate PBIP & TMDL](https://github.com/kamilsoszka/05_power-bi-lab/actions/workflows/validate-pbip.yml/badge.svg)](https://github.com/kamilsoszka/05_power-bi-lab/actions/workflows/validate-pbip.yml)
[![Power BI](https://img.shields.io/badge/Power_BI-PBIR_%2B_TMDL_1702-F2C811?logo=powerbi&logoColor=black)](#)
[![DAX](https://img.shields.io/badge/DAX-User--Defined_Functions-078F7F)](#)
[![Microsoft Fabric](https://img.shields.io/badge/Microsoft_Fabric-Git_%2B_REST_API-129F8C)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Zero-database Power BI & Microsoft Fabric portfolio showcasing **100% DAX-generated SVG interfaces** (`ImageUrl` data URIs), **DAX User-Defined Functions (`compatibilityLevel: 1702`)**, coordinated Light/Dark themes with bookmarks, PBIR/TMDL source control, and automated CI validation.

## Live interactive reports

| Report | Highlights | Live link |
| --- | --- | --- |
| **Professional Profile** | Self-contained SVG resume with embedded Base64 JPEG (`Profile.PhotoDataUri`), dynamic Power BI/Fabric experience calculation, and Warsaw CET/CEST timestamp. | [Open in Power BI](https://app.powerbi.com/view?r=eyJrIjoiYTJlZWUxYTUtOGQxNS00ODU3LWIxNjktYzIxMDY3ZGIwZWM5IiwidCI6Ijc2NGY3ZmY0LTY2OWQtNDAwYi1iMDY0LTM4NTAyNDAxMTNiYiIsImMiOjl9) |
| **Workday Monitor** | Real-time Warsaw workday tracker (`08:00–16:00`), status badge, elapsed/remaining timers, progress bar, and CET/CEST DST handling. | [Open in Power BI](https://app.powerbi.com/view?r=eyJrIjoiMjU1NjRiMDktZDVkYS00MWU5LWJmZjYtNTRhM2EzNGUzMjJiIiwidCI6Ijc2NGY3ZmY0LTY2OWQtNDAwYi1iMDY0LTM4NTAyNDAxMTNiYiIsImMiOjl9) |

> [!WARNING]
> Both live links use Power BI **Publish to web** (public, unauthenticated). Never store confidential, customer, or internal data in models published this way.

## Visual previews (Light & Dark)

### Professional Profile

| Light theme | Dark theme |
| :---: | :---: |
| ![Professional Profile Light](docs/images/professional-profile-light.png) | ![Professional Profile Dark](docs/images/professional-profile-dark.png) |

### Workday Monitor

| Light theme | Dark theme |
| :---: | :---: |
| ![Workday Monitor Light](docs/images/workday-monitor-light.png) | ![Workday Monitor Dark](docs/images/workday-monitor-dark.png) |

## Architecture & engineering standards

```mermaid
flowchart LR
    A["Fabric Workspace<br/>05_power-bi-lab"] <-->|"Git Sync (main)"| B["GitHub Repository<br/>PBIR + TMDL 1702"]
    B --> C["GitHub Actions<br/>validate-pbip.yml"]
    D["Semantic Model<br/>1-row Placeholder + functions.tmdl"] --> E["PBIR Report<br/>2 Pages + Light/Dark Bookmarks"]
    E --> F["Publish to web<br/>Public Portfolio Links"]
```

- **Zero external database:** Each semantic model uses a single 1-row disconnected Power Query table (`Placeholder`) solely as a home table for measures.
- **Zero theme duplication (`TMDL 1702` + `functions.tmdl`):** All SVG layout, coordinate geometry, Warsaw DST logic (`CET`/`CEST`), and URL encoding live once in DAX User-Defined Functions (`Profile.*` and `Workday.*`). The Light and Dark measures only pass theme color palettes.
- **Deterministic formatting & SVG encoding:** Locale-sensitive `FORMAT(...)` calls explicitly pass `"en-US"`. Shared encoders escape `%` (`%25`) before `#` (`%23`), plus `&` (`%26`), `<` (`%3C`), `>` (`%3E`), and spaces (`%20`).
- **Atomic Fabric REST API updates:** Models were refactored programmatically via Fabric REST API (`getDefinition` → TMDL modification → `updateDefinition?updateMetadata=true` → `refreshes`) instead of manual Web TMDL editing.
- **Automated CI (`validate-pbip.yml`):** Every push/PR to `main` validates PBIR JSON integrity, page references, `compatibilityLevel: 1702`, `functions.tmdl` conventions, no inline `<svg` duplication in table measures, and JWT secret hygiene.

## Repository structure

```text
05_power-bi-lab/
├── .github/workflows/
│   └── validate-pbip.yml
├── docs/images/
│   ├── professional-profile-light.png
│   ├── professional-profile-dark.png
│   ├── workday-monitor-light.png
│   └── workday-monitor-dark.png
├── Notebook_1.Notebook/
├── Professional Profile.Report/
├── Professional Profile.SemanticModel/
│   └── definition/
│       ├── database.tmdl
│       ├── functions.tmdl
│       ├── model.tmdl
│       └── tables/Professional Profile.tmdl
├── Workday Monitor.Report/
├── Workday Monitor.SemanticModel/
│   └── definition/
│       ├── database.tmdl
│       ├── functions.tmdl
│       ├── model.tmdl
│       └── tables/Workday Monitor.tmdl
├── LICENSE
└── README.md
```

## Restore to a Microsoft Fabric workspace

1. Create an empty workspace on a Fabric-supported capacity.
2. Open **Workspace settings → Git integration → GitHub** and connect `kamilsoszka/05_power-bi-lab` (`main`, root folder).
3. Open **Source control** and run **Update all** to materialize `Professional Profile` and `Workday Monitor` (reports + semantic models).
4. Refresh both semantic models and validate the Light and Dark report pages.

## License

Licensed under the [MIT License](LICENSE).
