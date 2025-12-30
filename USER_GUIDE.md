# Patent Analysis Tool - User Guide

## Overview

AI-powered patent analysis tool that uses semantic matching to find relevant patents for your technical questions. Uses OpenAI embeddings and GPT-4o-mini for intelligent matching and explanation generation.

---

## Getting Started

### Prerequisites

- **Python 3.11+** (already installed if you have Frix or Cursor)
- **OpenAI API key** (embedded in shared executable)
- **Network access** to OpenAI API

### Launching the Application

1. Open the shared Teams folder
2. Run `PatentAnalyzer.exe` (or the current executable name)
3. Browser opens automatically to `http://localhost:8501`
4. If port 8501 is in use, the app will try 8502, 8503, etc.

---

## Workflow

### 1. Upload Files (📤 Upload Page)

#### Questions CSV

**Required format:**
- Column 1: `question` - Your technical question
- Column 2: `category` - Optional classification

**Accepted formats:**
- Two columns: `category,question`
- One column: `question` (defaults to "General" category)

**Example:**
```csv
category,question
HVAC,"What patents exist for variable refrigerant flow with heat recovery?"
Plumbing,"What innovations address touchless faucet hygiene?"
```

#### Patents CSV

**Required columns:**
- `Publication Number`
- `Title (Translated)(English)`
- `Abstract`
- `Claims`
- `Description`
- Any column containing `assignee` (case-insensitive, e.g., `Standardized Current Assignee`)

**Notes:**
- Can upload multiple CSV files - automatically combined and deduplicated by Publication Number
- Extra columns allowed and preserved
- UTF-8 encoding required

---

### 2. Configure Settings (⚙️ Configure Page)

#### Similarity Threshold
- **Range:** 0.0 to 1.0
- **Default:** 0.40
- **Guidelines for patent experts:**
  - **0.45-0.50:** High precision, narrow results
  - **0.40-0.44:** Balanced (recommended starting point)
  - **0.35-0.39:** Broader recall, may include tangentially related patents
  - **0.30-0.34:** Very broad, useful for exploratory analysis

#### Top K Matches
- **Default:** 100
- Maximum patents returned per question
- Higher values increase processing time and API costs

#### Unique Patent Assignment
- **Default:** Enabled
- Assigns each patent to only its best-matching question
- Disable to see all matches above threshold per question

---

### 3. Run Analysis (▶️ Run Analysis Page)

1. Review configuration summary
2. Click **"RUN ANALYSIS"**
3. Monitor progress bar (typical time: 3-10 minutes)
4. Process steps:
   - Loading data
   - Chunking patent text (1000 tokens with overlap)
   - Creating embeddings (text-embedding-3-large)
   - Computing cosine similarity
   - Filtering by assignee (if company names detected in questions)
   - Generating explanations (GPT-4o-mini)

---

### 4. View Results (📊 Results Page)

#### Result Cards
Each matched patent displays:
- **Publication Number**
- **Title**
- **Assignee**
- **Similarity Score** (0.0-1.0)
- **AI Explanation** - Why this patent matches your question
- **Relevant Excerpt** - Most relevant text chunk from patent

#### Interpreting Similarity Scores

| Score | Assessment |
|-------|------------|
| 0.50+ | Excellent match - priority review |
| 0.45-0.49 | Very strong match |
| 0.40-0.44 | Good match |
| 0.35-0.39 | Moderate relevance |
| 0.30-0.34 | Weak match - exploratory only |

#### Export
- Click **"Export Results to CSV"**
- Opens in Excel for detailed review and annotation

---

### 5. Project Management (💾 Projects Page)

#### Save Project
- Enter project name
- Saves as `.patentproj` file (ZIP archive containing all data)
- Location: Shared Teams folder (or specify custom location)

**Contents:**
- Original questions and patents CSV
- Analysis results
- Configuration settings
- Metadata (timestamp, statistics)

#### Load Project
- Select `.patentproj` file from Teams folder
- Restores complete analysis state
- Can re-run with different settings or export results

---

## Question Structuring Best Practices

### General Principles

1. **Use precise technical terminology** - You're patent experts; leverage domain vocabulary
2. **One technical concept per question** - Don't combine multiple inventions
3. **Be specific about scope** - Define technology area, application, or industry segment
4. **Leverage company filtering** - Mention assignee names to auto-filter results

### Question Templates

#### Technology Discovery
```
"What patents exist for [specific technology/innovation]?"
"What approaches are being patented for [technical problem]?"
```

**Examples:**
- "What patents exist for refrigerant-free magnetic cooling in residential HVAC?"
- "What approaches are being patented for predictive defrost control in heat pumps?"

#### Problem-Solution
```
"How are [technical challenge] being addressed in [application domain]?"
"What solutions are patented for [specific problem]?"
```

**Examples:**
- "How are condensate freeze protection issues being addressed in cold-climate heat pumps?"
- "What solutions are patented for reducing acoustic resonance in scroll compressors?"

#### Assignee-Focused
Mention company names directly in questions - the tool extracts and filters automatically.

```
"What has [Company] patented for [technology]?"
"How does [Company] approach [technical challenge]?"
```

**Examples:**
- "What has Carrier patented for variable-speed compressor control algorithms?"
- "How does Moen approach capacitive touch sensing in kitchen faucets?"

