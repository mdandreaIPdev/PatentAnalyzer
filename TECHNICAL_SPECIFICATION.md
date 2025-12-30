# Technical Specification: Standalone Patent Analysis Desktop Application

**Project:** Convert CLI-based patent analysis tool to standalone executable with GUI
**Target Users:** Small team (handful of trusted users) with non-technical backgrounds
**Delivery Format:** Single-file Windows executable (.exe)
**Version:** 1.0
**Date:** 2025-10-16

---

## 1. Executive Summary

Transform the existing CLI-based patent Q&A analysis tool into a self-contained desktop application that allows users to:
- Upload patent CSV files and question CSV files through a GUI
- Run analysis with a single button click
- View results in an interactive dashboard
- Save/load complete project files for sharing with colleagues
- Operate without any command-line knowledge or Python installation

---

## 2. System Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   PatentAnalysis.exe                        │
│                 (PyInstaller Bundle)                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │           Streamlit Multi-Page Application          │    │
│  ├────────────────────────────────────────────────────┤    │
│  │  Page 1: Upload & Configure                        │    │
│  │  Page 2: Run Analysis                              │    │
│  │  Page 3: View Results (existing dashboard)         │    │
│  │  Page 4: Project Management                        │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │         Core Processing Engine (existing)           │    │
│  ├────────────────────────────────────────────────────┤    │
│  │  • loader.py - CSV loading                         │    │
│  │  • embed.py - Text chunking & embedding            │    │
│  │  • match.py - Similarity matching                  │    │
│  │  • query_parser.py - Assignee extraction           │    │
│  │  • assignee_matcher.py - Fuzzy matching            │    │
│  │  • explain.py - LLM explanations                   │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │              Bundled Resources                      │    │
│  ├────────────────────────────────────────────────────┤    │
│  │  • OpenAI API Key (.env file)                      │    │
│  │  • Python 3.11 runtime                             │    │
│  │  • All dependencies (pandas, openai, etc.)         │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Application Structure

```
PatentAnalysisApp/
├── app/
│   ├── main.py                      # NEW: Streamlit app entry point
│   ├── pages/
│   │   ├── 1_📤_Upload.py          # NEW: File upload interface
│   │   ├── 2_⚙️_Configure.py       # NEW: Settings configuration
│   │   ├── 3_▶️_Run_Analysis.py    # NEW: Execute analysis
│   │   ├── 4_📊_Results.py         # MODIFIED: Existing dashboard
│   │   └── 5_💾_Projects.py        # NEW: Save/load projects
│   ├── project_manager.py           # NEW: .patentproj file handling
│   ├── app_state.py                 # NEW: Session state management
│   ├── ui_components.py             # NEW: Reusable UI widgets
│   │
│   ├── loader.py                    # EXISTING: No changes
│   ├── embed.py                     # EXISTING: No changes
│   ├── match.py                     # EXISTING: No changes
│   ├── query_parser.py              # EXISTING: No changes
│   ├── assignee_matcher.py          # EXISTING: No changes
│   ├── explain.py                   # EXISTING: No changes
│   ├── questions.py                 # EXISTING: No changes
│   └── config.py                    # EXISTING: No changes
│
├── .env                             # OpenAI API key (bundled)
├── build.spec                       # NEW: PyInstaller configuration
├── requirements.txt                 # Updated with streamlit
└── README_USER.md                   # NEW: End-user documentation
```

---

## 3. Functional Requirements

### 3.1 File Upload (Page 1)

**User Story:** As a user, I want to upload my patent and question files so I can analyze them without using the command line.

**Requirements:**
- **FR-1.1:** Accept CSV file upload for questions (single file)
- **FR-1.2:** Accept multiple CSV file uploads for patents (1-10 files)
- **FR-1.3:** Validate file format before acceptance
  - Questions CSV: Must have "Category" and "Question" columns (or just "Question")
  - Patents CSV: Must have required columns (Publication Number, Title, Abstract, Claims, Description)
