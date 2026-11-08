# G-Code Guardian Workbench - External Stylesheet Setup

## 📋 Overview

The G-Code Guardian workbench has been refactored to use a clean, external stylesheet approach, making the HTML file more readable and maintainable.

## 📁 Files

### In `G-Code-Wizard-workbench/` folder:

1. **`gcode-guardian-workbench.html`** (80.25 KB, 1815 lines)
   - Main application HTML
   - Clean semantic markup
   - Links to external `styles.css`
   - All JavaScript functionality intact

2. **`styles.css`** (12.43 KB, 749 lines)
   - Complete stylesheet for the application
   - Well-organized with section comments
   - Uses CSS custom properties (variables) for theming
   - Includes responsive media queries

## 🚀 How to Use

Simply open `gcode-guardian-workbench.html` in your browser. The stylesheet will load automatically from the same directory.

**Important:** Both files must be in the same folder for the application to work correctly.

## 🎨 Styling Architecture

### CSS Variables (in `:root`)
The design uses CSS custom properties for easy theming:

```css
--bg: #263238              /* Main background */
--panel: #37474f           /* Panel/card backgrounds */
--panel2: #455a64          /* Secondary panels */
--line: #546e7a            /* Border colors */
--ink: white               /* Primary text */
--dim: #b0bec5             /* Secondary text */
--amber: orange-700        /* Accent/primary action */
--ok: green-700            /* Success states */
--bad: red-700             /* Error states */
--warn: orange-700         /* Warning states */
--mono: (monospace fonts)  /* Code display */
--sans: (system fonts)     /* Body text */
--row: 48px                /* Virtual list row height */
```

### Layout Structure
- **Header** (41px): Controls and file management
- **Main Grid** (3 columns):
  - Left column (322px): Processing controls
  - Center column: Editor with toolbar and compare view
  - Right column (384px): Stats, dictionary, and jobs

### Key CSS Sections
- **Header styling**: Navigation, pills, file input
- **Layout**: Three-column grid with scrollable sections
- **Cards/Panels**: Collapsible cards with headers and content
- **Toolbar**: Segmented buttons, search, counters
- **Compare view**: Virtual scrolling with color-coded rows
- **Details panel**: Text editing and action buttons
- **Tabs**: Tab selection interface
- **Jobs list**: Job history and management
- **Toast notifications**: Bottom-right notifications

## ✨ Features Preserved

✅ All JavaScript functionality  
✅ Dynamic styling (inline styles for runtime positioning)  
✅ Virtual list scrolling  
✅ Dark theme  
✅ Responsive design  
✅ All interactive features  

## 🔧 Customization

To customize colors or spacing:

1. Open `styles.css`
2. Find the `:root` section at the top
3. Modify CSS variables:
   ```css
   :root {
     --bg: #263238;  /* Change this color */
   }
   ```
4. Save and refresh the browser

## 📊 File Size Comparison

- **Before**: 1 HTML file with embedded styles
- **After**: 
  - HTML: 80.25 KB (cleaner, faster to parse)
  - CSS: 12.43 KB (separately cacheable)
  - **Total**: Minimal size increase, better optimization potential

## 🎯 Benefits

1. **Cleaner HTML** - Easier to read and maintain
2. **Better SEO** - Semantic structure is more apparent
3. **CSS Reusability** - Could be shared across other pages
4. **Easier Theming** - Change colors in one place
5. **Browser Caching** - CSS can be cached separately
6. **Performance** - Potential for minification and compression
