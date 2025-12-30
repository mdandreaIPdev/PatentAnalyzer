# Prompt for Next Agent: Themis Integration Phases 3-8

Copy and paste this entire prompt to the next agent:

---

I need you to continue implementing the Themis integration for my Patent Analysis application. The backend foundation (Phases 1-2) is complete and tested. You need to implement Phases 3-8: the UI, chatbot, and project file integration.

## Project Context

This is a Streamlit desktop application for patent analysis. I'm adding support for **Themis landscape analysis databases** with an AI-powered chatbot interface. The application currently supports CSV-based Q&A matching, and we're adding a second mode for Themis databases.

## Work Already Completed ✅

**Phase 1: Backend Foundation (COMPLETE)**
- ✅ `app/themis_db.py` - Full database interface class (310 lines)
- ✅ `app/themis_importer.py` - Import & validation (213 lines)
- ✅ `sql/themis_optimize.sql` & `sql/themis_views.sql` - Database optimization
- ✅ `tests/test_themis_db.py` - 16 unit tests, all passing
- ✅ Validated against real Themis DB: `Litterv2bucketedThresholds (1).db`

**Phase 2: Embedding Integration (COMPLETE)**
- ✅ `app/themis_embedder.py` - FAISS embedding integration (251 lines)
- ✅ Semantic search, hybrid search methods implemented
- ✅ Progress callback support for UI
- ✅ `app/app_state.py` - Added all Themis session state variables

**Test Status:** All 16 unit tests passing. Backend is solid and ready for UI integration.

## Your Task: Implement Phases 3-8

### Phase 3: Streamlit UI - Upload & Configuration (4-6 hours)
**Goal:** Add Themis DB upload mode and chatbot configuration settings

**Files to modify:**
- `app/pages/1_📤_Upload.py` - Add Themis DB upload mode with validation
- `app/pages/2_⚙️_Configure.py` - Add chatbot settings (model, temperature, max_tokens)

**Key requirements:**
- Add radio button to select between "CSV Files" and "Themis Database" mode
- Themis mode: Upload .db file, validate using `ThemisImporter.validate_themis_db()`, display DB summary
- Show metrics: patent count, bucket count, file size
- Configure page: Add chatbot settings conditionally when `st.session_state.use_themis == True`

### Phase 4: Analysis Pipeline (6-8 hours)
**Goal:** Integrate ThemisEmbedder into Run Analysis page

**Files to modify:**
- `app/pages/3_▶️_Run_Analysis.py` - Add Themis analysis workflow

**Key requirements:**
- Show cost estimate before analysis
- Call `ThemisEmbedder.embed_patents()` with progress callback
- Display real-time progress with `st.progress()` and status updates
- Store results in session state: `faiss_index`, `faiss_metadata`, `chunk_df`, `themis_db`
- Handle errors gracefully

### Phase 5: GPT Chatbot Backend (10-12 hours)
**Goal:** Create chatbot that queries FAISS + Themis DB using OpenAI function calling

**Files to create:**
- `app/themis_chatbot.py` - Main ThemisChatbot class

**Key requirements:**
- Use OpenAI Chat Completions API with function calling
- Model: User will specify (check `st.session_state.chatbot_model`)
- Implement 5 tools:
  - `semantic_search` - Query FAISS index for similar patents
  - `bucket_query` - Query Themis DB for top patents in a bucket
  - `hybrid_search` - Combine semantic + bucket filtering
  - `competitive_analysis` - Assignee bucket strength analysis
  - `compare_patents` - Side-by-side patent comparison
- Conversation memory via messages array
- Return formatted responses with patent citations

### Phase 6: Chatbot UI (8-10 hours)
**Goal:** Create interactive chat interface page

**Files to create:**
- `app/pages/4_💬_Chat.py` - New chatbot page

**Key requirements:**
- Chat history display with user/assistant bubbles
- User input with `st.chat_input()`
- "Start New Conversation" button
- Show tool calls in expandable sections
- Export chat history option
- Handle streaming if desired

### Phase 7: Project File Integration (4-6 hours)
**Goal:** Save/load Themis projects with embedded DB and FAISS index

**Files to modify:**
- `app/project_manager.py` - Update save/load methods

**Key requirements:**
- Save to ZIP: Themis DB copy, FAISS index, metadata, chat history, settings
- Load from ZIP: Extract, restore session state
- Ensure portability across machines

### Phase 8: Testing & Polish (6-8 hours)
**Goal:** Test end-to-end and polish UI

**Requirements:**
- Test full workflow: upload → analyze → chat → save → load
- Error handling verification
- UI polish (tooltips, help text, icons)
- Documentation updates

## Critical Implementation Details

