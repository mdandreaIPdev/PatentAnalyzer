# Patent Analysis Desktop Application

A Streamlit-based desktop application for analyzing patent documents against technical questions using AI-powered semantic matching.

## Features

- **📤 File Upload**: Upload questions CSV and multiple patent CSV files
- **⚙️ Configuration**: Customize similarity thresholds, assignee filtering, and matching parameters
- **▶️ Analysis Pipeline**: Automated chunking, embedding, matching, and AI explanation generation
- **📊 Results Dashboard**: Interactive visualization of matched patents with explanations
- **💾 Project Management**: Save and load complete analysis sessions as `.patentproj` files
- **🎯 Assignee Filtering**: Intelligent company name extraction and filtering from questions

## Requirements

- Python 3.11+
- OpenAI API key
- Required Python packages (see `requirements.txt`)

## Installation

1. **Clone or download this repository**

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up your OpenAI API key:**

Create a `.env` file in the project root:
```
OPENAI_API_KEY=your-api-key-here
```

## Launching the Application

### Method 1: Command Line (Development/Testing)

```bash
streamlit run app/main.py
```

The application will open in your default web browser at `http://localhost:8501`

### Method 2: Using a Batch Script (Windows)

Create a file named `launch_app.bat` in the project directory:

```batch
@echo off
streamlit run app/main.py
pause
```

Double-click `launch_app.bat` to launch the app.

### Method 3: PowerShell Script (Windows)

Create a file named `launch_app.ps1`:

```powershell
streamlit run app/main.py
```

Run it with: `.\launch_app.ps1`

## Usage Workflow

### 1. Upload Files (📤 Upload)

**Questions CSV:**
- Required column: `Question`
- Optional column: `Category`

Example:
```csv
Category,Question
Technical,What problem does this patent solve?
Innovation,Has Moen devised contactless temperature control?
```

**Patents CSV:**
- Required columns:
  - `Publication Number`
  - `Title (Translated)(English)`
  - `Abstract`
  - `Claims`
  - `Description`
- Optional: Any column containing "assignee" (case-insensitive)

You can upload multiple patent CSV files - they will be automatically combined and deduplicated.

### 2. Configure Settings (⚙️ Configure)

- **Similarity Threshold** (0.0-1.0, default: 0.40): Higher = stricter matches
- **Top K Matches** (default: 100): Max patents to find per question
- **Enforce Unique Patents** (default: Yes): Each patent assigned to only one question
- **Enable Assignee Filtering** (default: Yes): Extract company names from questions

### 3. Run Analysis (▶️ Run Analysis)

Click "START ANALYSIS" and wait for the pipeline to complete:

1. Parse questions for company mentions
2. Chunk and embed patents
3. Find semantic matches
4. Generate AI explanations

Progress is shown in real-time with estimated time remaining.

### 4. View Results (📊 Results)

- Browse questions from dropdown
- View top matched patents with:
  - Patent title and assignee
  - Similarity score
  - AI-generated explanation
  - Related questions
  - Patent excerpts
- Export results to CSV

### 5. Save/Load Projects (💾 Projects)

**Save:**
- Enter project name
- Choose save location
- Click "Save Project"
- Creates a `.patentproj` file (ZIP archive with all data)

**Load:**
- Enter path to `.patentproj` file OR upload file
- Click "Load Project"
- All session data is restored

**Share Projects:**
- `.patentproj` files are portable
- Share via email, network drive, or USB
- Colleagues can load your projects into their local app

## File Formats

### Questions CSV Format

**Option 1: With categories**
```csv
Category,Question
General,What problem does this solve?
Technical,What is the core method?
```

**Option 2: Questions only**
```csv
Question
What problem does this solve?
What is the core method?
```

### Patents CSV Format

Required columns (exact names):
```csv
Publication Number,Title (Translated)(English),Abstract,Claims,Description,Standardized Current Assignee
US12345678,Sample Patent Title,Abstract text...,Claims text...,Description text...,Company Name Inc.
```

### Project File (.patentproj)

ZIP archive containing:
```
myproject.patentproj
├── manifest.json          # Project metadata
├── settings.json          # Analysis settings
├── inputs/
│   ├── questions.csv
│   └── patents/
│       └── patents.csv
└── outputs/
    ├── matches.parquet    # Analysis results
    ├── chunks.parquet     # Embedded chunks
    ├── assignee_metadata.json
    └── key_items.json
```

