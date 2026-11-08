# G-Code Guardian Workbench - Stylesheet Refactor

## Summary
The G-Code Guardian workbench has been refactored to use an external stylesheet, keeping the HTML clean and maintainable.

## Changes Made

### 1. Created External Stylesheet
- **File**: `G-Code-Wizard-workbench/styles.css`
- **Contents**: All CSS styling rules from the inline `<style>` tag (~1,200 lines of CSS)
- **Format**: Clean, well-organized CSS with commented sections for:
  - CSS Variables (custom properties)
  - Global styles
  - Header styling
  - Layout and grid
  - Panel/card styling
  - Toolbar components
  - Compare view styling
  - Details panel
  - Tabs and jobs listing
  - Toast notifications
  - Scrollbar styling
  - Responsive media queries

### 2. Updated HTML File
- **File**: `G-Code-Wizard-workbench/gcode-guardian-workbench.html`
- **Changes**:
  - Removed embedded `<style>` tag containing all CSS
  - Removed Materialize CDN link (no longer needed)
  - Added single line: `<link rel="stylesheet" href="styles.css">`
  - HTML head is now clean and semantic

### 3. Preserved Inline Styles
- Kept minimal inline styles that are **generated dynamically by JavaScript**
- These include:
  - Positioning for virtual list rows (`top: Xpx`)
  - Grid template columns calculated at runtime
  - Background colors set programmatically
- These inline styles are necessary for the application's dynamic behavior

## File Structure
```
G-Code-Wizard-workbench/
├── gcode-guardian-workbench.html  (cleaned, now links external CSS)
├── styles.css                      (new external stylesheet)
└── (other files remain unchanged)
```

## Benefits
✅ Cleaner, more readable HTML  
✅ Easier CSS maintenance and updates  
✅ Single source of truth for styling  
✅ Better separation of concerns  
✅ CSS can be cached separately by browsers  
✅ Reduced HTML file size  

## How to Use
1. Ensure both `gcode-guardian-workbench.html` and `styles.css` are in the same directory
2. Open `gcode-guardian-workbench.html` in a browser
3. The application will load with the external stylesheet automatically

## CSS Variables (Customization)
The color scheme and design tokens are defined in `:root` variables in `styles.css`:

```css
:root {
  --bg: #263238;              /* Background color */
  --panel: #37474f;           /* Panel/card background */
  --ink: white;               /* Text color */
  --amber: orange-700;        /* Accent color */
  --ok: green-700;            /* Success indicator */
  --bad: red-700;             /* Error indicator */
  /* ... and more */
}
```

You can easily customize the theme by modifying these variables.
