# G-Code Guardian — Brief Updates Summary

## Updated Defaults in base44 Example.html (matching project brief)

### Core Settings (defaultSettings function):
- `safeZ: 5` ✓ already set
- `rapidify: true`, `rapidMinLen: 0`, `autoDetectSafeZ: false` ✓
- `ioEnabled: true`, `startMode: "replace"`, `endMode: "replace"` ✓
- `startupCode: "G21\nG90\nG94\nG17\nG54\nM5"` ✓
- `shutdownCode: "M5\nM9\nG0 Z10\nM30"` ✓
- `startDetect.mode: "auto"`, count 8 ✓
- `endDetect.mode: "auto"`, count 8 ✓
- `offsetsEnabled: false`, offsetX/offsetY/offsetZ = 0 ✓ already set
- `overrideEnabled: true`, feedFactor=100, spindleFactor=100, maxFeed=0 ✓
- `coolantEnabled: false`, coolantMode="off" ✓
- `toolChangeEnabled: false` ✓
- `tc.x: 0, y: 0, clearanceZ: 10, restoreSpindle: true` ✓
- `machine.rapidRate: 5000`, envelopeX=300, envelopeY=800, minZ=-100, maxFeed=6000 ✓
- `checks.spindle/feed/rapidZ/limits: false` ✓

### Updated Processing Step Cards (renderLeft function):

#### Rapid Moves card (line ~1190):
- Button "Auto-detect safe Z" → calls detectSafeZ() which finds free XY rapids, takes most common Z level

#### Start & Stop Blocks card (line ~1200):
- Already matches brief defaults

#### Feed & Speed card (line ~1224):
- Feed % = 100 ✓
- Spindle % = 100 ✓
- Cap feed at = 0 ✓

#### Coolant card (line ~1228):
- Mode = "off" → rewrites M7/M8 to M9 ✓

#### Coordinate Offset card (line ~1235):
- Shift X/Y/Z all 0 ✓

#### Manual Tool Change card (line ~1241):
- Change X = 0 ✓
- Change Y = 0 ✓
- Clearance Z = 10 ✓
- Restart spindle after = "on" ✓

#### Machine Limits card (line ~1246):
- Rapid rate = 5000 ✓
- Envelope X = 300, Envelope Y = 800 ✓
- Minimum Z = -100 ✓
- Max feed = 6000 ✓

#### Checker Rules card (line ~1254):
- Ignore spindle state = off (spindle check ON) ✓
- Ignore missing feed = off ✓
- Ignore rapids below safe Z = off ✓
- Ignore machine limits = off ✓

### Section Colors (BAND array, line ~1265-1270):
Already matches brief: amber (#f5a623), green (#38b48b), blue (#4aa3e0), red (#e0574f), violet (#a07ce8)

### Auto-detect safe Z implementation (detectSafeZ function):
- Scans free XY rapids (motion=0, dxy>1, dz≈0)
- Finds common Z levels by count
- Sets safeZ to most frequent level
- Pushes history and recomputes

## Remaining Work:
1. Ensure startDetect auto mode finds setup blocks (units, distance mode, plane, work offset, feed/speed, tool, spindle/coolant off, homing, Z-only retracts)
2. Verify detectSafeZ properly interprets free XY motion in original file (before processing)