- **FR-1.4:** Display file validation errors with clear messaging
- **FR-1.5:** Show file summary after upload:
  - Questions: X questions across Y categories
  - Patents: Z total patents from N files
- **FR-1.6:** Allow removing uploaded files and re-uploading
- **FR-1.7:** Persist uploaded files in session state across page navigation

**UI Mockup:**
```
┌─────────────────────────────────────────────────────┐
│ 📤 Upload Files                                     │
├─────────────────────────────────────────────────────┤
│                                                      │
│ Questions File:                                      │
│ ┌──────────────────────────────────────────────┐   │
│ │ 📄 Drag and drop CSV or click to browse      │   │
│ └──────────────────────────────────────────────┘   │
│ ✓ my_questions.csv (17 questions, 5 categories)    │
│                                                      │
│ Patent Files:                                        │
│ ┌──────────────────────────────────────────────┐   │
│ │ 📄 Drag and drop CSV(s) or click to browse   │   │
│ └──────────────────────────────────────────────┘   │
│ ✓ Masco_1-1000.csv (1000 patents)                  │
│ ✓ Masco_1001-2000.csv (1000 patents)               │
│ ✓ Masco_2001-3000.csv (1000 patents)               │
│                                                      │
│ Total: 3000 patents across 3 files                  │
│                                                      │
│         [Clear All]  [Next: Configure →]            │
└─────────────────────────────────────────────────────┘
```

### 3.2 Configuration (Page 2)

**User Story:** As a user, I want to configure analysis settings so I can customize the matching behavior.

**Requirements:**
- **FR-2.1:** Similarity threshold slider (0.0 - 1.0, default: 0.40)
- **FR-2.2:** Top K matches per question (integer input, default: 100)
- **FR-2.3:** Enable/disable assignee filtering (checkbox, default: True)
- **FR-2.4:** Enforce unique patents (checkbox, default: True)
- **FR-2.5:** Display tooltips explaining each setting
- **FR-2.6:** Save settings to session state
- **FR-2.7:** Provide "Reset to Defaults" button

**UI Mockup:**
```
┌─────────────────────────────────────────────────────┐
│ ⚙️ Analysis Settings                                │
├─────────────────────────────────────────────────────┤
│                                                      │
│ Similarity Threshold: [====●====] 0.40              │
│ ℹ️ Higher = more strict matches (0.0 - 1.0)         │
│                                                      │
│ Top Matches per Question: [100___]                  │
│ ℹ️ Maximum number of patents to find per question   │
│                                                      │
│ ☑ Enable Assignee Filtering                        │
│ ℹ️ Parse company names from questions and filter    │
│                                                      │
│ ☑ Enforce Unique Patents                           │
│ ℹ️ Each patent assigned to only one question        │
│                                                      │
│         [Reset Defaults]  [Next: Run Analysis →]    │
└─────────────────────────────────────────────────────┘
```

### 3.3 Run Analysis (Page 3)

**User Story:** As a user, I want to start the analysis and see progress so I know how long to wait.

**Requirements:**
- **FR-3.1:** Display pre-analysis summary:
  - Files loaded
  - Settings configured
  - Estimated time/cost
- **FR-3.2:** Single "▶️ RUN ANALYSIS" button to start
- **FR-3.3:** Real-time progress indicators:
  - Current step (Loading → Chunking → Embedding → Matching → Explaining)
  - Progress bar with percentage
  - Estimated time remaining
  - Number of API calls made (for cost transparency)
- **FR-3.4:** Disable navigation during analysis
- **FR-3.5:** Allow cancellation (with confirmation dialog)
- **FR-3.6:** Display errors with actionable messages
- **FR-3.7:** Auto-redirect to Results page on completion
- **FR-3.8:** Show cost summary after completion

