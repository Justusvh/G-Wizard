# G-Code Guardian (Offline Workbench)

G-Code Guardian is a browser-based, offline G-code processing and checking tool.

It lets you:
- Open a G-code file locally (nothing is uploaded)
- Apply configurable processing rules
- Compare original vs processed output line-by-line
- Run checks and quick fixes
- Save/download processed jobs
- Save reusable machine/profile presets

---

## Project layout

- `G-Code-Wizard-workbench/gcode-guardian-workbench.html` — main app
- `G-Code-Wizard-workbench/styles.css` — workbench styling
- `G-Code-Wizard-docs/` — project notes and brief docs

---

## How to run

1. Open `G-Code-Wizard-workbench/gcode-guardian-workbench.html` in a browser.
2. Click **Open file** (or drag/drop a file) to load `.nc`, `.gcode`, `.tap`, `.ngc`, `.gc`, or `.txt`.
3. Configure processing cards on the left.
4. Review diffs/checker output in the center and right panels.
5. Click **Download** to export processed G-code.

---

## Top bar buttons and controls

- **Profiles**  
  Opens profile manager:
  - **Load**: apply selected saved profile
  - **Save**: save current settings as a profile
  - **Delete**: remove selected profile
- **Open file**: load a local G-code file
- **Save job**: save processed result to local browser storage
- **Download**: download current processed output as a file
- **File name field**: edit output file name

---

## Center toolbar buttons

- **↶ Undo** / **↷ Redo**: manual edit history
- **All lines / Changed**: filter comparison view
- **Filter lines…**: search line content
- **Explanations**: show/hide plain-language line behavior column
- **Reset manual edits**: clear manual rewrites, inserts, moves, and section edits

---

## Left panel: processing cards (features)

- **Processing settings** menu  
  Enable/disable processing modules:
  - Rapid moves
  - Start & stop blocks
  - Feed & speed
  - Coolant
  - Spindle
  - Offsets
  - Manual tool change
  - Machine limits
  - Checker rules

### Card details

- **Rapid moves**
  - Enabled switch
  - Safe Z
  - **Auto-detect safe Z** button
- **Start & stop blocks**
  - Replace/add/keep startup and shutdown blocks
  - Auto or line-number based boundary detection
- **Feed & speed**
  - Feed percentage scale
  - Spindle percentage scale
  - Feed cap
- **Coolant**
  - Force off/mist/flood, remove commands, or keep original
- **Spindle**
  - Force off/CW/CCW, remove commands, or keep original
- **Offsets**
  - Shift X/Y/Z coordinates
- **Manual tool change**
  - Tool change position (X/Y), clearance Z, spindle restart toggle
- **Machine limits**
  - Rapid rate, X/Y envelope, minimum Z, max feed (for estimates/checks)
- **Checker rules**
  - Toggle which checker validations are ignored

---

## Comparison area features (middle)

- Side-by-side **Original** vs **Processed** lines
- Optional **What it does** explanation column
- Section bands with controls:
  - Expand/collapse section
  - Move section up/down
  - Hide/show section
  - Delete section
- Single-line edit actions:
  - Apply
  - Insert after
  - Delete
  - Revert
- Multi-line actions:
  - Shift up/down
  - Revert
  - Delete
  - Clear selection

---

## Right panel tabs

- **Stats & checker**
  - Before/after metrics (distance, runtime, ranges, etc.)
  - Checker findings (errors/warnings/notes)
  - **Jump** to affected line
  - **Fix it** quick action for supported findings
- **Dictionary**
  - Searchable G/M-code command reference
- **Jobs**
  - Re-open saved jobs
  - Download processed/original files
  - Delete saved job entries

---

## Keyboard shortcuts

- `Ctrl/Cmd + Z`: Undo
- `Ctrl/Cmd + Y` or `Ctrl/Cmd + Shift + Z`: Redo
- `Ctrl/Cmd + S`: Download processed file
- `Delete` / `Backspace`: delete selected line(s) (when not typing in inputs)

---

## Data & privacy

- Runs fully in-browser
- No automatic upload
- Settings, profiles, and saved jobs are stored in browser `localStorage` on your machine
- Profile data is saved under the `gg.profiles.v1` localStorage key as JSON entries like `{ name, config }`

