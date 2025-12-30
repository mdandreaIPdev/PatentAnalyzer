"""Run Analysis page - executes the patent analysis pipeline."""

import streamlit as st
import sys
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.app_state import initialize_session_state, get_analysis_summary
from app.ui_components import create_navigation_buttons, show_settings_summary, find_question_column
from app.embed import embed_chunks
from app.match import find_matches
from app.explain import generate_explanation
from app.assignee_matcher import get_publication_numbers_by_assignees, get_all_assignees_from_df


st.set_page_config(page_title="Run Analysis", page_icon="▶️", layout="wide")

initialize_session_state()

use_themis = st.session_state.get('use_themis', False)

st.title("▶️ Run Analysis")
if use_themis:
    st.markdown("Optimize the database and create embeddings for all patents. After this completes, you can chat with the patents in the Chat interface.")
else:
    st.markdown("Execute the patent analysis pipeline.")
st.markdown("---")

# Check prerequisites
if use_themis:
    if st.session_state.get('themis_db_path') is None:
        st.warning("Please upload a Themis database first")
        if st.button("Go to Upload"):
            st.switch_page("pages/1_📤_Upload.py")
        st.stop()
else:
    if st.session_state.get('questions_df') is None or st.session_state.get('patents_df') is None:
        st.warning("Please upload files first")
        if st.button("Go to Upload"):
            st.switch_page("pages/1_📤_Upload.py")
        st.stop()

# Show summary
if not st.session_state.get('analysis_running', False) and not st.session_state.get('analysis_complete', False):
    if use_themis:
        st.subheader("Themis Analysis Summary")

        metadata = st.session_state.get('themis_metadata') or {}
        if metadata:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Patents", f"{metadata.get('total_patents', 0):,}")
            with col2:
                st.metric("Analyzed Patents", f"{metadata.get('analyzed_patents', 0):,}")
            with col3:
                st.metric("Buckets", metadata.get('bucket_count', 0))
            with col4:
                st.metric("File Size", f"{metadata.get('file_size_mb', 0):.1f} MB")

            optimized_label = "Yes" if metadata.get('has_optimization') else "No"
            st.caption(f"Database optimized: {optimized_label}")
        else:
            st.info("Themis metadata is not available yet.")

        st.markdown("---")

        st.subheader("Search Settings")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Similarity Threshold", f"{st.session_state.get('similarity_threshold', 0.40):.2f}")
        with col2:
            st.metric("Top Results", st.session_state.get('top_k', 100))
        with col3:
            st.metric("Embedding Batch Size", st.session_state.get('batch_size', 128))

        st.markdown("---")

        st.subheader("Estimate")
        num_patents = metadata.get('analyzed_patents', 0)
        if num_patents:
            estimated_chunks = num_patents * 30
            embedding_tokens = estimated_chunks * 500
            embedding_cost = (embedding_tokens / 1_000_000) * 0.13
            time_estimate = max(3, num_patents / 500)

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Estimated Time", f"{time_estimate:.1f} min")
            with col2:
                st.metric("Estimated Cost", f"${embedding_cost:.2f}")
            with col3:
                st.metric("Estimated Chunks", f"~{estimated_chunks:,}")

            st.caption("Estimates assume roughly 30 chunks per patent.")
        else:
            st.info("No analyzed patents found to estimate cost.")

        st.markdown("---")
    else:
        summary = get_analysis_summary()

        st.subheader("Analysis Summary")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Questions", summary['num_questions'])
            st.metric("Categories", summary['num_categories'])
        with col2:
            st.metric("Patents", summary['num_patents'])
            st.metric("Patent Files", summary['num_patent_files'])
        with col3:
            st.metric("Similarity Threshold", f"{summary['similarity_threshold']:.2f}")
            st.metric("Top K Matches", summary['top_k'])

        st.markdown("---")

        show_settings_summary(summary)

        st.markdown("---")