### 1. ThemisDB Usage Pattern
```python
from app.themis_db import ThemisDB

with ThemisDB(db_path) as db:
    # Extract patents for embedding
    patents_df = db.extract_patents()

    # MUST optimize before bucket queries
    if not db.is_optimized():
        from app.themis_importer import ThemisImporter
        importer = ThemisImporter(db_path)
        importer.optimize()

    # Query bucket scores
    scores = db.get_bucket_scores('US10123456B2')
    leaders = db.find_bucket_leaders('15. Animal Litter', top_n=20, min_score=0.7)
```

### 2. ThemisEmbedder Usage Pattern
```python
from app.themis_embedder import ThemisEmbedder

embedder = ThemisEmbedder(db)

def progress_callback(message, progress):
    st.session_state.progress = progress
    progress_bar.progress(progress)
    status_text.text(message)

chunk_df, faiss_index, metadata = embedder.embed_patents(
    batch_size=128,
    progress_callback=progress_callback
)

# Store in session state
st.session_state.faiss_index = faiss_index
st.session_state.faiss_metadata = metadata
```

### 3. Session State Variables (Already Added)
All in `app/app_state.py`:
- `use_themis` - Mode flag (CSV vs Themis)
- `themis_db_path`, `themis_db`, `themis_metadata` - DB access
- `faiss_index`, `faiss_metadata` - Search index
- `chatbot_model`, `chatbot_temperature`, `chatbot_max_tokens` - Chatbot config
- `chat_sessions`, `current_session`, `chatbot` - Chat state

## Important Constraints & Gotchas

1. **DO NOT modify existing files:** `app/embed.py`, `app/loader.py`, `app/vector_store.py` - CSV workflow must remain unchanged
2. **Mode separation:** Use `if st.session_state.use_themis:` to branch between CSV and Themis modes
3. **Database optimization:** Must call `ThemisImporter.optimize()` before bucket queries work (creates `bucket_scores` table)
4. **GPT model:** DO NOT assume GPT-4. User has a specific model preference - check with them first
5. **FAISS serialization:** Use `faiss.write_index()` and `faiss.read_index()`, NOT pickle
6. **Temp files:** Uploaded DB files go to temp directory, use `tempfile.gettempdir()`

## Reference Documents (Read These First!)

**Start here:**
1. `HANDOFF_NOTES.md` - Comprehensive handoff with all implementation details
2. `THEMIS_INTEGRATION_IMPLEMENTATION_PLAN.md` - Full detailed plan with code examples
3. `IMPLEMENTATION_PROGRESS.md` - Summary of completed work

**Code reference:**
4. `app/themis_db.py` - All DB methods with docstrings
5. `app/themis_embedder.py` - Embedding integration methods
6. `tests/test_themis_db.py` - Usage examples

## Verify Setup First

Before you start, run these commands to verify the backend is working:

```bash
cd "C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions"

# Test database interface
python -m pytest tests/test_themis_db.py -v
# Expected: 16 passed in ~3 seconds

# Verify database
python -c "from app.themis_importer import ThemisImporter; print(ThemisImporter.validate_themis_db('Litterv2bucketedThresholds (1).db'))"
# Expected: (True, None)

# Test patent extraction
python -c "from app.themis_db import ThemisDB; db = ThemisDB('Litterv2bucketedThresholds (1).db'); df = db.extract_patents(); print(f'Extracted {len(df)} patents'); db.close()"
# Expected: Extracted 1120 patents
```

If all tests pass, the backend is ready and you can start Phase 3.

## Test Database

- **Location:** `Litterv2bucketedThresholds (1).db` (in project root)
- **Stats:** 1,120 patents, 28 buckets, 24,276 bucket scores
- **Status:** Already optimized during Phase 1 testing

## Development Approach

1. **Start with Phase 3** (Upload/Configure UI) - Easiest to test the backend integration
2. **Test incrementally** - Verify each page works before moving to next phase
3. **Use existing page structure** - Follow patterns from existing `1_📤_Upload.py`, etc.
4. **Check HANDOFF_NOTES.md for detailed guides** - Each phase has step-by-step implementation
5. **Read the implementation plan Phase 3-4 sections** - They have copy-paste ready code examples

## Questions to Ask Me Before Implementing

1. **What GPT model should the chatbot use?** The plan mentions "GPT-5.2" but verify the actual model name
2. **OpenAI API key:** Where is it stored? Environment variable or config file?
3. **Any rate limit concerns?** Should we implement throttling?
4. **Project file size limit:** Confirm <500MB target is acceptable (includes full DB copy)



## Success Criteria

When you're done, the user should be able to:
1. Upload a Themis .db file
2. Run analysis to embed patents (3-5 minutes for 1,120 patents)
3. Ask natural language questions in a chat interface
4. Get AI-powered responses using semantic search and bucket analysis
5. Save and load projects with all data intact

---

**Please read HANDOFF_NOTES.md first for complete implementation details, then start with Phase 3. All the backend foundation is solid and tested - you just need to connect it to the UI and add the chatbot. Good luck!**
