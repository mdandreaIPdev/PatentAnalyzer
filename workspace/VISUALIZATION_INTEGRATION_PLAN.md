# Visualization Integration Planning Document
**Patent Analyzer - Themis Merge Tool Visualization Enhancement**

*Created: 2026-01-02*

---

## Executive Summary

This document outlines a strategy to integrate automated visualization capabilities into the patent analysis workflow, specifically to streamline the current manual process of creating Excel pivot tables/charts and PowerPoint presentations from Themis-Patsnap merged data.

**Current Pain Points:**
- Manual creation of pivot tables from 4-tab Excel workbook
- Manual chart generation from pivot tables
- Manual copy-paste into PowerPoint
- Repetitive creation of standard views (applications over time, top assignees, buckets over time, fingerprint slides)

**Proposed Solution:**
- **Plotly Dash web application** with live chart customization UI
- Theme-based styling system (JSON configuration)
- Interactive dashboard with real-time parameter controls
- One-click PowerPoint export with custom styles applied
- **Standalone tool** (separate from Flet application)

**Architecture Decision:** ✅ **Plotly Dash with UI Style Editor**

Plotly Dash provides superior chart customization capabilities compared to Excel pivot charts, with full control over every visual element, consistent theming, and interactive exploration features. This is a standalone browser-based application, NOT integrated into the existing Flet app.

---

## 1. Understanding the Current Workflow

### 1.1 Data Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ CURRENT STATE (Manual)                                                      │
└─────────────────────────────────────────────────────────────────────────────┘

1. Themis Analysis
   ↓
   Output: CSV with bucketed patents
   ↓
2. Merge Tool (External Python Script)
   ↓
   Inputs:
   - Themis CSV
   - Patsnap API data (additional patent fields)
   ↓
   Processing:
   - Assignee normalization (parent companies, misprints, variations)
   - Four data views:
     a. UNIQUE: Each pub_number listed once
     b. PAIRED: Each pub_number × bucket combinations
     c. UNIQUE BY ASSIGNEE: Joint ownership split (IBM + MSFT = 2 rows)
     d. PAIRED BY ASSIGNEE: Paired data with split ownership
   ↓
   Output: Excel workbook with 4 tabs
   Example: C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\C&DLitterMerged.xlsx
   ↓
3. Analyst Manual Work
   ↓
   - Create pivot tables for each view
   - Create pivot charts from tables
   - Copy charts into PowerPoint
   - Add insights/observations (aided by chatbot)
   ↓
4. Final Deliverable: PowerPoint presentation

┌─────────────────────────────────────────────────────────────────────────────┐
│ DESIRED STATE (Automated)                                                   │
└─────────────────────────────────────────────────────────────────────────────┘

1. Themis Analysis (same)
   ↓
2. Merge Tool (same, remains standalone)
   ↓
   Output: Excel with 4 tabs (Unique_noAssigneeDup, Paired_noAssigneeDup,
                              Unique_byAssignee, Paired_byAssignee)
   ↓
3. **Plotly Dash Visualization App** (NEW - Standalone Browser Tool)
   ↓
   - Upload Excel file
   - Live chart customization (colors, fonts, sizes, layout)
   - Real-time preview with interactive controls
   - Save/load custom themes (JSON)
   - Export to PowerPoint with custom styling
   ↓
4. Analyst reviews PowerPoint, adds insights (aided by chatbot)
   ↓
5. Final Deliverable: PowerPoint presentation (faster turnaround)
```

### 1.2 Standard Visualizations Required

Based on your description, here are the key visualization types needed:

| Visualization | Data Source Tab | Chart Type | Filters |
|---------------|-----------------|------------|---------|
| **Applications Over Time** | Unique | Line chart or area chart | By filing date / pub date, aggregated by year/month |
| **Top Assignees** | Unique by Assignee | Bar chart (horizontal) | Top 10-20 assignees by patent count |
| **Buckets Over Time** | Paired | Stacked area chart or line chart | Each bucket as separate series |
| **Bucket Distribution** | Paired | Stacked bar chart or pie chart | Patent count per bucket |
| **Assignee Fingerprint** | Unique by Assignee + Paired by Assignee | Multi-chart slide | All above views filtered for specific assignee |
| **Joint Ownership Analysis** | Unique vs Unique by Assignee | Comparison table/chart | Patents with multiple assignees |
| **Bucket Heatmap** | Paired by Assignee | Heatmap | Assignee (rows) × Bucket (columns) |
| **Technology Trends** | Paired | Multiple time series | Bucket growth rates, emerging vs declining |

### 1.3 Actual Excel Data Structure (C&DLitterMerged.xlsx)

**CRITICAL: This is the exact structure from the real file. Future agents must use these exact sheet names and column names.**

**Excel File Tabs (7 total):**
1. `Unique_noAssigneeDup` - Primary unique patent view
2. `Paired_noAssigneeDup` - Patent × bucket pairings
3. `Unique_byAssignee` - Unique with joint ownership split
4. `Paired_byAssignee` - Paired with joint ownership split
5. `Metrics_Dictionary` - Metadata (ignore for visualization)
6. `Alias_Review` - Assignee normalization review (ignore for visualization)
7. `Alias_Additions_Template` - Template (ignore for visualization)

**Tab 1: Unique_noAssigneeDup (46 columns)**

Key columns for visualization:
- `publication_number` - Patent publication number (e.g., EP1848536A1)
- `assignee_norm` - Normalized assignee name (e.g., "Archer-Daniels-Midland Company (ADM)")
- `assignee` - Raw assignee name from patent data
- `Application Date` - Filing date (date field)
- `Application Year` - Filing year (integer)
- `Title (Translated)(English)` - Patent title
- `bucket_items` - Pipe-delimited list of qualified buckets (e.g., "01.Native Starch|10. Pre-Processing|15. Animal Litter")
- `relevancy_score` - Overall relevancy score (float)
- `Forward Citations` - Citation count

**Tab 2: Paired_noAssigneeDup (47 columns)**

Key columns for visualization:
- `publication_number` - Patent publication number
- `assignee_norm` - Normalized assignee name
- `bucket` - Bucket name (e.g., "01.Native Starch", "10. Pre-Processing")
- `Application Date` - Filing date
- `Application Year` - Filing year
- `relevancy_score` - Relevancy score
- `screening_combined_score` - Combined screening score

**Tab 3: Unique_byAssignee (46 columns)**

Same structure as Unique_noAssigneeDup, but patents with joint ownership appear multiple times (one row per assignee).

**Tab 4: Paired_byAssignee (47 columns)**

Same structure as Paired_noAssigneeDup, but patents with joint ownership appear multiple times (one row per assignee per bucket).

**Important Notes for Data Processing:**
- Date field: Use `Application Date` (not `filing_date`)
- Assignee field: Use `assignee_norm` (normalized names)
- Bucket field (Paired tabs): Use `bucket` column
- Bucket list (Unique tabs): Parse `bucket_items` (pipe-delimited string)
- For joint ownership counts: Use `*_byAssignee` tabs
- For unique patent counts: Use `*_noAssigneeDup` tabs

---

## 2. Plotly Dash Architecture (Selected Approach)

### 2.1 Why Plotly Dash?

**Decision Rationale:**
- ✅ **Superior chart customization** - Full control over every visual element (colors, fonts, sizes, layout)
- ✅ **Interactive by default** - Zoom, pan, hover, filter, drill-down built-in
- ✅ **Professional quality** - Publication-ready charts that match/exceed Excel quality
- ✅ **Theme system** - Consistent styling across all charts via configuration
- ✅ **Built FOR Plotly** - Dash is the official framework by Plotly for building Plotly dashboards
- ✅ **Callback architecture** - Real-time UI updates without page reloads
- ✅ **Standalone deployment** - No integration needed with Flet (simpler architecture)

**Comparison to Excel Pivot Charts:**

| Feature | Excel Pivot Charts | Plotly Dash |
|---------|-------------------|-------------|
| **Customization** | Good (UI-based) | **Excellent** (every pixel controllable) |
| **Interactivity** | Limited (static charts) | **Full** (zoom, filter, drill-down) |
| **Consistency** | Manual per-chart | **Automated** (theme system) |
| **Reproducibility** | Manual refresh | **One-click** update from new data |
| **Export Quality** | Good | **Publication-quality** PNG/SVG/PDF |
| **Theming** | Manual | **JSON configuration** (corporate branding) |
| **Learning Curve** | Low | Medium |

### 2.2 Dash Application Architecture

**System Components:**

```
┌──────────────────────────────────────────────────────────────┐
│ Plotly Dash Visualization App (Standalone Browser Tool)     │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ 1. Data Layer                                          │ │
│  │    - Excel file upload (dcc.Upload component)          │ │
│  │    - Data processor (loads 4 tabs, validates schema)   │ │
│  │    - Caching (stores DataFrames in dcc.Store)          │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ 2. Theme/Style Layer                                   │ │
│  │    - JSON configuration (fonts, colors, sizes)         │ │
│  │    - Theme selector (dropdown for presets)             │ │
│  │    - Live style editor (sliders, color pickers)        │ │
│  │    - Save/load custom themes                           │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ 3. Visualization Layer                                 │ │
│  │    - Chart generator (creates Plotly figures)          │ │
│  │    - Chart library (applications_over_time, etc.)      │ │
│  │    - Dynamic parameter controls (Top N, date range)    │ │
│  │    - Real-time preview (dcc.Graph components)          │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ 4. Export Layer                                        │ │
│  │    - PowerPoint generator (python-pptx)                │ │
│  │    - Image exporter (PNG/SVG via kaleido)              │ │
│  │    - Template system (slide layouts)                   │ │
│  │    - Download handler (dcc.Download component)         │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ 5. UI/UX Layer                                         │ │
│  │    - Bootstrap layout (responsive design)              │ │
│  │    - Sidebar controls (chart selection, parameters)    │ │
│  │    - Main content area (chart display)                 │ │
│  │    - Action buttons (export, save theme, reset)        │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