# Run button
if not st.session_state.get('analysis_running', False):
    if not st.session_state.get('analysis_complete', False):
        if st.button("START ANALYSIS", type="primary", use_container_width=True):
            st.session_state.analysis_running = True
            st.session_state.analysis_complete = False
            st.session_state.analysis_error = None
            st.rerun()
    else:
        st.success("Analysis Complete!")
        if use_themis:
            st.info("👉 Click \"Start Chatting →\" below to use the AI chatbot!")
            if st.button("Run New Analysis", use_container_width=True):
                if st.session_state.get('themis_db') is not None:
                    try:
                        st.session_state.themis_db.close()
                    except Exception:
                        pass
                st.session_state.themis_db = None
                st.session_state.faiss_index = None
                st.session_state.faiss_metadata = None
                st.session_state.chunk_df = None
                st.session_state.analysis_running = False
                st.session_state.analysis_complete = False
                st.rerun()
        else:
            col1, col2 = st.columns(2)
            with col1:
                if st.button("View Results", type="primary", use_container_width=True):
                    st.switch_page("pages/5_📊_Results.py")
            with col2:
                if st.button("Run New Analysis", use_container_width=True):
                    st.session_state.analysis_running = False
                    st.session_state.analysis_complete = False
                    st.session_state.matches_df = None
                    st.session_state.chunk_df = None
                    st.rerun()