**UI Mockup (Before Running):**
```
┌─────────────────────────────────────────────────────┐
│ ▶️ Ready to Analyze                                 │
├─────────────────────────────────────────────────────┤
│                                                      │
│ 📋 Summary:                                         │
│   • Questions: 17 across 5 categories               │
│   • Patents: 3000 from 3 files                      │
│   • Similarity threshold: 0.40                      │
│   • Assignee filtering: Enabled                     │
│                                                      │
│ 💰 Estimated Cost: ~$2.50 (OpenAI API)             │
│ ⏱️ Estimated Time: 3-5 minutes                      │
│                                                      │
│              [◀ Back]  [▶️ RUN ANALYSIS]            │
└─────────────────────────────────────────────────────┘
```

**UI Mockup (During Analysis):**
```
┌─────────────────────────────────────────────────────┐
│ ⚙️ Analysis Running...                              │
├─────────────────────────────────────────────────────┤
│                                                      │
│ Current Step: Embedding patent chunks               │
│                                                      │
│ [████████████████░░░░░░░] 68%                       │
│                                                      │
│ Progress:                                            │
│ ✓ Loaded 3000 patents                               │
│ ✓ Created 8500 text chunks                          │
│ ⚙️ Embedded 5780/8500 chunks                        │
│ ⏳ Matching questions... (pending)                   │
│ ⏳ Generating explanations... (pending)              │
│                                                      │
│ Time elapsed: 2m 15s                                 │
│ Estimated remaining: 1m 10s                          │
│                                                      │
│                   [⏸ Cancel]                         │
└─────────────────────────────────────────────────────┘
```

### 3.4 Results Dashboard (Page 4)

**User Story:** As a user, I want to view analysis results in a clear, interactive dashboard.

**Requirements:**
- **FR-4.1:** Reuse existing dashboard functionality (`dashboard.py`)
- **FR-4.2:** Display questions in dropdown selector
- **FR-4.3:** Show top 3 matched patents per question
- **FR-4.4:** Display patent metadata (title, assignee, excerpt)
- **FR-4.5:** Show pre-generated explanations
- **FR-4.6:** Indicate when assignee filtering was applied
- **FR-4.7:** Allow exporting results to CSV
- **FR-4.8:** Add "Run New Analysis" button to start over

**Changes from existing dashboard:**
- Remove hardcoded file paths
- Read data from session state instead of disk
- Add navigation to other pages

### 3.5 Project Management (Page 5)

**User Story:** As a user, I want to save my analysis as a project file so I can share it with colleagues or reopen it later.

**Requirements:**
- **FR-5.1:** Save project to `.patentproj` file (user-specified location)
- **FR-5.2:** Load existing `.patentproj` file
- **FR-5.3:** Project file contains:
  - Questions CSV
  - All patent CSV files
  - Analysis results (matches.parquet)
  - Settings used (JSON metadata)
  - Creation timestamp
- **FR-5.4:** Show project metadata after loading
- **FR-5.5:** Validate project file integrity on load
- **FR-5.6:** Handle version compatibility (warn if project was created with different app version)

**UI Mockup:**
```
┌─────────────────────────────────────────────────────┐
│ 💾 Project Management                               │
├─────────────────────────────────────────────────────┤
│                                                      │
│ Current Project:                                     │
│ 📁 hvac_analysis_oct2025.patentproj                 │
│                                                      │
│ Details:                                             │
│   • Created: 2025-10-16 14:30                       │
│   • Questions: 17                                    │
│   • Patents: 3000                                    │
│   • Matches found: 145                               │
│   • Settings: threshold=0.40, assignee_filter=on    │
│                                                      │
│ ┌────────────────────────────────────────────────┐ │
│ │ 💾 Save Project As...                          │ │
│ └────────────────────────────────────────────────┘ │
│                                                      │
│ ┌────────────────────────────────────────────────┐ │
│ │ 📂 Load Existing Project...                    │ │
│ └────────────────────────────────────────────────┘ │
│                                                      │
│ ┌────────────────────────────────────────────────┐ │
│ │ 🆕 Start New Project                           │ │
│ └────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

---

## 4. Project File Format Specification

### 4.1 File Structure

`.patentproj` files are ZIP archives with the following structure:

```
myproject.patentproj (ZIP)
├── manifest.json              # Project metadata
├── settings.json              # Analysis settings
├── inputs/
│   ├── questions.csv         # User's questions
│   └── patents/              # User's patent files
│       ├── file1.csv
│       ├── file2.csv
│       └── file3.csv
└── outputs/
    └── matches.parquet       # Analysis results