### 2.3 Dash UI Layout (Detailed Mockup)

**CRITICAL: This is the target UI that agents should build toward.**

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Patent Landscape Visualizer                           [? Help] [⚙ Settings]  │
├────────────────────┬─────────────────────────────────────────────────────────┤
│ SIDEBAR (25%)      │ MAIN CONTENT AREA (75%)                                 │
├────────────────────┼─────────────────────────────────────────────────────────┤
│                    │                                                         │
│ 📁 Data Upload     │  Welcome! Upload a merged Excel file to begin.          │
│ [Browse File...]   │                                                         │
│ C&DLitterMerged... │  ┌──────────────────────────────────────────────────┐  │
│ ✅ 4 tabs loaded   │  │  Drag & drop Excel file here or click Browse     │  │
│                    │  │                                                  │  │
│ ───────────────    │  │  Expected format:                                │  │
│                    │  │  • Unique_noAssigneeDup                          │  │
│ 📊 Chart Selection │  │  • Paired_noAssigneeDup                          │  │
│ ○ Applications     │  │  • Unique_byAssignee                             │  │
│   Over Time        │  │  • Paired_byAssignee                             │  │
│ ● Top Assignees    │  │                                                  │  │
│ ○ Buckets Over     │  └──────────────────────────────────────────────────┘  │
│   Time             │                                                         │
│ ○ Bucket Heatmap   │  AFTER UPLOAD & CHART SELECTED:                         │
│ ○ Fingerprint      │                                                         │
│                    │  ┌──────────────────────────────────────────────────┐  │
│ ───────────────    │  │        Top 15 Assignees by Patent Count          │  │
│                    │  │                                                  │  │
│ ⚙ Chart Controls   │  │  BASF Corporation        ▓▓▓▓▓▓▓▓▓▓▓▓ 234        │  │
│                    │  │  Archer-Daniels-Midland  ▓▓▓▓▓▓▓▓▓ 189            │  │
│ Top N: [15  ] ◄►   │  │  Cargill Inc.            ▓▓▓▓▓▓▓▓ 167             │  │
│                    │  │  Ingredion               ▓▓▓▓▓▓▓ 145              │  │
│ Split ownership:   │  │  [... interactive Plotly chart ...]              │  │
│ ☑ Yes  ○ No        │  │                                                  │  │
│                    │  │  [Hover shows details, click to filter]          │  │
│ Date range:        │  └──────────────────────────────────────────────────┘  │
│ [All Years  ▼]     │                                                         │
│                    │  ┌──────────────────────────────────────────────────┐  │
│ ───────────────    │  │ Chart Actions:                                   │  │
│                    │  │ [💾 Download PNG] [📊 Add to PPT Queue]          │  │
│ 🎨 Style Editor    │  │ [🔄 Reset View] [📋 Copy Data]                   │  │
│                    │  └──────────────────────────────────────────────────┘  │
│ Theme:             │                                                         │
│ [Professional ▼]   │                                                         │
│ • Default          │                                                         │
│ • Professional     │                                                         │
│ • Corporate Blue   │                                                         │
│ • Monochrome       │                                                         │
│ • Custom           │                                                         │
│                    │                                                         │
│ Colors:            │                                                         │
│ Palette: [        ]│                                                         │
│ [🎨][🎨][🎨][🎨]  │                                                         │
│                    │                                                         │
│ Fonts:             │                                                         │
│ Title: [16  ] ◄►   │                                                         │
│ Axis: [12  ] ◄►    │                                                         │
│                    │                                                         │
│ Layout:            │                                                         │
│ Show grid: ☑       │                                                         │
│ Show values: ☑     │                                                         │
│                    │                                                         │
│ [💾 Save Theme]    │                                                         │
│ [🔄 Reset]         │                                                         │
│                    │                                                         │
├────────────────────┴─────────────────────────────────────────────────────────┤
│ PPT QUEUE: 3 charts ready  [📊 Generate PowerPoint] [🗑 Clear Queue]        │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 2.4 Theme Configuration System

**JSON Configuration File Structure:**

```json
{
  "theme_name": "Professional",
  "description": "Clean professional style for client presentations",

  "fonts": {
    "family": "Arial",
    "title_size": 24,
    "title_color": "#2C3E50",
    "axis_size": 14,
    "axis_color": "#34495E",
    "legend_size": 12,
    "legend_color": "#34495E",
    "annotation_size": 10
  },

  "colors": {
    "palette": ["#3498DB", "#E74C3C", "#2ECC71", "#F39C12", "#9B59B6",
                "#1ABC9C", "#E67E22", "#34495E"],
    "background": "#FFFFFF",
    "paper_bgcolor": "#FFFFFF",
    "gridcolor": "#ECF0F1",
    "zerolinecolor": "#BDC3C7"
  },

  "layout": {
    "margin": {"l": 100, "r": 50, "t": 80, "b": 80},
    "default_height": 600,
    "default_width": 1200,
    "showgrid": true,
    "gridwidth": 1,
    "zeroline": true,
    "showline": true,
    "linewidth": 2
  },

  "chart_specific": {
    "bar_chart": {
      "orientation": "h",
      "bargap": 0.15,
      "show_values": true,
      "value_position": "outside",
      "value_format": "{:,.0f}"
    },
    "line_chart": {
      "mode": "lines+markers",
      "line_width": 3,
      "marker_size": 8,
      "fill": false
    },
    "heatmap": {
      "colorscale": "Blues",
      "show_values": true,
      "value_format": "{:.0f}",
      "colorbar_thickness": 15
    },
    "pie_chart": {
      "hole": 0.3,
      "textposition": "inside",
      "textinfo": "percent+label"
    }
  },

  "export": {
    "dpi": 300,
    "format": "png",
    "scale": 2
  }
}
```

**Preset Themes Included:**
1. **Professional** (default) - Clean, client-ready
2. **Corporate Blue** - Blue-themed for corporate branding
3. **Monochrome** - Grayscale for publications
4. **Vibrant** - High-contrast colors for presentations
5. **Custom** - User-defined (editable via UI)

---

## 3. Technical Implementation Plan

### 3.1 New Dependencies Required

**CRITICAL: Install these dependencies for the Dash application**

```bash
# Core Dash framework
pip install dash dash-bootstrap-components

# Plotly (interactive charts)
pip install plotly kaleido  # kaleido for PNG/SVG export

# PowerPoint generation
pip install python-pptx

# Data manipulation
pip install openpyxl pandas  # pandas already installed

# Optional: Additional features
pip install dash-ag-grid  # For advanced data tables (optional)
```

**Full requirements.txt additions:**
```
dash>=2.14.0
dash-bootstrap-components>=1.5.0
plotly>=5.18.0
kaleido>=0.2.1
python-pptx>=0.6.23
openpyxl>=3.1.0
```

### 3.2 Project Structure (Standalone Dash App)

**CRITICAL: This is a STANDALONE application, separate from the existing Flet codebase.**