**Fuzzy Matching:**
The tool handles assignee name variations automatically:
- "Google" → matches "Google LLC", "X Development LLC", "Alphabet Inc."
- "Delta" → matches "Delta Faucet Company", "Delta Faucet Corp."

### Example Question Set

```csv
category,question
VRF Systems,"What patents exist for simultaneous heating and cooling in VRF systems?"
Compressors,"What innovations address oil management in high-efficiency scroll compressors?"
Heat Pumps,"How are heat pumps being optimized for operation below -15°C ambient?"
Smart Controls,"What machine learning algorithms are patented for HVAC load prediction?"
Moen Analysis,"What has Moen patented for touchless activation in kitchen faucets?"
Leak Detection,"What ultrasonic or acoustic leak detection methods are patented for plumbing systems?"
```

---

## Advanced Usage

### Assignee Filtering Logic

- Tool uses fuzzy string matching (Levenshtein distance) to handle assignee name variations
- Extracts potential company names from questions using capitalization and keyword patterns
- Applies filter during matching phase, not post-processing
- If no assignees mentioned in question, all patents considered

### Iterative Analysis

For large question sets or uncertain thresholds:

1. **Initial pass:** Run with threshold 0.35, top-K 50
2. **Review sample:** Examine results for 3-5 representative questions
3. **Adjust threshold:** Raise to 0.40-0.45 if too many weak matches
4. **Re-run:** Load saved project, adjust settings, re-analyze
5. **Export final:** Once satisfied with precision/recall balance

### Combining Multiple Patent Datasets

Upload multiple CSV files in one session:
- Tool concatenates and deduplicates by Publication Number
- Add a `source` column to each CSV before upload to track origin
- Useful for combining internal databases with public sources

---

## Troubleshooting

### Application Won't Launch

**Python not found:**
- Verify Python 3.11+ installed: `python --version`
- Frix and Cursor users already have Python
- Check PATH environment variable

**Port conflict:**
- Default port 8501 may be in use
- Check with: `netstat -ano | findstr :8501`
- Kill process: `taskkill /F /PID <pid>`
- Or edit launch script to use different port

### File Upload Errors

**Invalid CSV format:**
- Verify column names match exactly (case-sensitive)
- Patents need: `Publication Number`, `Title (Translated)(English)`, `Abstract`, `Claims`, `Description`, assignee column
- Questions need: `question` (and optionally `category`)
- Check UTF-8 encoding
- Remove BOM if present

**File too large:**
- Split files >10,000 patents into chunks
- Upload separately - tool handles deduplication

### Analysis Fails

**API errors:**
- Check OpenAI API key validity
- Verify API quota not exceeded
- Check network connectivity to api.openai.com

**Out of memory:**
- For datasets >5,000 patents, ensure 8GB+ RAM
- Close other applications
- Process in smaller batches

### Poor Quality Results

**All scores below 0.35:**
- Question may be too generic or use non-patent terminology
- Patent dataset may not cover that technology area
- Try rephrasing with more technical specificity

**Too many irrelevant matches:**
- Raise similarity threshold to 0.45-0.50
- Make questions more specific
- Use assignee filtering to narrow scope

**Missing expected patents:**
- Lower threshold to 0.30-0.35
- Check that patents exist in uploaded dataset
- Verify publication numbers

---

## FAQ

**Q: How does semantic matching differ from keyword search?**
A: Embedding models capture conceptual similarity - patents about "heat recovery ventilation" can match questions about "energy-efficient air exchange" even without shared keywords.

**Q: Can I analyze non-English patents?**
A: Yes, if your CSV has a `Title (Translated)(English)` column and English abstract/claims. The tool uses English embeddings.

**Q: How are costs calculated?**
A: Based on OpenAI API pricing for text-embedding-3-large and GPT-4o-mini. Varies by dataset size - monitor usage in OpenAI dashboard.

**Q: Can multiple users run simultaneously?**
A: Each user should run their own instance. Concurrent access to the same project file may cause conflicts.

**Q: What's the maximum dataset size?**
A: Tested up to 5,000 patents. Larger datasets work but require more RAM and longer processing.

**Q: Can I edit results after analysis?**
A: Export to CSV and edit in Excel. Cannot edit within the tool.

**Q: Are my patents sent to OpenAI?**
A: Yes - patent text is sent for embedding generation and explanation. Review OpenAI's data usage policy: https://openai.com/policies/api-data-usage-policies

---

## Quick Reference

### Minimal Workflow
1. Launch executable from Teams folder
2. Upload questions.csv and patents.csv
3. Use default settings (threshold 0.40, top-K 100)
4. Run analysis
5. Export results

### CSV Templates

**questions.csv:**
```csv
category,question
HVAC,"What patents exist for variable refrigerant flow systems?"
```

**patents.csv:**
```csv
Publication Number,Title (Translated)(English),Abstract,Claims,Description,Standardized Current Assignee
US-12345-B2,"Patent Title","Abstract text...","Claims text...","Description text...","Company Name LLC"
```

### Key Settings
- **Balanced:** Threshold 0.40, Top-K 100
- **High precision:** Threshold 0.45-0.50, Top-K 50
- **Exploratory:** Threshold 0.30-0.35, Top-K 200

---

**Version:** 1.0
**For Technical Support:** Contact development team via Teams