```

### 4.2 manifest.json Schema

```json
{
  "version": "1.0",
  "created_at": "2025-10-16T14:30:00Z",
  "created_by": "PatentAnalysisApp v1.0",
  "project_name": "HVAC Analysis October 2025",
  "description": "Analysis of Masco patents against key technical questions",
  "stats": {
    "num_questions": 17,
    "num_categories": 5,
    "num_patents": 3000,
    "num_matches": 145,
    "num_patent_files": 3
  }
}
```

### 4.3 settings.json Schema

```json
{
  "similarity_threshold": 0.40,
  "top_k": 100,
  "enforce_unique": true,
  "enable_assignee_filtering": true,
  "batch_size": 128,
  "max_workers": 10
}
```

### 4.4 File Operations

**Save Project:**
```python
def save_project(
    project_path: Path,
    questions_df: pd.DataFrame,
    patent_files: List[Path],
    matches_df: pd.DataFrame,
    settings: Dict,
    metadata: Dict
) -> None:
    """Save all project data to a .patentproj file (ZIP archive)."""
```

**Load Project:**
```python
def load_project(project_path: Path) -> Dict:
    """
    Load a .patentproj file and return all components.

    Returns:
        {
            'manifest': Dict,
            'settings': Dict,
            'questions': pd.DataFrame,
            'patents': pd.DataFrame,
            'matches': pd.DataFrame
        }
    """
```

---

## 5. API Key Management

### 5.1 Approach: Bundled .env File

For a small trusted team, bundle the `.env` file directly in the PyInstaller executable.

**Implementation:**
```python
# In config.py or main.py startup
import sys
from pathlib import Path

def get_bundled_resource_path() -> Path:
    """Get path to bundled resources (works in dev and PyInstaller)."""
    if getattr(sys, 'frozen', False):
        # Running in PyInstaller bundle
        if hasattr(sys, '_MEIPASS'):
            return Path(sys._MEIPASS)
        else:
            return Path(sys.executable).parent
    else:
        # Running in development
        return Path(__file__).parent.parent

