# CNC G-code Post Processor

A compact offline Windows desktop application for inspecting and post-processing existing three-axis CNC G-code files before they are loaded into separate control software.

## Features

- Load G-code from disk or drag a file directly onto the window
- Use a right-hand settings panel beside the comparison grid, then click **Convert** to apply active settings
- Parse common modal G-code state for absolute/relative motion, units, spindle state and feed rate
- Compare original and processed output in a single aligned table
- Use a built-in dark mode and toggle back to a light theme at any time
- Convert eligible travel-only moves to true G0 rapid moves
- Apply feed and spindle overrides, XYZ offsets and custom replacement rules
- Insert configurable start and end code
- Replace tool-change commands with a manual tool-change sequence
- Use shortcut buttons to quickly edit the loaded source document (fast-travel Z, plunge feed, spindle speed, safe start block, and line numbering)
- Validate transformations conservatively and warn on unsafe cases
- Save modified output to a new file without overwriting the original
- Package as a standalone Windows .exe with PyInstaller

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m cnc_gcode_post_processor
```

## Build the Windows executable

```powershell
.\build.ps1
```

## Example usage

```powershell
python -m cnc_gcode_post_processor --file .\examples\simple_program.nc
```

## Tests

```powershell
pytest -q
```

## Supported G-code

The parser is intentionally conservative. It supports common everyday three-axis practices such as:

- G0/G1/G2/G3 motion commands
- G90/G91 absolute and incremental positioning
- G92 coordinate presets
- G21/G20 units
- F and S values
- X/Y/Z motion axes
- M3/M4/M5 spindle commands
- M6 tool changes
- M2/M30 program termination

Ambiguous or unsupported patterns are preserved and flagged as warnings instead of being silently rewritten.

## Manual test checklist

See [MANUAL_TEST_CHECKLIST.md](MANUAL_TEST_CHECKLIST.md).
