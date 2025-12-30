"""Upload page for questions and patent CSV files."""

import streamlit as st
import pandas as pd
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.app_state import initialize_session_state, update_project_stats, mark_project_modified
from app.ui_components import (
    validate_questions_csv,
    validate_patents_csv,
    show_file_summary,
    create_navigation_buttons,
    show_error_with_recovery,
    find_question_column
)
from app.loader import load_csv
from app.themis_importer import ThemisImporter
from app.themis_db import ThemisDB


st.set_page_config(page_title="Upload Files", page_icon="📤", layout="wide")

initialize_session_state()

st.title("📤 Upload Files")
st.markdown("Upload your files to begin analysis.")
st.markdown("---")

upload_mode = st.radio(
    "Upload Mode",
    ["CSV Files (Questions + Patents)", "Themis Database (AI Chatbot)"],
    index=1 if st.session_state.get('use_themis', False) else 0,
    help="CSV mode uses Q&A matching. Themis mode enables the AI chatbot."
)

use_themis = upload_mode == "Themis Database (AI Chatbot)"
if use_themis != st.session_state.get('use_themis', False):
    st.session_state.use_themis = use_themis
    if use_themis:
        st.session_state.questions_df = None
        st.session_state.patents_df = None
        st.session_state.questions_file = None
        st.session_state.patent_files = []
        update_project_stats()
    else:
        if st.session_state.get('themis_db') is not None:
            try:
                st.session_state.themis_db.close()
            except Exception:
                pass
        st.session_state.themis_db = None
        st.session_state.themis_db_path = None
        st.session_state.themis_metadata = None
        st.session_state.themis_optimized = False
        st.session_state.faiss_index = None
        st.session_state.faiss_metadata = None

if not st.session_state.get('use_themis', False):
    # Questions file upload
    st.subheader("Step 1: Upload Questions CSV")
    st.markdown("""
**Required format:**
- CSV file with a column containing "question" in its name (e.g., `Question`, `question`, `Questions`, etc.)
- Optional column containing "category" in its name to organize questions

**Example:**
```
Category,Question
Technical,What problem does this patent solve?
Innovation,What is the core method described?
```
""")

    questions_file = st.file_uploader(
        "Choose questions CSV file",
        type=['csv'],
        key='questions_uploader',
        help="Upload a CSV file containing your analysis questions"
    )

    if questions_file is not None:
        try:
            # Read the file
            questions_df = pd.read_csv(questions_file, dtype=str, keep_default_na=False)

            # Normalize column names (handle case variations)
            questions_df.columns = [col.strip() for col in questions_df.columns]

            # Find and normalize question column using fuzzy matching
            question_col = find_question_column(questions_df)
            if question_col and question_col != 'Question':
                questions_df.rename(columns={question_col: 'Question'}, inplace=True)

            # Find and normalize category column using fuzzy matching
            category_col = None
            for col in questions_df.columns:
                if 'category' in col.lower().strip():
                    category_col = col
                    break
            if category_col and category_col != 'Category':
                questions_df.rename(columns={category_col: 'Category'}, inplace=True)

            # Add Category column if not present
            if 'Category' not in questions_df.columns:
                questions_df['Category'] = 'General'

            # Validate
            is_valid, error_msg = validate_questions_csv(questions_df)

            if is_valid:
                # Store in session state
                st.session_state.questions_df = questions_df
                st.session_state.questions_file = questions_file.name
                update_project_stats()
                mark_project_modified()

                st.success(f"Loaded {len(questions_df)} questions across {questions_df['Category'].nunique()} categories")

                # Show preview
                with st.expander("Preview questions", expanded=False):
                    st.dataframe(questions_df.head(10), use_container_width=True)

            else:
                show_error_with_recovery(
                    error_msg,
                    [
                        "Ensure your CSV has a column containing 'question' in its name",
                        "Add a column containing 'category' in its name if you want to organize questions",
                        "Save your file and re-upload"
                    ]
                )
                st.session_state.questions_df = None

        except Exception as e:
            show_error_with_recovery(
                f"Failed to read questions file: {str(e)}",
                [
                    "Ensure the file is a valid CSV format",
                    "Check that the file is not corrupted",
                    "Try exporting from Excel as CSV (UTF-8)"
                ]
            )
            st.session_state.questions_df = None

    st.markdown("---")

    # Patent files upload
    st.subheader("Step 2: Upload Patent CSV Files")
    st.markdown("""
**Required columns:**
- `Publication Number`
- `Title (Translated)(English)`
- `Abstract`
- `Claims`
- `Description`

**Optional columns:**
- Any column containing "assignee" (case-insensitive)
- Additional metadata columns (will be preserved)

You can upload multiple CSV files - they will be combined automatically.
""")

    patent_files = st.file_uploader(
        "Choose patent CSV file(s)",
        type=['csv'],
        accept_multiple_files=True,
        key='patents_uploader',
        help="Upload one or more CSV files containing patent data"
    )

    if patent_files:
        all_patents = []
        file_errors = []

        with st.spinner("Loading and validating patent files..."):
            for patent_file in patent_files:
                try:
                    # Read each file
                    df = pd.read_csv(patent_file, dtype=str, keep_default_na=False, encoding='utf-8')

                    # Validate
                    is_valid, error_msg = validate_patents_csv(df, patent_file.name)

                    if is_valid:
                        all_patents.append(df)
                        st.success(f"Loaded {patent_file.name}: {len(df)} patents")
                    else:
                        file_errors.append((patent_file.name, error_msg))
                        st.error(f"? {patent_file.name}: {error_msg}")

                except Exception as e:
                    file_errors.append((patent_file.name, str(e)))
                    st.error(f"? {patent_file.name}: Failed to read - {str(e)}")

        # Combine all valid files
        if all_patents:
            combined_df = pd.concat(all_patents, ignore_index=True)

            # Remove duplicates by Publication Number
            initial_count = len(combined_df)
            combined_df = combined_df.drop_duplicates(subset=['Publication Number'], keep='first')
            final_count = len(combined_df)

            if initial_count > final_count:
                st.warning(f"⚠️ Removed {initial_count - final_count} duplicate patents based on Publication Number")

            # Store in session state
            st.session_state.patents_df = combined_df
            st.session_state.patent_files = [f.name for f in patent_files]
            update_project_stats()
            mark_project_modified()

            st.success(f"Total: {len(combined_df)} unique patents loaded from {len(patent_files)} file(s)")

            # Show preview
            with st.expander("Preview patents", expanded=False):
                preview_cols = ['Publication Number', 'Title (Translated)(English)', 'Standardized Current Assignee'] if 'Standardized Current Assignee' in combined_df.columns else ['Publication Number', 'Title (Translated)(English)']
                st.dataframe(combined_df[preview_cols].head(10), use_container_width=True)

        elif file_errors:
            st.error("? All patent files failed validation. Please fix the errors and re-upload.")
            st.session_state.patents_df = None

    st.markdown("---")
