# Changelog

All notable changes to QSequoia2 will be documented in this file.

## [1.1.3] - Unreleased

### Added
- Config file for layout are now exported ! Anyone can created their own layout by setting layout folder from `settings`
- New `Qsequoia2` module to deal with fiscal engagement like "IFI" or "MONICHON"
- Added a public API exposing `QSequoia2` utilities directly through `import qsequoia2`

### Changed
- Refactor `ua_checker` class and ui
- Better icon order on UI

### Fixed
- Fix bug that show edition warning of UA each time a layer was delete

## [1.1.2]

### Changed
- Lowered the minimum supported QGIS version from 3.44 to 3.40.
- Replaced Python 3.10-only union annotations with Python 3.9-compatible typing annotations.

### Added
- New project pedologie (#125)

### Changed
- Opened the PLT raster merge dialog even when no matching raster is found, with a warning allowing users to select inputs manually.
- Remove qsequoia2_widget when reloading the plugin
- Rename `ua_checker` to `UaCheckerWidget` to match naming style of Qsequoia2

### Fixed
- Prevented native QGIS crashes while switching projects with an open layout designer by using the application-level project lifecycle and blocking re-entrant project loads [#94]
- Corrected format selection that wasn't taking into account landscape for paper dimension.
- Better handling of Qsequoia2 state : When manually creating or switching project Qsequoia2 state properly update
- Only use existing `seq_desc_field` in `ua_checker` to support older ua version

## [1.1.1] - 2026-07-20
### Added
- Tool to merge `sequoia2` PLT raster in toolbox
- Tool to generate custom grid in toolbox

## [1.1.0] - 2026-06-23

### Changed
- Complete refactor of ua_checker module :
  - Minimal UI 
  - Coherence check of all descriptive field inside same UG
  - Auto-select & zoom on UA 
- New `QS2_surface_soumise` variable based on `DGD_SOUMIS` & `DGD_BOISE` fields
- Update new aliases to macth new RSequoia2 layer (LIDAR & OCCUPATION)

## [1.0.8] - 2026-04-17

### Added
- Multi-style reading for sequoia layer 

### Changed

### Fixed
- Show a message bar warning when the Add Data module skips an already loaded layer

## [1.1.0] - 2026-06-23

### Added
- add new var QS2_surface_soumise & keep only surface total in forest_data

### Changed
- Renamed the `check` table to `ua_checker`.
- Ported `ua_check` to Python for direct UA verification.
- Complete `ua_check` UI refactor.
- Added methods to list forest plots and sub-plots in `ua_check_utils`.

### Fixed