```
patent-landscape-viz/          # NEW standalone project directory
├── app.py                      # Main Dash application entry point
├── requirements.txt            # Dependencies
├── README.md                   # Usage instructions
│
├── assets/                     # Dash assets (CSS, images)
│   ├── custom.css             # Custom styling
│   └── logo.png               # Optional branding
│
├── themes/                     # Theme configuration files
│   ├── professional.json      # Default theme
│   ├── corporate_blue.json    # Corporate theme
│   ├── monochrome.json        # Grayscale theme
│   └── vibrant.json           # High-contrast theme
│
├── components/                 # Dash UI components
│   ├── __init__.py
│   ├── sidebar.py             # Sidebar layout
│   ├── upload.py              # File upload component
│   ├── chart_selector.py      # Chart selection UI
│   ├── style_editor.py        # Live style customization UI
│   └── export_panel.py        # PowerPoint export UI
│
├── data/                       # Data processing
│   ├── __init__.py
│   ├── processor.py           # MergedDataProcessor class
│   └── validator.py           # Excel schema validation
│
├── charts/                     # Chart generation
│   ├── __init__.py
│   ├── base.py                # BaseChart class
│   ├── applications_over_time.py
│   ├── top_assignees.py
│   ├── buckets_over_time.py
│   ├── bucket_heatmap.py
│   └── fingerprint.py         # Multi-panel fingerprint charts
│
├── export/                     # Export functionality
│   ├── __init__.py
│   ├── ppt_generator.py       # PowerPoint export
│   ├── image_exporter.py      # PNG/SVG export
│   └── templates/             # PowerPoint templates
│       └── default_template.pptx
│
├── utils/                      # Utilities
│   ├── __init__.py
│   ├── theme_loader.py        # Load/save themes
│   └── config.py              # App configuration
│
└── temp/                       # Temporary files (gitignored)
    ├── uploaded_files/
    └── exports/
```