## Troubleshooting

### "OpenAI API key not found"
- Ensure `.env` file exists in project root
- Check `.env` contains: `OPENAI_API_KEY=sk-...`

### "Module not found" errors
- Run: `pip install -r requirements.txt`
- Ensure you're using Python 3.11+

### "Missing required columns" error
- Check your CSV has exact column names (case-sensitive)
- Use "Title (Translated)(English)" not "Title"
- Ensure CSV is properly formatted (no extra commas, quotes)

### Analysis is slow
- Large datasets (>5000 patents) can take 10+ minutes
- Reduce `Top K Matches` in configuration
- Check your internet connection (API calls)

### Results seem incorrect
- Lower similarity threshold (e.g., 0.30) for more results
- Raise similarity threshold (e.g., 0.50) for stricter matching
- Check question phrasing - be specific and technical

## API Costs

Approximate costs for OpenAI API usage:

- **Embedding** (text-embedding-3-large): ~$0.13 per 1M tokens
  - ~$0.50 for 3000 patents (avg 3 chunks each, 500 tokens/chunk)

- **Explanations** (gpt-4o-mini): ~$0.15 input + $0.60 output per 1M tokens
  - ~$0.10-0.20 for 100 explanations

**Total estimated cost per analysis:** $0.60 - $2.00 depending on dataset size

## Advanced Features

### Assignee Filtering

When enabled, the tool parses questions for company names and filters results:

**Example:**
```
Question: "Has Moen devised contactless temperature control?"
→ Extracts: ["Moen"]
→ Filters: Only patents from "Moen Incorporated", "Moen Inc.", etc.
→ Matches: Only Moen patents matching "contactless temperature control"
```

Supports informal names:
- "Google" → finds "Google LLC", "X Development LLC"
- "Samsung" → finds "Samsung Electronics Co., Ltd."
- "Fortune Brands" → finds "Fortune Brands Water Innovations LLC"

### Batch Processing

Upload multiple patent CSV files to combine datasets:
- Automatic deduplication by Publication Number
- Warning shown if duplicates are removed
- All files validated before merging

## Tips for Best Results

1. **Write specific questions**
   - Good: "What patent demonstrates touchless faucet control using infrared sensors?"
   - Bad: "What are some innovations?"

2. **Use assignee filtering for competitive analysis**
   - "What has Company X filed in the last year regarding Y technology?"

3. **Adjust similarity threshold based on results**
   - Too many irrelevant results? Raise threshold to 0.50+
   - Too few results? Lower threshold to 0.35-0.40

4. **Review explanations critically**
   - AI explanations are helpful but not perfect
   - Always read the patent excerpt to verify relevance

5. **Save projects frequently**
   - Analyses can take time to run
   - Save project after completion to avoid re-running

## Project Structure

```
Distributed HVAC/
├── app/
│   ├── main.py                    # Application entry point
│   ├── app_state.py               # Session state management
│   ├── project_manager.py         # .patentproj file handling
│   ├── ui_components.py           # Reusable UI widgets
│   ├── pages/
│   │   ├── 1_📤_Upload.py
│   │   ├── 2_⚙️_Configure.py
│   │   ├── 3_▶️_Run_Analysis.py
│   │   ├── 4_📊_Results.py
│   │   └── 5_💾_Projects.py
│   ├── loader.py                  # CSV loading
│   ├── embed.py                   # Text chunking & embedding
│   ├── match.py                   # Similarity matching
│   ├── query_parser.py            # Assignee extraction
│   ├── assignee_matcher.py        # Fuzzy assignee matching
│   ├── explain.py                 # AI explanations
│   └── questions.py               # Question loading
├── .env                           # OpenAI API key (DO NOT COMMIT)
├── requirements.txt               # Python dependencies
└── APP_README.md                  # This file
```

## Support

For issues or questions:
1. Check this README for common solutions
2. Review error messages for specific guidance
3. Contact your team's technical support

## Version

**v1.0** - Initial desktop application release

**Changes from CLI version:**
- Multi-page Streamlit UI
- Project file save/load
- Real-time progress tracking
- Interactive results dashboard
- File upload validation
- Cost estimation

---

**Happy Analyzing!** 🔬