# Load .env from bundled location
from dotenv import load_dotenv
env_path = get_bundled_resource_path() / '.env'
load_dotenv(env_path)
```

**PyInstaller Configuration:**
```python
# build.spec
datas=[
    ('.env', '.'),  # Bundle .env file at root of bundle
    ('app', 'app'),
]
```

### 5.2 Security Considerations

- ✅ **Acceptable for your use case:** Small team of trusted users
- ⚠️ **Not recommended for:** Public distribution or untrusted users
- 💡 **Alternative (future):** Implement encrypted config if needed

### 5.3 API Key Validation

**FR-5.1:** On app startup, validate OpenAI API key:
- Check if key exists
- Make test API call to verify validity
- Show clear error if key is invalid/missing

---

## 6. PyInstaller Build Configuration

### 6.1 Build Specification

**File:** `build.spec`

```python
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['app/main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('app', 'app'),           # Bundle entire app directory
        ('.env', '.'),            # Bundle API key
    ],
    hiddenimports=[
        'streamlit',
        'openai',
        'pandas',
        'numpy',
        'tiktoken',
        'sklearn',
        'pyarrow',
        'openpyxl',
        'dotenv',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'PIL',
        'scipy',
        'jupyter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='PatentAnalysis',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,              # No console window
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='app/icon.ico',        # Optional: Add application icon
)
```

### 6.2 Build Commands

**Development build:**
```bash
pyinstaller build.spec
```

**Optimized production build:**
```bash
pyinstaller --clean --noconfirm build.spec
```

**Output:**
- `dist/PatentAnalysis.exe` - Standalone executable

### 6.3 Testing Checklist

- [ ] Run on clean Windows machine (no Python installed)
- [ ] Verify file uploads work
- [ ] Test full analysis pipeline
- [ ] Verify project save/load
- [ ] Check API key is accessible
- [ ] Test error handling
- [ ] Verify no console window appears
- [ ] Check executable size (target: < 500 MB)

---

## 7. Session State Management

### 7.1 State Schema

Streamlit session state will track:

```python
st.session_state = {
    # File uploads
    'questions_file': UploadedFile | None,
    'patent_files': List[UploadedFile],
    'questions_df': pd.DataFrame | None,
    'patents_df': pd.DataFrame | None,

    # Settings
    'similarity_threshold': float,
    'top_k': int,
    'enforce_unique': bool,
    'enable_assignee_filtering': bool,

    # Analysis state
    'analysis_running': bool,
    'analysis_complete': bool,
    'current_step': str,
    'progress': float,

    # Results
    'matches_df': pd.DataFrame | None,
    'chunk_df': pd.DataFrame | None,
    'assignee_metadata': Dict | None,

    # Project
    'project_name': str | None,
    'project_path': Path | None,
    'project_modified': bool,
}
```

### 7.2 State Initialization

```python
# app/app_state.py

