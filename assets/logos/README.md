# WireBus Module & Script Logo System

WireBus maintains a complete visual identity across **all 31 functional modules** and **all 27 runnable scripts/drivers** via [wirebus_logos.py](../../scripts/wirebus_logos.py) and [logo_registry.json](./logo_registry.json).

## Logo Resolution Policy
1. **Functional Modules (`01`–`31`):** Every module has its own custom 512×512 domain SVG logo stored at `modules/<module-id>/logo.svg` (mirrored at `assets/logos/modules/<module-id>.svg`) and rendered live inside the local WireBus Workbench (`/api/logo/<module-id>`).
2. **Upstream-Inherited Script Logos (`assets/logos/upstream/`):** Scripts derived from an initial upstream open-source repository inherit their official upstream repository logo (e.g., `pvlib/pvlib-python`, `OpenFAST/openfast`, `PyPSA/PyPSA`, `pybamm-team/PyBaMM`, `duckdb/duckdb`, `pymodbus-dev/pymodbus`, `resilient-project`, `etsap-TIMES`, `OpenLEADR`, `NREL/HOPP`, `home-assistant/core`, `victronenergy/venus`), validated for safe SVG/PNG/JPEG format and size-capped at 512 KB.
3. **Custom Functional Script Logos (`assets/logos/scripts/`):** Every WireBus-native script or vendor driver without an upstream repo logo automatically receives a bespoke 512×512 domain SVG logo depicting its specific functionality (and every upstream-inherited script also carries an offline custom functional fallback SVG).

## CLI Usage
```bash
# Regenerate all 31 module SVGs + custom script SVGs & registry:
python3 scripts/wirebus_logos.py generate

# Refresh inherited upstream logos from their initial GitHub repositories:
python3 scripts/wirebus_logos.py sync-upstream

# Resolve any module or script logo path & inheritance source:
python3 scripts/wirebus_logos.py resolve 27 --json
python3 scripts/wirebus_logos.py resolve pvlib_irradiance --json
python3 scripts/wirebus_logos.py resolve wirebus_bus --json

# Audit 100% logo coverage:
python3 scripts/wirebus_logos.py audit
```