# Run analysis
if st.session_state.get('analysis_running', False):
    st.markdown("### Analysis in Progress...")

    progress_bar = st.progress(0.0)
    status_text = st.empty()
    step_details = st.empty()

    if use_themis:
        from app.themis_db import ThemisDB
        from app.themis_importer import ThemisImporter
        from app.themis_embedder import ThemisEmbedder

        db = None
        try:
            def update_progress(message: str, progress: float) -> None:
                progress_value = max(0.0, min(progress, 1.0))
                st.session_state.current_step = message
                st.session_state.progress = progress_value
                progress_bar.progress(progress_value)
                status_text.text(message)

            update_progress("Connecting to Themis database...", 0.02)

            if st.session_state.get('themis_db') is not None:
                try:
                    st.session_state.themis_db.close()
                except Exception:
                    pass
                st.session_state.themis_db = None

            db = ThemisDB(st.session_state.themis_db_path)

            if not db.is_optimized():
                update_progress("Optimizing database (first time only)...", 0.05)

                def optimize_progress(message: str, progress: float) -> None:
                    mapped = 0.05 + (progress * 0.15)
                    update_progress(message, mapped)

                importer = ThemisImporter(st.session_state.themis_db_path)
                importer.optimize(progress_callback=optimize_progress)

                try:
                    db.close()
                except Exception:
                    pass
                db = ThemisDB(st.session_state.themis_db_path)

            st.session_state.themis_optimized = True
            st.session_state.themis_db = db

            embedder = ThemisEmbedder(db)

            def embed_progress(message: str, progress: float) -> None:
                mapped = 0.25 + (progress * 0.70)
                update_progress(message, mapped)

            update_progress("Embedding patents...", 0.25)
            chunk_df, faiss_index, metadata = embedder.embed_patents(
                batch_size=st.session_state.get('batch_size', 128),
                progress_callback=embed_progress
            )

            st.session_state.chunk_df = chunk_df
            st.session_state.faiss_index = faiss_index
            st.session_state.faiss_metadata = metadata
            st.session_state.themis_metadata = db.get_metadata()

            update_progress("Finalizing results...", 0.98)
            time.sleep(0.3)

            progress_bar.progress(1.0)
            status_text.text("Analysis complete!")
            step_details.caption(f"Embedded {len(chunk_df):,} chunks")

            st.session_state.analysis_running = False
            st.session_state.analysis_complete = True

            time.sleep(0.5)
            st.rerun()

        except Exception as e:
            st.session_state.analysis_running = False
            st.session_state.analysis_error = str(e)
            st.error(f"Analysis failed: {str(e)}")
            st.exception(e)

            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass
                st.session_state.themis_db = None

            if st.button("Try Again"):
                st.session_state.analysis_error = None
                st.rerun()
    else:
        try:
            # Step 1: Parse questions for assignee filtering
            status_text.text("Step 1/5: Parsing questions for company mentions...")
            progress_bar.progress(0.05)

            questions_df = st.session_state.questions_df
            patents_df = st.session_state.patents_df

            assignee_metadata = {}
            assignee_constraints = {}
            key_items = {}

            if st.session_state.enable_assignee_filtering:
                # Build key_items dict from questions_df
                question_col = find_question_column(questions_df)
                for _, row in questions_df.iterrows():
                    category = row.get('Category', 'General')
                    question = row[question_col]
                    if category not in key_items:
                        key_items[category] = []
                    key_items[category].append(question)

                # Parse for assignees
                from app.query_parser import parse_questions_with_assignees
                technical_queries, assignee_metadata = parse_questions_with_assignees(key_items)

                # Build constraints
                all_assignees = get_all_assignees_from_df(patents_df)
                step_details.caption(f"Found {len(all_assignees)} unique assignees in dataset")

                for original_question, parsed_info in assignee_metadata.items():
                    if parsed_info.get('has_assignee_filter') and parsed_info.get('assignees'):
                        company_names = parsed_info['assignees']
                        pub_nums = get_publication_numbers_by_assignees(patents_df, company_names)

                        if pub_nums:
                            technical_query = parsed_info['technical_query']
                            assignee_constraints[technical_query] = list(pub_nums)

                # Use technical queries for matching
                key_items = technical_queries
            else:
                # Use original questions
                question_col = find_question_column(questions_df)
                for _, row in questions_df.iterrows():
                    category = row.get('Category', 'General')
                    question = row[question_col]
                    if category not in key_items:
                        key_items[category] = []
                    key_items[category].append(question)

            st.session_state.key_items = key_items
            st.session_state.assignee_metadata = assignee_metadata

            # Step 2: Chunk and embed patents
            status_text.text("Step 2/5: Chunking and embedding patents...")
            progress_bar.progress(0.15)

            chunk_df = embed_chunks(patents_df, batch_size=st.session_state.batch_size)
            st.session_state.chunk_df = chunk_df

            step_details.caption(f"Created {len(chunk_df)} chunks from {len(patents_df)} patents")

            # Step 3: Find matches
            status_text.text("Step 3/5: Finding matches using semantic similarity...")
            progress_bar.progress(0.50)

            matches_df = find_matches(
                chunk_df,
                key_items=key_items,
                enforce_unique=st.session_state.enforce_unique,
                top_k=st.session_state.top_k,
                assignee_constraints=assignee_constraints if assignee_constraints else None
            )

            st.session_state.matches_df = matches_df
            step_details.caption(f"Found {len(matches_df)} matches above threshold")

            # Step 4: Generate explanations
            status_text.text("Step 4/5: Generating AI explanations for matches...")
            progress_bar.progress(0.60)

            if len(matches_df) > 0:
                future_to_index = {}
                explanations = [None] * len(matches_df)

                with ThreadPoolExecutor(max_workers=st.session_state.max_workers) as executor:
                    # Submit all explanation tasks
                    for index, row in matches_df.iterrows():
                        future = executor.submit(
                            generate_explanation,
                            str(row['key_text']),
                            str(row['chunk_text'])
                        )
                        future_to_index[future] = index

                    # Process as they complete
                    completed = 0
                    total = len(matches_df)

                    for future in as_completed(future_to_index):
                        index = future_to_index[future]
                        try:
                            explanation = future.result()
                            explanations[index] = explanation
                        except Exception as e:
                            explanations[index] = f"Error generating explanation: {str(e)}"

                        completed += 1
                        progress = 0.60 + (0.35 * (completed / total))
                        progress_bar.progress(progress)
                        step_details.caption(f"Generated {completed}/{total} explanations")

                matches_df['explanation'] = explanations
                st.session_state.matches_df = matches_df

            # Step 5: Complete
            status_text.text("Step 5/5: Finalizing results...")
            progress_bar.progress(0.95)
            time.sleep(0.5)

            progress_bar.progress(1.0)
            status_text.text("Analysis complete!")
            step_details.caption(f"Found {len(matches_df)} total matches")

            st.session_state.analysis_running = False
            st.session_state.analysis_complete = True

            time.sleep(1)
            st.rerun()

        except Exception as e:
            st.session_state.analysis_running = False
            st.session_state.analysis_error = str(e)
            st.error(f"Analysis failed: {str(e)}")
            st.exception(e)

            if st.button("Try Again"):
                st.session_state.analysis_error = None
                st.rerun()

# Show error if exists
if st.session_state.get('analysis_error'):
    st.error(f"Previous analysis failed: {st.session_state.analysis_error}")
    if st.button("Retry"):
        st.session_state.analysis_error = None
        st.rerun()

st.markdown("---")

# Navigation
if not st.session_state.get('analysis_running', False):
    if st.session_state.get('analysis_complete', False):
        if use_themis:
            create_navigation_buttons(
                back_page="pages/2_⚙️_Configure.py",
                next_page=None
            )
        else:
            create_navigation_buttons(
                back_page="pages/2_⚙️_Configure.py",
                next_page="pages/5_📊_Results.py",
                next_label="View Results"
            )
    else:
        create_navigation_buttons(
            back_page="pages/2_⚙️_Configure.py",
            next_page=None
        )