def initialize_session_state():
    """Initialize all session state variables with defaults."""
    defaults = {
        'questions_file': None,
        'patent_files': [],
        'questions_df': None,
        'patents_df': None,
        'similarity_threshold': 0.40,
        'top_k': 100,
        'enforce_unique': True,
        'enable_assignee_filtering': True,
        'analysis_running': False,
        'analysis_complete': False,
        'current_step': '',
        'progress': 0.0,
        'matches_df': None,
        'chunk_df': None,
        'assignee_metadata': None,
        'project_name': None,
        'project_path': None,
        'project_modified': False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
```

---

## 8. Error Handling & Validation

### 8.1 File Upload Validation

| Error Condition | User Message | Recovery Action |
|----------------|--------------|-----------------|
| Questions CSV missing required columns | "❌ Questions file must have 'Question' column (and optionally 'Category')" | Show example CSV format |
| Patents CSV missing required columns | "❌ Patent file 'X.csv' is missing required columns: Title, Abstract, Claims" | List required columns |
| File too large (>100MB) | "⚠️ File 'X.csv' is very large (150MB). This may take a long time to process. Continue?" | Confirm dialog |
| Duplicate patent publication numbers | "⚠️ Found 15 duplicate patents across files. Duplicates will be removed." | Auto-deduplicate |
| Empty files | "❌ File 'X.csv' is empty" | Reject upload |
| Invalid CSV format | "❌ File 'X.csv' is not a valid CSV file" | Suggest Excel export to CSV |

### 8.2 Analysis Error Handling

| Error Condition | User Message | Recovery Action |
|----------------|--------------|-----------------|
| OpenAI API error (rate limit) | "⏸ API rate limit reached. Retrying in 30s..." | Auto-retry with backoff |
| OpenAI API error (invalid key) | "❌ OpenAI API key is invalid. Please contact support." | Show support contact |
| Out of memory | "❌ Dataset too large for available memory. Try processing fewer patents." | Suggest splitting files |
| Network error | "⚠️ Network error during embedding. Retrying..." | Auto-retry |
| Unexpected error | "❌ Unexpected error: [details]. Progress has been saved." | Save partial results |

### 8.3 Project File Validation

| Error Condition | User Message | Recovery Action |
|----------------|--------------|-----------------|
| File not found | "❌ Project file not found at specified path" | File browser |
| Corrupted ZIP | "❌ Project file is corrupted or invalid" | Try loading backup |
| Wrong version | "⚠️ Project created with v2.0, you have v1.0. Some features may not work." | Allow load with warning |
| Missing files in ZIP | "❌ Project file is incomplete (missing matches.parquet)" | Reject load |

---

## 9. User Experience (UX) Requirements

### 9.1 Navigation Flow

```
Start → Upload → Configure → Run → Results → Save
  ↑_______________|___________|_____|______|____↓
                                            Load Project
```

**Navigation Rules:**
- ✅ Can navigate backward at any time (except during analysis)
- ✅ Can jump to Results if analysis is complete
- ❌ Cannot navigate forward without completing current step
- ❌ Cannot leave pages during active analysis

### 9.2 Progress Feedback

**Requirement:** User must always know what's happening

**Implementation:**
- Show spinner during file validation
- Show progress bar during analysis
- Show step-by-step checklist with ✓/⚙️/⏳ icons
- Display estimated time remaining
- Show API call count (for cost transparency)

### 9.3 Error Communication

**Principles:**
- ❌ **What went wrong:** Clear description
- 💡 **Why it matters:** Impact on workflow
- 🔧 **How to fix:** Actionable next steps

**Example:**
```
❌ Questions file validation failed

The uploaded file is missing the required 'Question' column.

🔧 How to fix:
1. Open your CSV in Excel
2. Ensure there's a column named 'Question'
3. Optionally add a 'Category' column
4. Save and re-upload

Example format:
Category,Question
General,What problem does this solve?
Technical,What is the core method?
```

### 9.4 Accessibility

- Use high-contrast colors
- Provide descriptive labels
- Support keyboard navigation
- Use clear, non-technical language

---

## 10. Performance Requirements

### 10.1 Target Benchmarks

| Operation | Target Time | Max Acceptable |
|-----------|-------------|----------------|
| File upload (1000 patents) | < 5s | 15s |
| File validation | < 2s | 5s |
| Embedding 1000 chunks | 30-60s | 2min |
| Matching 10 questions | < 10s | 30s |
| Generating 100 explanations | 1-2min | 5min |
| Saving project file | < 5s | 10s |
| Loading project file | < 5s | 10s |
| Startup time (exe launch) | < 10s | 20s |

### 10.2 Resource Limits

| Resource | Limit | Justification |
|----------|-------|---------------|
| Max patents per project | 10,000 | API cost & processing time |
| Max questions per project | 100 | Reasonable analysis scope |
| Max patent file size | 100 MB | Memory constraints |
| Max concurrent API calls | 10 | OpenAI rate limits |
| Executable size | 500 MB | Distribution via email/USB |

### 10.3 Optimization Strategies

**Embedding:**
- Batch API calls (128 texts per call)
- Show real-time progress
- Cache embeddings in session state

**Matching:**
- Use NumPy vectorized operations
- Pre-filter by assignee to reduce search space

**UI Responsiveness:**
- Run analysis in background thread
- Update progress every 1 second
- Use st.empty() placeholders for live updates

---

## 11. Testing Strategy

### 11.1 Unit Tests

**Scope:** Core logic functions

```
test_project_manager.py
  ✓ test_save_project_creates_valid_zip
  ✓ test_load_project_extracts_all_files
  ✓ test_project_validation_catches_errors

test_app_state.py
  ✓ test_initialize_session_state_sets_defaults
  ✓ test_reset_session_state_clears_all

test_file_validation.py
  ✓ test_validate_questions_csv_success
  ✓ test_validate_questions_csv_missing_column
  ✓ test_validate_patents_csv_success
```

### 11.2 Integration Tests

**Scope:** End-to-end workflows

```
test_upload_workflow.py
  ✓ test_upload_and_validate_questions
  ✓ test_upload_multiple_patents
  ✓ test_invalid_file_rejection

test_analysis_workflow.py
  ✓ test_run_full_analysis_pipeline
  ✓ test_analysis_with_assignee_filtering
  ✓ test_cancel_running_analysis

test_project_workflow.py
  ✓ test_save_and_load_project
  ✓ test_load_project_restores_state
```

### 11.3 Executable Testing

**Manual Testing Checklist:**

**Clean Machine Test:**
- [ ] Install on Windows 10/11 with NO Python
- [ ] Double-click executable launches app
- [ ] Upload sample files
- [ ] Run analysis successfully
- [ ] Save project file
- [ ] Exit and restart app
- [ ] Load saved project
- [ ] Verify results match original

**Error Handling Test:**
- [ ] Upload invalid CSV formats
- [ ] Upload files with missing columns
- [ ] Disconnect network mid-analysis
- [ ] Fill disk space during save
- [ ] Load corrupted project file

**Performance Test:**
- [ ] Upload 5000 patents
- [ ] Verify analysis completes in < 10 minutes
- [ ] Check memory usage stays < 4GB
- [ ] Verify executable size < 500MB

---

## 12. Documentation Requirements

### 12.1 User Documentation

**File:** `README_USER.md` (included in distribution)

**Sections:**
1. **Getting Started**
   - System requirements (Windows 10/11, 8GB RAM)
   - How to launch the app
   - First-time setup

2. **Upload Files**
   - CSV format requirements
   - Example files
   - Troubleshooting upload errors

3. **Configure Analysis**
   - What each setting does
   - Recommended values
   - Cost/time estimates

4. **Viewing Results**
   - Navigating the dashboard
   - Exporting data
   - Interpreting similarity scores

5. **Saving & Sharing Projects**
   - How to save a project
   - How to share with colleagues
   - How to load a shared project

6. **Troubleshooting**
   - Common errors and fixes
   - Contact information

### 12.2 Developer Documentation

**File:** `DEVELOPER.md`

**Sections:**
1. **Architecture Overview**
2. **Building the Executable**
3. **Modifying the Code**
4. **Testing Procedures**
5. **Deploying Updates**

---

## 13. Deployment & Distribution

### 13.1 Build Process

**Steps:**
1. Update version number in `main.py`
2. Run full test suite
3. Build executable: `pyinstaller --clean build.spec`
4. Test executable on clean machine
5. Create distribution package

### 13.2 Distribution Package

**Contents:**
```
PatentAnalysis_v1.0/
├── PatentAnalysis.exe          # Main executable
├── README_USER.md               # User documentation
├── example_questions.csv        # Sample questions file
└── example_patents.csv          # Sample patent file (small subset)
```

**Distribution Method:**
- Package as ZIP file
- Share via company network drive / email
- Include checksums for verification

### 13.3 Versioning

**Format:** `vX.Y.Z`
- X = Major version (breaking changes)
- Y = Minor version (new features)
- Z = Patch (bug fixes)

**Compatibility:**
- v1.x project files should load in any v1.y version
- Warn users if loading project from different major version

---

## 14. Future Enhancements (Out of Scope for v1.0)

**Potential Future Features:**
- [ ] Multi-user collaboration (shared projects on network drive)
- [ ] Comparison view (compare results across multiple project files)
- [ ] Scheduled analysis (watch folder for new patents, auto-analyze)
- [ ] Advanced filtering (by date, assignee, publication type)
- [ ] Export to PowerPoint/Word reports
- [ ] Custom theming (company branding)
- [ ] Cloud deployment (web app instead of desktop)
- [ ] API access for automation

---

## 15. Success Criteria

**v1.0 is considered successful if:**

✅ **Functional:**
- Non-technical users can upload files and run analysis without help
- Analysis completes successfully for 3000 patents in < 10 minutes
- Project files can be saved and shared between team members
- Results match CLI tool output exactly

✅ **Usable:**
- Users can complete first analysis within 15 minutes (including learning)
- 90% of users can operate without reading documentation
- No crashes during normal operation

✅ **Distributable:**
- Single .exe file < 500 MB
- Runs on Windows 10/11 without additional setup
- No external dependencies (Python, packages, etc.)

---

## 16. Timeline & Milestones

**Total Estimate:** 4-5 days

### Phase 1: Core Infrastructure (Day 1)
- [ ] Create multi-page Streamlit app structure
- [ ] Implement session state management
- [ ] Build project file manager (save/load .patentproj)
- [ ] Test project file format

### Phase 2: Upload & Configuration (Day 2)
- [ ] Build upload page with validation
- [ ] Build configuration page
- [ ] Implement file validation logic
- [ ] Test upload workflow

### Phase 3: Analysis Pipeline (Day 2-3)
- [ ] Build run analysis page
- [ ] Implement progress tracking
- [ ] Integrate existing analysis modules
- [ ] Test full pipeline

### Phase 4: Results & Projects (Day 3)
- [ ] Adapt existing dashboard to new structure
- [ ] Build project management page
- [ ] Implement save/load functionality
- [ ] Test project sharing

### Phase 5: PyInstaller Build (Day 4)
- [ ] Create build.spec configuration
- [ ] Bundle API key securely
- [ ] Build executable
- [ ] Test on clean machine
- [ ] Fix path/dependency issues

### Phase 6: Polish & Documentation (Day 5)
- [ ] User documentation (README_USER.md)
- [ ] Error handling improvements
- [ ] UI polish (icons, messaging, layout)
- [ ] Final testing
- [ ] Create distribution package

---

## 17. Questions for Stakeholder Review

Before implementation, please confirm:

1. **API Key Strategy:** Is bundling the API key in the .exe acceptable for your team? (Alternative: prompt users to enter key on first launch)

2. **Project File Format:** Is the .patentproj ZIP format acceptable, or do you prefer a different format?

3. **File Size Limits:** Is 10,000 patents per project a reasonable limit, or should we support more?

4. **Platform:** Do you only need Windows support, or also Mac/Linux?

5. **Auto-Save:** Should projects auto-save after analysis, or require manual save?

6. **Cost Transparency:** Should we show estimated/actual OpenAI API costs in the UI?

7. **Branding:** Do you want a custom icon, color scheme, or company branding in the UI?

8. **Distribution:** How will you distribute the .exe to users? (Network drive, email, USB?)

9. **Updates:** How should users receive updates to the app? (Manual download, auto-update, etc.)

10. **Support:** Who will users contact if they encounter issues?

---

## Appendix A: Technology Stack

| Component | Technology | Version | Justification |
|-----------|-----------|---------|---------------|
| **Language** | Python | 3.11 | Project standard |
| **UI Framework** | Streamlit | 1.28+ | Rapid GUI development |
| **Packaging** | PyInstaller | 6.0+ | Single-file executable |
| **Data Processing** | Pandas | 2.1+ | Existing dependency |
| **Embeddings** | OpenAI API | - | Existing dependency |
| **File Format** | ZIP (stdlib) | - | Cross-platform, built-in |
| **State Management** | Streamlit Session State | - | Built-in to framework |

---

## Appendix B: Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| PyInstaller build issues | Medium | High | Test early, use proven config |
| Large file size (>500MB) | Medium | Medium | Exclude unnecessary packages |
| Slow analysis for large datasets | High | Medium | Show progress, set expectations |
| API key exposure in .exe | Low | High | Document for trusted users only |
| Streamlit caching issues | Medium | Low | Clear cache on startup |
| Cross-version project compatibility | Low | Medium | Version project file format |
| Users lose work (unsaved) | Medium | High | Implement auto-save or prompts |
| Network errors during analysis | Medium | Medium | Auto-retry with backoff |

---

**End of Technical Specification**

**Next Steps:**
1. Review this specification with stakeholders
2. Answer questions in Section 17
3. Approve for implementation
4. Begin Phase 1 development