**Deployment Options:**
1. **Local development:** `python app.py` (runs on http://localhost:8050)
2. **Network sharing:** `python app.py --host 0.0.0.0` (accessible to team on LAN)
3. **Windows executable:** PyInstaller bundle (future enhancement)
4. **Docker container:** Containerized deployment (future enhancement)

### 3.3 Core Classes

#### 3.3.1 `MergedDataProcessor`

**Purpose:** Load and process the 4-tab Excel workbook

**CRITICAL: Uses exact sheet names from actual file (C&DLitterMerged.xlsx)**

```python
# data/processor.py

import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

class MergedDataProcessor:
    """Processes Themis-Patsnap merged Excel data for visualization"""

    # EXACT sheet names from actual file
    SHEET_NAMES = {
        'unique': 'Unique_noAssigneeDup',
        'paired': 'Paired_noAssigneeDup',
        'unique_by_assignee': 'Unique_byAssignee',
        'paired_by_assignee': 'Paired_byAssignee'
    }

    # EXACT column names from actual file
    REQUIRED_COLUMNS = {
        'pub_number': 'publication_number',
        'assignee': 'assignee_norm',          # Normalized assignee name
        'date': 'Application Date',           # Filing date
        'year': 'Application Year',           # Filing year
        'bucket': 'bucket',                   # Bucket name (Paired tabs only)
        'bucket_items': 'bucket_items',       # Pipe-delimited buckets (Unique tabs)
        'relevancy': 'relevancy_score'        # Relevancy score
    }

    def __init__(self, excel_path: Path):
        self.excel_path = excel_path
        self.data: Dict[str, pd.DataFrame] = {}
        self.is_valid = False
        self.validation_errors: List[str] = []

    def load_and_validate(self) -> bool:
        """Load Excel and validate structure"""
        try:
            xl = pd.ExcelFile(self.excel_path)

            # Check for required sheets
            for key, sheet_name in self.SHEET_NAMES.items():
                if sheet_name not in xl.sheet_names:
                    self.validation_errors.append(f"Missing required sheet: {sheet_name}")
                    return False

                # Load sheet
                self.data[key] = pd.read_excel(xl, sheet_name=sheet_name)

            # Validate columns in each sheet
            for key in ['unique', 'paired']:
                df = self.data[key]
                required = ['publication_number', 'assignee_norm', 'Application Date']
                missing = [col for col in required if col not in df.columns]
                if missing:
                    self.validation_errors.append(f"Sheet {self.SHEET_NAMES[key]} missing columns: {missing}")
                    return False

            # Parse dates
            for key in self.data:
                df = self.data[key]
                if 'Application Date' in df.columns:
                    df['Application Date'] = pd.to_datetime(df['Application Date'], errors='coerce')

            self.is_valid = True
            return True

        except Exception as e:
            self.validation_errors.append(f"Error loading file: {str(e)}")
            return False

    def get_applications_over_time(self,
                                   use_split_ownership: bool = False,
                                   freq: str = 'Y',
                                   start_year: Optional[int] = None,
                                   end_year: Optional[int] = None) -> pd.DataFrame:
        """
        Aggregate patent applications by time period

        Args:
            use_split_ownership: If True, use byAssignee tabs (counts joint patents separately)
            freq: Pandas frequency ('Y'=year, 'Q'=quarter, 'M'=month)
            start_year: Filter to patents from this year onward
            end_year: Filter to patents up to this year

        Returns:
            DataFrame with columns: [date_period, count]
        """
        df = self.data['unique'].copy()
        df[date_column] = pd.to_datetime(df[date_column], errors='coerce')
        df = df.dropna(subset=[date_column])

        # Group by date period
        time_series = df.groupby(pd.Grouper(key=date_column, freq=freq)).size()
        return time_series.reset_index(name='count')

    def get_top_assignees(self, top_n: int = 20,
                          use_split_ownership: bool = True) -> pd.DataFrame:
        """
        Get top assignees by patent count

        Args:
            top_n: Number of top assignees to return
            use_split_ownership: If True, use 'unique_by_assignee' tab (counts joint patents separately)

        Returns:
            DataFrame with assignee and count columns
        """
        tab = 'unique_by_assignee' if use_split_ownership else 'unique'
        df = self.data[tab]

        assignee_counts = df['assignee'].value_counts().head(top_n)
        return assignee_counts.reset_index(name='count')

    def get_buckets_over_time(self, date_column: str = 'filing_date',
                              freq: str = 'Y') -> pd.DataFrame:
        """
        Get patent counts per bucket over time

        Returns:
            DataFrame with date index and columns for each bucket
        """
        df = self.data['paired'].copy()
        df[date_column] = pd.to_datetime(df[date_column], errors='coerce')
        df = df.dropna(subset=[date_column])

        # Group by date and bucket
        time_bucket = df.groupby([
            pd.Grouper(key=date_column, freq=freq),
            'bucket_name'
        ]).size().unstack(fill_value=0)

        return time_bucket.reset_index()

    def get_assignee_bucket_matrix(self, top_assignees: int = 15) -> pd.DataFrame:
        """
        Create assignee × bucket heatmap data

        Returns:
            DataFrame with assignees as rows, buckets as columns, counts as values
        """
        df = self.data['paired_by_assignee']

        # Get top assignees first
        top = df['assignee'].value_counts().head(top_assignees).index
        df_filtered = df[df['assignee'].isin(top)]

        # Create pivot table
        matrix = df_filtered.pivot_table(
            index='assignee',
            columns='bucket_name',
            values='pub_number',
            aggfunc='count',
            fill_value=0
        )

        return matrix

    def get_assignee_fingerprint(self, assignee_name: str) -> Dict[str, pd.DataFrame]:
        """
        Get all visualization data filtered for a specific assignee

        Returns:
            Dictionary with keys: 'time_series', 'bucket_distribution', 'top_patents'
        """
        # Filter data for this assignee
        unique_filtered = self.data['unique_by_assignee'][
            self.data['unique_by_assignee']['assignee'] == assignee_name
        ]
        paired_filtered = self.data['paired_by_assignee'][
            self.data['paired_by_assignee']['assignee'] == assignee_name
        ]

        # Time series
        time_series = unique_filtered.groupby(
            pd.Grouper(key='filing_date', freq='Y')
        ).size().reset_index(name='count')

        # Bucket distribution
        bucket_dist = paired_filtered['bucket_name'].value_counts().reset_index(name='count')

        # Top patents (by bucket score if available)
        if 'score' in paired_filtered.columns:
            top_patents = paired_filtered.nlargest(10, 'score')[
                ['pub_number', 'title', 'bucket_name', 'score', 'filing_date']
            ]
        else:
            top_patents = paired_filtered.head(10)[
                ['pub_number', 'title', 'bucket_name', 'filing_date']
            ]

        return {
            'time_series': time_series,
            'bucket_distribution': bucket_dist,
            'top_patents': top_patents
        }
```

#### 3.3.2 `ChartGenerator`

**Purpose:** Abstract interface for creating charts (delegates to Plotly/Matplotlib)

```python
# app/visualizations/chart_generator.py

from typing import Literal, Optional, Dict, Any
import pandas as pd
from pathlib import Path
from .plotly_charts import PlotlyChartBuilder
from .matplotlib_charts import MatplotlibChartBuilder

ChartType = Literal[
    'applications_over_time',
    'top_assignees',
    'buckets_over_time',
    'bucket_distribution',
    'assignee_heatmap',
    'fingerprint_multiview'
]

class ChartGenerator:
    """Factory for creating visualization charts"""

    def __init__(self, backend: Literal['plotly', 'matplotlib'] = 'plotly'):
        self.backend = backend

        if backend == 'plotly':
            self.builder = PlotlyChartBuilder()
        else:
            self.builder = MatplotlibChartBuilder()

    def generate(self, chart_type: ChartType, data: pd.DataFrame,
                 **kwargs) -> Any:
        """
        Generate a chart

        Args:
            chart_type: Type of chart to generate
            data: DataFrame with data
            **kwargs: Chart-specific options

        Returns:
            Plotly Figure object or Matplotlib Figure object
        """
        method = getattr(self.builder, chart_type)
        return method(data, **kwargs)

    def save_to_file(self, chart, output_path: Path,
                     format: Literal['html', 'png', 'svg'] = 'html'):
        """Save chart to file"""
        if self.backend == 'plotly':
            if format == 'html':
                chart.write_html(output_path)
            else:
                chart.write_image(output_path)  # Requires kaleido
        else:
            chart.savefig(output_path, format=format, dpi=150, bbox_inches='tight')

    def to_base64_png(self, chart) -> str:
        """Convert chart to base64 PNG for embedding in Flet"""
        import io
        import base64

        if self.backend == 'plotly':
            # Convert Plotly to static image
            img_bytes = chart.to_image(format='png', width=1200, height=600)
            return base64.b64encode(img_bytes).decode()
        else:
            # Matplotlib to bytes
            buf = io.BytesIO()
            chart.savefig(buf, format='png', dpi=150, bbox_inches='tight')
            buf.seek(0)
            return base64.b64encode(buf.read()).decode()
```

#### 3.3.3 `PlotlyChartBuilder`

**Purpose:** Plotly-specific chart implementations

```python
# app/visualizations/plotly_charts.py

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Optional

class PlotlyChartBuilder:
    """Builds interactive Plotly charts for patent data"""

    def applications_over_time(self, data: pd.DataFrame,
                               date_column: str = 'filing_date',
                               title: str = "Patent Applications Over Time") -> go.Figure:
        """Line chart of applications over time"""
        fig = px.line(
            data,
            x=date_column,
            y='count',
            title=title,
            labels={'count': 'Number of Patents', date_column: 'Filing Date'},
            markers=True
        )

        fig.update_layout(
            hovermode='x unified',
            template='plotly_white',
            font=dict(size=12),
            height=500
        )

        return fig

    def top_assignees(self, data: pd.DataFrame,
                     top_n: int = 20,
                     title: str = "Top Assignees by Patent Count") -> go.Figure:
        """Horizontal bar chart of top assignees"""
        # Sort by count descending
        data = data.sort_values('count', ascending=True)  # Ascending for horizontal

        fig = go.Figure(go.Bar(
            x=data['count'],
            y=data['assignee'],
            orientation='h',
            marker=dict(color='#1f77b4'),
            text=data['count'],
            textposition='outside'
        ))

        fig.update_layout(
            title=title,
            xaxis_title='Number of Patents',
            yaxis_title='Assignee',
            template='plotly_white',
            height=max(500, top_n * 25),  # Dynamic height based on bars
            margin=dict(l=200)  # Space for long assignee names
        )

        return fig

    def buckets_over_time(self, data: pd.DataFrame,
                         date_column: str = 'filing_date',
                         title: str = "Patent Buckets Over Time") -> go.Figure:
        """Stacked area chart of buckets over time"""
        # Assume data has date column + bucket columns
        bucket_cols = [col for col in data.columns if col != date_column]

        fig = go.Figure()

        for bucket in bucket_cols:
            fig.add_trace(go.Scatter(
                x=data[date_column],
                y=data[bucket],
                mode='lines',
                name=bucket,
                stackgroup='one',  # Stacked area
                hovertemplate=f'{bucket}: %{{y}}<extra></extra>'
            ))

        fig.update_layout(
            title=title,
            xaxis_title='Date',
            yaxis_title='Number of Patents',
            hovermode='x unified',
            template='plotly_white',
            height=500,
            legend=dict(orientation='v', yanchor='top', y=1, xanchor='left', x=1.05)
        )

        return fig

    def bucket_distribution(self, data: pd.DataFrame,
                           title: str = "Patent Distribution by Bucket") -> go.Figure:
        """Pie chart or bar chart of bucket distribution"""
        fig = px.pie(
            data,
            names='bucket_name',
            values='count',
            title=title,
            hole=0.3  # Donut chart
        )

        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(template='plotly_white', height=500)

        return fig

    def assignee_heatmap(self, data: pd.DataFrame,
                        title: str = "Assignee-Bucket Heatmap") -> go.Figure:
        """Heatmap of assignee × bucket matrix"""
        fig = go.Figure(go.Heatmap(
            z=data.values,
            x=data.columns,
            y=data.index,
            colorscale='Blues',
            text=data.values,
            texttemplate='%{text}',
            textfont=dict(size=10),
            hovertemplate='Assignee: %{y}<br>Bucket: %{x}<br>Patents: %{z}<extra></extra>'
        ))

        fig.update_layout(
            title=title,
            xaxis_title='Bucket',
            yaxis_title='Assignee',
            template='plotly_white',
            height=max(500, len(data.index) * 30),
            margin=dict(l=200)
        )

        return fig

    def fingerprint_multiview(self, data_dict: dict,
                              assignee_name: str) -> go.Figure:
        """Multi-panel fingerprint for a specific assignee"""
        from plotly.subplots import make_subplots

        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                'Applications Over Time',
                'Bucket Distribution',
                'Top Patents by Score',
                'Bucket Strength'
            ),
            specs=[
                [{'type': 'scatter'}, {'type': 'pie'}],
                [{'type': 'table'}, {'type': 'bar'}]
            ]
        )

        # Row 1, Col 1: Time series
        time_data = data_dict['time_series']
        fig.add_trace(
            go.Scatter(x=time_data['filing_date'], y=time_data['count'], mode='lines+markers'),
            row=1, col=1
        )

        # Row 1, Col 2: Pie chart
        bucket_data = data_dict['bucket_distribution']
        fig.add_trace(
            go.Pie(labels=bucket_data['bucket_name'], values=bucket_data['count']),
            row=1, col=2
        )

        # Row 2, Col 1: Table of top patents
        top_patents = data_dict['top_patents']
        fig.add_trace(
            go.Table(
                header=dict(values=list(top_patents.columns)),
                cells=dict(values=[top_patents[col] for col in top_patents.columns])
            ),
            row=2, col=1
        )

        # Row 2, Col 2: Bucket strengths
        fig.add_trace(
            go.Bar(x=bucket_data['count'], y=bucket_data['bucket_name'], orientation='h'),
            row=2, col=2
        )

        fig.update_layout(
            title_text=f"Patent Fingerprint: {assignee_name}",
            height=900,
            showlegend=False,
            template='plotly_white'
        )

        return fig
```

#### 3.3.4 `PowerPointExporter`

**Purpose:** Generate PowerPoint presentations with embedded charts

```python
# app/visualizations/ppt_exporter.py

from pptx import Presentation
from pptx.util import Inches, Pt
from pathlib import Path
import pandas as pd
from typing import List, Dict, Any
import io
from PIL import Image

class PowerPointExporter:
    """Exports visualization charts to PowerPoint presentation"""

    def __init__(self, template_path: Optional[Path] = None):
        if template_path and template_path.exists():
            self.prs = Presentation(template_path)
        else:
            self.prs = Presentation()  # Blank presentation

        self.slide_width = self.prs.slide_width
        self.slide_height = self.prs.slide_height

    def add_title_slide(self, title: str, subtitle: str):
        """Add title slide"""
        slide_layout = self.prs.slide_layouts[0]  # Title slide layout
        slide = self.prs.slides.add_slide(slide_layout)

        slide.shapes.title.text = title
        slide.placeholders[1].text = subtitle

    def add_chart_slide(self, title: str, chart_image: bytes,
                       notes: Optional[str] = None):
        """
        Add slide with chart image and optional notes

        Args:
            title: Slide title
            chart_image: PNG image bytes
            notes: Speaker notes or insights
        """
        slide_layout = self.prs.slide_layouts[5]  # Blank layout
        slide = self.prs.slides.add_slide(slide_layout)

        # Add title
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.3),
            self.slide_width - Inches(1), Inches(0.8)
        )
        title_frame = title_box.text_frame
        title_frame.text = title
        title_frame.paragraphs[0].font.size = Pt(28)
        title_frame.paragraphs[0].font.bold = True

        # Add chart image
        img_stream = io.BytesIO(chart_image)
        img = Image.open(img_stream)

        # Calculate aspect ratio to fit slide
        max_width = self.slide_width - Inches(1)
        max_height = self.slide_height - Inches(2)

        aspect = img.width / img.height
        if aspect > 1:  # Wide image
            width = min(max_width, Inches(9))
            height = width / aspect
        else:  # Tall image
            height = min(max_height, Inches(5))
            width = height * aspect

        left = (self.slide_width - width) / 2
        top = Inches(1.2)

        slide.shapes.add_picture(img_stream, left, top, width, height)

        # Add notes
        if notes:
            notes_slide = slide.notes_slide
            text_frame = notes_slide.notes_text_frame
            text_frame.text = notes

    def add_standard_visualizations(self, data_processor, chart_generator):
        """
        Add all standard visualization slides

        Args:
            data_processor: MergedDataProcessor instance
            chart_generator: ChartGenerator instance
        """
        # Slide 1: Applications over time
        time_data = data_processor.get_applications_over_time()
        chart = chart_generator.generate('applications_over_time', time_data)
        img_bytes = chart_generator.to_base64_png(chart)
        self.add_chart_slide(
            "Patent Applications Over Time",
            img_bytes,
            notes="Shows filing trends across the analysis period. "
                  "Identify growth or decline in innovation activity."
        )

        # Slide 2: Top assignees
        assignee_data = data_processor.get_top_assignees(top_n=15)
        chart = chart_generator.generate('top_assignees', assignee_data)
        img_bytes = chart_generator.to_base64_png(chart)
        self.add_chart_slide(
            "Top 15 Assignees by Patent Count",
            img_bytes,
            notes="Leading companies in this technology space. "
                  "Consider partnerships or competitive monitoring."
        )

        # Slide 3: Buckets over time
        bucket_time_data = data_processor.get_buckets_over_time()
        chart = chart_generator.generate('buckets_over_time', bucket_time_data)
        img_bytes = chart_generator.to_base64_png(chart)
        self.add_chart_slide(
            "Technology Bucket Trends Over Time",
            img_bytes,
            notes="Evolution of technology focus areas. "
                  "Emerging vs declining technology trajectories."
        )

        # Slide 4: Assignee-bucket heatmap
        heatmap_data = data_processor.get_assignee_bucket_matrix(top_assignees=15)
        chart = chart_generator.generate('assignee_heatmap', heatmap_data)
        img_bytes = chart_generator.to_base64_png(chart)
        self.add_chart_slide(
            "Competitive Landscape: Assignee-Bucket Matrix",
            img_bytes,
            notes="Identifies which companies are strong in which technology areas. "
                  "White space analysis for opportunity identification."
        )

    def add_assignee_fingerprint_slides(self, data_processor, chart_generator,
                                        assignee_names: List[str]):
        """Add fingerprint slides for specific assignees"""
        for assignee in assignee_names:
            fingerprint_data = data_processor.get_assignee_fingerprint(assignee)

            # Multi-panel view
            chart = chart_generator.generate('fingerprint_multiview', fingerprint_data, assignee_name=assignee)
            img_bytes = chart_generator.to_base64_png(chart)
            self.add_chart_slide(
                f"Technology Fingerprint: {assignee}",
                img_bytes,
                notes=f"Comprehensive view of {assignee}'s patent portfolio "
                      f"in this technology space."
            )

    def save(self, output_path: Path):
        """Save presentation to file"""
        self.prs.save(output_path)
        return output_path
```

### 3.4 Flet UI Integration

**New Tab: Visualizations**

```python
# flet_app.py (modifications)

class PatentAnalyzerApp:
    def __init__(self, page: ft.Page):
        # ... existing initialization ...

        # Add visualization state
        self.state['viz_data_processor'] = None
        self.state['viz_chart_generator'] = None
        self.state['selected_charts'] = []

    def build_visualizations_tab(self):
        """Build the visualizations tab UI"""
        from app.visualizations.data_processor import MergedDataProcessor
        from app.visualizations.chart_generator import ChartGenerator
        from app.visualizations.ppt_exporter import PowerPointExporter

        # File picker for Excel upload
        def on_excel_selected(e: ft.FilePickerResultEvent):
            if e.files:
                excel_path = Path(e.files[0].path)
                self.state['viz_data_processor'] = MergedDataProcessor(excel_path)
                self.state['viz_chart_generator'] = ChartGenerator(backend='matplotlib')

                # Update UI to show available charts
                self.update_chart_selection()
                self.page.update()

        excel_picker = ft.FilePicker(on_result=on_excel_selected)
        self.page.overlay.append(excel_picker)

        upload_button = ft.ElevatedButton(
            "Upload Merged Excel File",
            icon=ft.icons.UPLOAD_FILE,
            on_click=lambda _: excel_picker.pick_files(
                allowed_extensions=['xlsx', 'xls']
            )
        )

        # Chart selection
        chart_options = ft.Column([
            ft.Checkbox(label="Applications Over Time", value=True, data='applications_over_time'),
            ft.Checkbox(label="Top Assignees", value=True, data='top_assignees'),
            ft.Checkbox(label="Buckets Over Time", value=True, data='buckets_over_time'),
            ft.Checkbox(label="Assignee-Bucket Heatmap", value=True, data='assignee_heatmap'),
        ])

        # Preview area (static charts)
        preview_area = ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            controls=[]
        )

        def generate_preview(e):
            """Generate static preview charts"""
            processor = self.state['viz_data_processor']
            generator = self.state['viz_chart_generator']

            if not processor or not generator:
                self.show_snackbar("Please upload Excel file first", error=True)
                return

            preview_area.controls.clear()

            # Generate each selected chart
            for checkbox in chart_options.controls:
                if checkbox.value:
                    chart_type = checkbox.data

                    # Get data
                    if chart_type == 'applications_over_time':
                        data = processor.get_applications_over_time()
                    elif chart_type == 'top_assignees':
                        data = processor.get_top_assignees(top_n=15)
                    elif chart_type == 'buckets_over_time':
                        data = processor.get_buckets_over_time()
                    elif chart_type == 'assignee_heatmap':
                        data = processor.get_assignee_bucket_matrix(top_assignees=15)

                    # Generate chart
                    chart = generator.generate(chart_type, data)
                    img_base64 = generator.to_base64_png(chart)

                    # Add to preview
                    preview_area.controls.append(
                        ft.Container(
                            content=ft.Column([
                                ft.Text(checkbox.label, size=18, weight=ft.FontWeight.BOLD),
                                ft.Image(
                                    src_base64=img_base64,
                                    width=900,
                                    height=500,
                                    fit=ft.ImageFit.CONTAIN
                                ),
                                ft.Row([
                                    ft.IconButton(
                                        icon=ft.icons.OPEN_IN_BROWSER,
                                        tooltip="Open interactive version",
                                        on_click=lambda e, ct=chart_type: self.open_interactive_chart(ct)
                                    ),
                                    ft.IconButton(
                                        icon=ft.icons.DOWNLOAD,
                                        tooltip="Download PNG",
                                        on_click=lambda e, c=chart: self.download_chart(c)
                                    )
                                ])
                            ]),
                            padding=20,
                            border=ft.border.all(1, ft.colors.GREY_400),
                            border_radius=10,
                            margin=ft.margin.only(bottom=20)
                        )
                    )

            self.page.update()

        def export_to_ppt(e):
            """Export selected charts to PowerPoint"""
            processor = self.state['viz_data_processor']
            generator = self.state['viz_chart_generator']

            if not processor or not generator:
                self.show_snackbar("Please upload Excel file first", error=True)
                return

            # Create PowerPoint
            exporter = PowerPointExporter()
            exporter.add_title_slide(
                "Patent Landscape Analysis",
                f"Generated on {datetime.now().strftime('%Y-%m-%d')}"
            )
            exporter.add_standard_visualizations(processor, generator)

            # Save
            output_path = Path.home() / "Desktop" / f"PatentLandscape_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pptx"
            exporter.save(output_path)

            self.show_snackbar(f"PowerPoint saved to {output_path}")

        preview_button = ft.ElevatedButton(
            "Generate Preview",
            icon=ft.icons.PREVIEW,
            on_click=generate_preview
        )

        export_button = ft.ElevatedButton(
            "Export to PowerPoint",
            icon=ft.icons.SLIDESHOW,
            on_click=export_to_ppt,
            bgcolor=ft.colors.GREEN_700,
            color=ft.colors.WHITE
        )

        return ft.Column([
            ft.Text("Data Visualization", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(),
            upload_button,
            ft.Divider(),
            ft.Text("Select Charts to Generate:", size=16),
            chart_options,
            ft.Row([preview_button, export_button], spacing=10),
            ft.Divider(),
            ft.Text("Preview:", size=16),
            preview_area
        ], scroll=ft.ScrollMode.AUTO, expand=True)

    def open_interactive_chart(self, chart_type: str):
        """Open interactive Plotly chart in browser"""
        import webbrowser
        import tempfile

        processor = self.state['viz_data_processor']
        generator_interactive = ChartGenerator(backend='plotly')

        # Get data
        if chart_type == 'applications_over_time':
            data = processor.get_applications_over_time()
        elif chart_type == 'top_assignees':
            data = processor.get_top_assignees(top_n=20)
        elif chart_type == 'buckets_over_time':
            data = processor.get_buckets_over_time()
        elif chart_type == 'assignee_heatmap':
            data = processor.get_assignee_bucket_matrix(top_assignees=20)

        # Generate Plotly chart
        chart = generator_interactive.generate(chart_type, data)

        # Save to temp HTML
        temp_file = Path(tempfile.gettempdir()) / f"{chart_type}_{id(self)}.html"
        chart.write_html(temp_file)

        # Open in browser
        webbrowser.open(temp_file.as_uri())
```

---

## 4. Alternative Architectures Considered

### 4.1 Option: Keep Streamlit for Visualizations

**Pros:**
- ✅ Excellent built-in charting support
- ✅ Faster development time
- ✅ No workarounds needed

**Cons:**
- ❌ Maintains two separate UIs (Streamlit + Flet)
- ❌ Requires running web server for visualizations
- ❌ Inconsistent user experience

**Verdict:** Not recommended unless Flet proves too limiting

### 4.2 Option: Separate Visualization Tool (Standalone)

**Approach:**
- Build standalone Python script that:
  1. Reads merged Excel file
  2. Generates all charts
  3. Outputs PowerPoint directly
- Run from command line or simple GUI

**Pros:**
- ✅ Simple, focused tool
- ✅ No UI framework limitations
- ✅ Easy to maintain

**Cons:**
- ❌ No integration with existing Flet app
- ❌ No interactive exploration
- ❌ Limited to batch processing

**Verdict:** Good as interim solution while building Flet integration

### 4.3 Option: Web-Based Dashboard (Dash/Streamlit/Gradio)

**Approach:**
- Build separate web dashboard for visualizations
- Link from Flet app (button opens browser)

**Pros:**
- ✅ Full interactivity with Plotly/Dash
- ✅ Can share dashboard URL with team
- ✅ Professional data exploration experience

**Cons:**
- ❌ Requires running separate server
- ❌ Complexity of multi-app architecture
- ❌ Deployment overhead

**Verdict:** Consider for future enhancement if visualization becomes central feature

---

## 5. Build Specification

**Build incrementally. Core functionality first, then enhancements.**

### Core Foundation (Build This First)

**Project Structure:**
```
patent-landscape-viz/
├── app.py                    # Main Dash application
├── requirements.txt
├── data/
│   ├── processor.py         # MergedDataProcessor class
│   └── validator.py         # Schema validation
├── charts/
│   ├── base.py              # BaseChart class with theme application
│   ├── top_assignees.py
│   ├── applications_over_time.py
│   ├── buckets_over_time.py
│   ├── bucket_heatmap.py
│   └── fingerprint.py
├── themes/
│   ├── professional.json
│   ├── corporate_blue.json
│   ├── monochrome.json
│   └── vibrant.json
├── export/
│   ├── ppt_generator.py
│   └── image_exporter.py
└── utils/
    ├── theme_loader.py
    └── config.py
```

**Start Point - Minimal Working App:**
1. `app.py` with basic Dash layout (header + upload + content)
2. File upload component (dcc.Upload with drag-drop)
3. `MergedDataProcessor` - loads 4 Excel tabs, validates schema
4. ONE chart implementation: "Top Assignees" horizontal bar chart
5. Display chart in `dcc.Graph` component

**Test:** Upload C&DLitterMerged.xlsx → chart appears at http://localhost:8050

---

### Chart Library (Complete Visualization Set)

**Required Charts:**

**1. Top Assignees (Horizontal Bar Chart)**
```python
# charts/top_assignees.py
def create_chart(df, top_n=15, use_split_ownership=True, theme=None):
    """
    Data source: Unique_byAssignee if use_split_ownership else Unique_noAssigneeDup
    X-axis: Patent count
    Y-axis: assignee_norm (sorted descending)
    Features:
    - Hover: assignee name, count, percentage of total
    - Click: filter other charts to this assignee
    - Value labels on bars (right side, outside)
    """
```

**2. Applications Over Time (Line Chart)**
```python
# charts/applications_over_time.py
def create_chart(df, freq='Y', start_year=None, end_year=None, theme=None):
    """
    Data source: Unique_noAssigneeDup or Unique_byAssignee
    X-axis: Application Date (grouped by freq: 'Y', 'Q', 'M')
    Y-axis: Count of patents
    Features:
    - Markers on data points
    - Hover: date, count
    - Optional: trend line
    """
```

**3. Buckets Over Time (Stacked Area Chart)**
```python
# charts/buckets_over_time.py
def create_chart(df, freq='Y', theme=None):
    """
    Data source: Paired_noAssigneeDup
    X-axis: Application Date (grouped by freq)
    Y-axis: Count of patents
    Series: Each bucket (stacked)
    Features:
    - Hover: date, bucket, count
    - Legend: bucket names (clickable to hide/show)
    - Stacked area fill
    """
```

**4. Bucket Heatmap (Heatmap)**
```python
# charts/bucket_heatmap.py
def create_chart(df, top_assignees=15, theme=None):
    """
    Data source: Paired_byAssignee
    Rows: Top N assignees (by total patent count)
    Columns: All buckets
    Values: Count of patents in each assignee-bucket combination
    Features:
    - Hover: assignee, bucket, count
    - Color scale: white (0) → dark blue (max)
    - Value labels in cells
    """
```

**5. Fingerprint (Multi-Panel)**
```python
# charts/fingerprint.py
def create_chart(df_unique, df_paired, assignee_name, theme=None):
    """
    Layout: 2×2 grid using plotly.subplots
    Panel 1: Applications over time (line chart, filtered to assignee)
    Panel 2: Bucket distribution (donut chart, filtered to assignee)
    Panel 3: Top patents table (pub_number, title, bucket, score)
    Panel 4: Bucket strength (horizontal bar, patent count per bucket)
    """
```

---

### Theme System

**Theme JSON Structure:**
```json
{
  "name": "Professional",
  "fonts": {
    "family": "Arial",
    "title_size": 24,
    "axis_size": 14
  },
  "colors": {
    "palette": ["#3498DB", "#E74C3C", "#2ECC71", "#F39C12"],
    "background": "#FFFFFF",
    "gridcolor": "#ECF0F1"
  },
  "layout": {
    "margin": {"l": 100, "r": 50, "t": 80, "b": 80},
    "showgrid": true
  },
  "chart_specific": {
    "bar_chart": {
      "bargap": 0.15,
      "show_values": true
    }
  }
}
```

**ThemeLoader Implementation:**
```python
# utils/theme_loader.py
class ThemeLoader:
    def load_theme(self, theme_name: str) -> dict
    def apply_to_figure(self, fig, theme: dict) -> None
    def save_custom_theme(self, theme: dict, filename: str) -> None
    def get_available_themes(self) -> List[str]
```

**BaseChart Class:**
```python
# charts/base.py
class BaseChart:
    def __init__(self, theme: dict):
        self.theme = theme

    def apply_theme(self, fig):
        """Apply theme to Plotly figure"""
        fig.update_layout(
            font=dict(
                family=self.theme['fonts']['family'],
                size=self.theme['fonts']['axis_size']
            ),
            plot_bgcolor=self.theme['colors']['background'],
            paper_bgcolor=self.theme['colors']['background'],
            colorway=self.theme['colors']['palette'],
            # ... apply all theme properties
        )
        return fig
```

---

### UI Layout (Dash Components)

**Main App Structure:**
```python
# app.py
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            # SIDEBAR (25% width)
            html.H3("Data Upload"),
            dcc.Upload(id='upload-excel', children=...),
            html.Hr(),
            html.H3("Chart Selection"),
            dcc.RadioItems(id='chart-selector', options=[
                {'label': 'Top Assignees', 'value': 'top_assignees'},
                {'label': 'Applications Over Time', 'value': 'app_time'},
                {'label': 'Buckets Over Time', 'value': 'bucket_time'},
                {'label': 'Bucket Heatmap', 'value': 'heatmap'},
                {'label': 'Fingerprint', 'value': 'fingerprint'}
            ]),
            html.Hr(),
            html.H3("Chart Controls"),
            html.Label("Top N:"),
            dcc.Slider(id='top-n-slider', min=5, max=30, value=15),
            dcc.Checklist(id='split-ownership', options=[
                {'label': 'Split joint ownership', 'value': 'split'}
            ]),
            html.Hr(),
            html.H3("Style Editor"),
            html.Label("Theme:"),
            dcc.Dropdown(id='theme-selector', options=[...]),
            dcc.Input(id='color-picker', type='color'),
            # ... more style controls
        ], width=3),

        dbc.Col([
            # MAIN CONTENT (75% width)
            dcc.Graph(id='main-chart', style={'height': '600px'}),
            html.Div([
                dbc.Button("Download PNG", id='btn-download-png'),
                dbc.Button("Add to PPT Queue", id='btn-add-queue'),
            ])
        ], width=9)
    ]),

    dbc.Row([
        # FOOTER (PPT Queue)
        html.Div(id='ppt-queue-display'),
        dbc.Button("Generate PowerPoint", id='btn-generate-ppt')
    ])
], fluid=True)
```

**Callbacks:**
```python
@app.callback(
    Output('main-chart', 'figure'),
    [Input('upload-excel', 'contents'),
     Input('chart-selector', 'value'),
     Input('top-n-slider', 'value'),
     Input('split-ownership', 'value'),
     Input('theme-selector', 'value')]
)
def update_chart(excel_contents, chart_type, top_n, split_ownership, theme_name):
    # Load data from upload
    # Select appropriate chart generator
    # Apply theme
    # Return Plotly figure
    pass
```

---

### PowerPoint Export

**PPTGenerator Class:**
```python
# export/ppt_generator.py
class PPTGenerator:
    def __init__(self, template_path: Optional[Path] = None):
        if template_path:
            self.prs = Presentation(template_path)
        else:
            self.prs = Presentation()

    def add_title_slide(self, title: str, subtitle: str)

    def add_chart_slide(self, title: str, fig, theme: dict):
        """
        Convert Plotly figure to PNG using kaleido
        Add slide with title and chart image
        """
        # Convert figure to PNG bytes
        img_bytes = fig.to_image(format='png', width=1200, height=600, scale=2)

        # Create slide
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[5])

        # Add title
        # Add image
        # Position and size

    def save(self, output_path: Path) -> Path
```

**Queue System:**
```python
# Store in dcc.Store component
ppt_queue = dcc.Store(id='ppt-queue', data=[])

# Add to queue callback
@app.callback(
    Output('ppt-queue', 'data'),
    Input('btn-add-queue', 'n_clicks'),
    State('main-chart', 'figure'),
    State('ppt-queue', 'data')
)
def add_to_queue(n_clicks, current_figure, queue):
    if n_clicks:
        queue.append({
            'figure': current_figure,
            'title': get_chart_title(),
            'timestamp': datetime.now().isoformat()
        })
    return queue

# Generate PPT callback
@app.callback(
    Output('download-ppt', 'data'),
    Input('btn-generate-ppt', 'n_clicks'),
    State('ppt-queue', 'data'),
    State('theme-selector', 'value')
)
def generate_ppt(n_clicks, queue, theme_name):
    if n_clicks and queue:
        generator = PPTGenerator()
        theme = ThemeLoader().load_theme(theme_name)

        for item in queue:
            fig = go.Figure(item['figure'])
            generator.add_chart_slide(item['title'], fig, theme)

        output_path = Path(tempfile.gettempdir()) / f"landscape_{datetime.now():%Y%m%d_%H%M%S}.pptx"
        generator.save(output_path)

        return dcc.send_file(output_path)
```

---

### Data Validation

**Schema Validator:**
```python
# data/validator.py
class ExcelValidator:
    REQUIRED_SHEETS = ['Unique_noAssigneeDup', 'Paired_noAssigneeDup',
                       'Unique_byAssignee', 'Paired_byAssignee']

    REQUIRED_COLUMNS = {
        'all': ['publication_number', 'assignee_norm', 'Application Date'],
        'paired': ['bucket']  # Additional for Paired tabs
    }

    def validate(self, excel_path: Path) -> Tuple[bool, List[str]]:
        """Returns (is_valid, error_messages)"""
        errors = []

        xl = pd.ExcelFile(excel_path)

        # Check sheets exist
        for sheet in self.REQUIRED_SHEETS:
            if sheet not in xl.sheet_names:
                errors.append(f"Missing required sheet: {sheet}")

        # Check columns exist
        for sheet in self.REQUIRED_SHEETS:
            df = pd.read_excel(xl, sheet_name=sheet, nrows=1)
            for col in self.REQUIRED_COLUMNS['all']:
                if col not in df.columns:
                    errors.append(f"Sheet '{sheet}' missing column: {col}")

        return len(errors) == 0, errors
```

---

## 6. Relationship to Existing Tools

### 6.1 Merge Tool (Remains Separate)

**Decision: Keep merge tool completely separate**

The existing Themis-Patsnap merge tool:
- Takes Themis landscape database output
- Fetches additional fields from Patsnap API
- Performs assignee normalization (parent companies, aliases, misprints)
- Outputs Excel with 4 tabs: `Unique_noAssigneeDup`, `Paired_noAssigneeDup`, `Unique_byAssignee`, `Paired_byAssignee`

**This tool remains unchanged.** The Dash visualization app simply reads its Excel output.

**Workflow:**
```
1. Run Themis Analysis → landscape.db
2. Run Merge Tool → C&DLitterMerged.xlsx
3. Open Dash Viz App → Upload Excel → Generate charts → Export PowerPoint
```

**Rationale:**
- ✅ No risk of breaking working merge tool
- ✅ Separation of concerns (data preparation vs. visualization)
- ✅ Flexibility (viz tool can work with any Excel matching the schema)
- ✅ Easier testing and maintenance

### 6.2 Flet Patent Analyzer (No Integration)

**Decision: Dash app is completely standalone, NO integration with Flet**

The existing Flet Patent Analyzer app (flet_app.py):
- Handles Themis database analysis
- Provides chatbot interface
- Manages patent search and embeddings

**The Dash visualization app is a separate tool** that operates independently.

**Rationale:**
- ✅ Simpler architecture (no complex integration needed)
- ✅ Flet's charting limitations avoid (Dash purpose-built for viz)
- ✅ Focused tools: Flet for analysis, Dash for visualization
- ✅ Can be developed and deployed independently

**Potential Future Integration:**
- If desired later, could add a "Launch Visualizer" button in Flet that opens Dash app in browser
- Could share data via temporary files or API calls
- **Not recommended for MVP** - adds complexity without significant benefit

---

## 7. Data Flow Diagrams

### Proposed End-to-End Workflow

```
┌────────────────────────────────────────────────────────────────────┐
│ USER WORKFLOW (Proposed)                                           │
└────────────────────────────────────────────────────────────────────┘

1. Run Themis Analysis (External Tool)
   ↓
   Output: landscape.db or results.csv

2. Run Merge Tool (Separate Python Script)
   ↓
   Input: landscape.db
   ↓
   Processing:
   - Fetch Patsnap data
   - Normalize assignees
   - Create 4 data views
   ↓
   Output: C&DLitterMerged.xlsx

3. Open Flet Patent Analyzer App
   ↓
   Go to "Visualizations" Tab
   ↓
   Upload: C&DLitterMerged.xlsx
   ↓
   App reads 4 tabs:
   - Unique
   - Paired
   - Unique by Assignee
   - Paired by Assignee

4. Select Charts:
   ☑ Applications Over Time
   ☑ Top Assignees
   ☑ Buckets Over Time
   ☑ Assignee Heatmap
   ↓
   Click "Generate Preview"

5. View Static Previews (Matplotlib PNGs)
   ↓
   For each chart:
   - [🔍 Open Interactive] → Launches Plotly in browser
   - [💾 Download PNG] → Saves image file
   - [📊 Add to Deck] → Adds to PowerPoint queue

6. Customize (Optional)
   ↓
   - Select specific assignees for fingerprints
   - Adjust date ranges
   - Choose color schemes

7. Export to PowerPoint
   ↓
   Click "Generate PowerPoint"
   ↓
   Output: PatentLandscape_20260102.pptx
   ↓
   Opens PowerPoint on Desktop

8. Analyst Adds Insights
   ↓
   - Review slides
   - Add observations in notes
   - Optionally use Themis Chatbot for insights
   - Finalize formatting

9. Deliver to Client

┌────────────────────────────────────────────────────────────────────┐
│ TIME SAVINGS ESTIMATE                                              │
└────────────────────────────────────────────────────────────────────┘

Current Manual Process:
- Create pivot tables: 30 min
- Create charts: 45 min
- Format charts: 30 min
- Copy to PowerPoint: 20 min
- Add titles/labels: 15 min
TOTAL: ~2.5 hours

Proposed Automated Process:
- Upload Excel: 30 sec
- Select charts: 1 min
- Generate preview: 2 min
- Export to PPT: 1 min
- Review and customize: 30 min
TOTAL: ~35 minutes

SAVINGS: ~2 hours per analysis (80% reduction)
```

---

## 8. Technical Requirements

### 8.1 Python Dependencies

**Add to requirements.txt:**
```txt
# Existing dependencies
# ... (pandas, numpy, etc. already installed)

# NEW: Visualization
plotly>=5.18.0
matplotlib>=3.8.0
seaborn>=0.13.0  # Optional, for enhanced statistical plots
kaleido>=0.2.1   # For Plotly static image export (PNG/SVG)

# NEW: PowerPoint generation
python-pptx>=0.6.23

# NEW: Advanced data processing (optional)
scikit-learn>=1.3.0  # For clustering, dimensionality reduction
```

### 8.2 Environment Variables

**No new environment variables required** (uses existing OpenAI API key)

### 8.3 File System Structure

```
workspace/
├── visualizations/           # NEW directory
│   ├── temp/                # Temporary HTML files for Plotly
│   ├── exports/             # Exported PowerPoints
│   └── images/              # Saved PNG charts
│
├── presentations/           # NEW directory (optional)
│   └── templates/           # Custom PowerPoint templates
│
└── ... (existing structure)
```

---

## 9. Risk Assessment & Mitigation

### Risk 1: Flet Visualization Limitations
**Impact:** High
**Probability:** Medium
**Mitigation:**
- Use hybrid approach (static previews + browser for interactive)
- If Flet proves too limiting, fallback to standalone tool
- Monitor Flet roadmap for native charting features

### Risk 2: Excel Format Variability
**Impact:** Medium
**Probability:** Medium
**Mitigation:**
- Add robust Excel parsing with column name variations
- Implement validation step after upload (show column mapping UI)
- Provide clear error messages if format doesn't match expected

### Risk 3: Performance with Large Datasets
**Impact:** Medium
**Probability:** Low
**Mitigation:**
- Implement data sampling for preview (show subset, generate full for export)
- Add progress indicators for long operations
- Optimize DataFrame operations (vectorization, avoid loops)

### Risk 4: PowerPoint Template Compatibility
**Impact:** Low
**Probability:** Low
**Mitigation:**
- Start with simple layouts (title + image slides)
- Add template customization as enhancement
- Test with client's existing PowerPoint templates early

---

## 10. Success Metrics

### Quantitative
- **Time savings:** Target 80% reduction in slide deck creation time
- **Adoption rate:** 90%+ of analysts use tool within 1 month of release
- **Error reduction:** 50% fewer manual copy-paste errors

### Qualitative
- **User satisfaction:** Positive feedback on ease of use
- **Client impact:** Faster turnaround on deliverables
- **Consistency:** Standardized visual style across presentations

---

## 11. Quick Start Guide for Future Agents

**If you are an agent tasked with building this visualization tool, START HERE.**

### Critical Information

**What to Build:** Plotly Dash web application (standalone, NOT integrated with Flet)
**Purpose:** Automate PowerPoint slide creation from Themis-Patsnap merged Excel files
**User Need:** Replace manual Excel pivot chart creation (2.5 hours → 35 minutes)
**Key Requirement:** Charts must be fully customizable (better than Excel pivot charts)

### File Locations

**Planning Document:** `C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\workspace\VISUALIZATION_INTEGRATION_PLAN.md` (this file)

**Sample Excel File:** `C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\C&DLitterMerged.xlsx`
- **CRITICAL:** Use EXACT sheet names: `Unique_noAssigneeDup`, `Paired_noAssigneeDup`, `Unique_byAssignee`, `Paired_byAssignee`
- **CRITICAL:** Use EXACT column names: `publication_number`, `assignee_norm`, `Application Date`, `bucket`, etc.
- See Section 1.3 for complete schema

**New Project Directory:** Create `C:\Users\someb\OneDrive\Desktop\Dev\patent-landscape-viz\` (separate from existing codebase)

### Build Order

**1. Foundation:**
- Create directory: `patent-landscape-viz/`
- Install: `pip install dash dash-bootstrap-components plotly pandas openpyxl`
- Create `app.py` with basic Dash layout (see Section 2.3 for UI mockup)
- Implement file upload (drag-drop Excel)
- Implement `MergedDataProcessor` class (see Section 3.3.1 for exact column names)
- Build ONE chart: "Top Assignees" horizontal bar chart
- Test with actual `C&DLitterMerged.xlsx` file

**Success = Chart displays in browser at http://localhost:8050**

**2. Complete Chart Library:**
See Section 5 for all chart specifications

**3. Theme System:**
See Section 5 for ThemeLoader and BaseChart implementations

**4. PowerPoint Export:**
See Section 5 for PPTGenerator and queue system

**5. Fingerprint & Polish:**
See Section 5 for multi-panel layouts and advanced features

### Key Architecture Decisions (Do NOT Deviate)

✅ **Standalone Dash app** (NOT integrated with Flet)
✅ **Theme-based customization** (JSON config files)
✅ **PowerPoint export** using `python-pptx` + `kaleido`
✅ **No CLI** (browser interface only)
❌ **Do NOT integrate with merge tool** (it remains separate)
❌ **Do NOT integrate with Flet app** (separate tools)

### Required Charts

1. **Applications Over Time** - Line chart, filing date aggregated by year
2. **Top Assignees** - Horizontal bar chart, top 15-20 by patent count
3. **Buckets Over Time** - Stacked area chart, bucket trends
4. **Bucket Heatmap** - Assignee × Bucket matrix
5. **Fingerprint Slides** - Multi-panel view for specific assignees

### Critical Requirements

**Data Handling:**
- Use `assignee_norm` column (NOT `assignee`)
- Use `Application Date` column for dates (NOT `filing_date`)
- For joint ownership counts: use `*_byAssignee` tabs
- For unique patent counts: use `*_noAssigneeDup` tabs

**Customization:**
- Every chart must respect theme configuration
- Live updates when user changes colors/fonts/layout
- Can save custom themes to JSON files
- Preset themes: Professional, Corporate Blue, Monochrome, Vibrant

**User Experience:**
- Charts must be interactive (Plotly zoom, hover, pan)
- Must match or exceed Excel pivot chart quality
- PowerPoint export maintains custom styling
- One-click operations (no multi-step wizards)

### Dependencies

```bash
pip install dash>=2.14.0
pip install dash-bootstrap-components>=1.5.0
pip install plotly>=5.18.0
pip install kaleido>=0.2.1
pip install python-pptx>=0.6.23
pip install pandas openpyxl
```

### Testing

**Test File:** `C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\C&DLitterMerged.xlsx`
- 7 sheets total (use first 4 only)
- ~hundreds of patents
- Multiple assignees with joint ownership cases
- Multiple buckets per patent

**Test Cases:**
1. Upload Excel → verify 4 tabs loaded
2. Generate "Top Assignees" → verify chart displays
3. Change Top N slider → verify chart updates
4. Switch theme → verify colors change
5. Export PowerPoint → verify file downloads

### Common Pitfalls to Avoid

❌ **Do NOT use generic column names** (use exact names from Section 1.3)
❌ **Do NOT hardcode styling** (use theme system)
❌ **Do NOT create static images** (use interactive Plotly)
❌ **Do NOT integrate with Flet** (standalone app)
❌ **Do NOT build CLI** (browser interface only)

### Success Metrics

**MVP:**
- App runs in browser
- Can upload Excel file
- All 5 chart types display correctly
- Charts are interactive

**Production:**
- Full theme customization working
- PowerPoint export working
- Charts match/exceed Excel quality
- 80% time savings vs. manual process

---

## 12. Conclusion

**Architecture Decision: Plotly Dash Standalone Application**

**Rationale:**
- ✅ Superior chart customization vs. Excel pivot charts
- ✅ Purpose-built for interactive dashboards
- ✅ No Flet integration complexity
- ✅ Simpler architecture (standalone tool)
- ✅ Faster development (Dash has built-in components for this use case)

**Expected Outcomes:**
- **Time savings:** 80% reduction (2.5 hours → 35 minutes per presentation)
- **Quality improvement:** Publication-ready charts with consistent branding
- **Flexibility:** Full customization of every visual element
- **Scalability:** Foundation for batch processing, automated reporting

**Build Milestones:**
- **MVP:** Foundation + all 5 chart types working
- **Production:** Add theme system + PowerPoint export
- **Complete:** Add fingerprints, polish, error handling

**Next Steps:**
1. User approves this plan
2. Agent begins foundation implementation
3. Test with real Excel file
4. Iterate based on feedback
5. Deploy for analyst use

---

**Document Owner:** Claude (Frix)
**Last Updated:** 2026-01-02 (Updated to reflect Plotly Dash architecture decision)
**Status:** Final - Ready for Implementation
**Next Review:** After foundation implementation and initial testing

---