else:
    st.subheader("Upload Themis Analysis Database")
    st.markdown("""
Upload a `.db` file generated by Themis landscape analysis.

**What you get:**
- AI-powered chatbot for natural language queries
- Semantic search across all patents
- Bucket-based filtering and analysis
- Competitive intelligence queries

**No CSV files needed** - all patent data is stored in the database.
""")

    db_file = st.file_uploader(
        "Choose Themis database file",
        type=['db'],
        key='themis_db_uploader',
        help="Upload a .db file from Themis analysis"
    )

    if db_file is not None:
        try:
            temp_dir = Path(tempfile.gettempdir()) / "patent_analysis"
            temp_dir.mkdir(exist_ok=True)
            safe_name = Path(db_file.name).name
            db_path = temp_dir / f"{uuid4().hex}_{safe_name}"

            with open(db_path, 'wb') as f:
                f.write(db_file.getbuffer())
        except Exception as e:
            show_error_with_recovery(
                f"Failed to save uploaded database: {str(e)}",
                [
                    "Try uploading the file again",
                    "Ensure you have write access to the temp directory"
                ]
            )
            db_path = None

        if db_path:
            with st.spinner("Validating database..."):
                is_valid, error = ThemisImporter.validate_themis_db(str(db_path))

            if is_valid:
                info = ThemisImporter.get_db_info(str(db_path))

                st.session_state.themis_db_path = str(db_path)
                st.session_state.themis_metadata = info
                st.session_state.themis_optimized = info.get('has_optimization', False)
                st.session_state.themis_db = None
                st.session_state.faiss_index = None
                st.session_state.faiss_metadata = None
                mark_project_modified()

                st.success(f"Valid Themis database: {db_file.name}")

                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Patents", f"{info['total_patents']:,}")
                with col2:
                    st.metric("Analyzed Patents", f"{info['analyzed_patents']:,}")
                with col3:
                    st.metric("Buckets", info['bucket_count'])
                with col4:
                    st.metric("File Size", f"{info['file_size_mb']:.1f} MB")

                if info.get('has_optimization'):
                    st.info("✓ Database already optimized")
                else:
                    st.warning("⚠️ Database will be optimized during analysis (adds ~30 seconds)")

                with st.expander("View Buckets", expanded=False):
                    try:
                        with ThemisDB(str(db_path)) as db:
                            buckets = db.list_buckets()
                        st.write(", ".join(buckets))
                    except Exception as e:
                        st.warning(f"Could not load buckets: {e}")
            else:
                show_error_with_recovery(
                    f"Invalid Themis database: {error}",
                    [
                        "Confirm the file is a Themis landscape analysis database",
                        "Ensure the file contains patents and buckets tables",
                        "Try re-exporting from Themis"
                    ]
                )
                st.session_state.themis_db_path = None
                st.session_state.themis_metadata = None
                st.session_state.themis_optimized = False

    st.markdown("---")

# Summary
st.subheader("Upload Summary")
if st.session_state.get('use_themis', False):
    metadata = st.session_state.get('themis_metadata')
    if metadata:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Patents", f"{metadata.get('total_patents', 0):,}")
        with col2:
            st.metric("Analyzed Patents", f"{metadata.get('analyzed_patents', 0):,}")
        with col3:
            st.metric("Buckets", metadata.get('bucket_count', 0))
        st.caption(f"Database file size: {metadata.get('file_size_mb', 0):.1f} MB")
    else:
        st.info("No Themis database uploaded")
else:
    show_file_summary(st.session_state.get('questions_df'), st.session_state.get('patents_df'))

st.markdown("---")

# Navigation
if st.session_state.get('use_themis', False):
    can_proceed = st.session_state.get('themis_db_path') is not None
else:
    can_proceed = (
        st.session_state.get('questions_df') is not None and
        st.session_state.get('patents_df') is not None
    )

create_navigation_buttons(
    back_page="app/main.py",
    next_page="pages/2_⚙️_Configure.py",
    next_disabled=not can_proceed
)

if not can_proceed:
    if st.session_state.get('use_themis', False):
        st.info("📋 Upload a Themis database to continue")
    else:
        st.info("📋 Upload both questions and patent files to continue")
