"""Configuration page for analysis settings."""

import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.app_state import initialize_session_state, mark_project_modified
from app.ui_components import create_navigation_buttons, show_file_summary


st.set_page_config(page_title="Configure Analysis", page_icon="⚙️", layout="wide")

initialize_session_state()

use_themis = st.session_state.get('use_themis', False)

st.title("⚙️ Configure Analysis Settings")
if use_themis:
    st.markdown("Configure embedding and chatbot settings. Query settings (similarity threshold, top K) can be adjusted in the Chat interface.")
else:
    st.markdown("Customize how the analysis will be performed.")
st.markdown("---")

# Check prerequisites
if use_themis:
    if st.session_state.get('themis_db_path') is None:
        st.warning("⚠️ Please upload a Themis database first")
        if st.button("Go to Upload"):
            st.switch_page("pages/1_📤_Upload.py")
        st.stop()
else:
    if st.session_state.get('questions_df') is None or st.session_state.get('patents_df') is None:
        st.warning("⚠️ Please upload files first")
        if st.button("Go to Upload"):
            st.switch_page("pages/1_📤_Upload.py")
        st.stop()

# File summary
with st.expander("📋 Uploaded Files Summary", expanded=False):
    if use_themis:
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
            st.info("No Themis database info available")
    else:
        show_file_summary(st.session_state.questions_df, st.session_state.patents_df)

st.markdown("---")

if use_themis:
    st.subheader("Embedding Settings")
    st.caption("These settings control how patents are processed during 'Run Analysis'")

    batch_size_options = {
        "32 - Very Slow (use if hitting API rate limits)": 32,
        "64 - Slow (use if encountering errors)": 64,
        "128 - Recommended (good balance of speed & reliability)": 128,
        "256 - Fast (for large databases, may hit rate limits)": 256
    }

    # Find current selection
    current_batch = st.session_state.get('batch_size', 128)
    current_label = next(
        (label for label, val in batch_size_options.items() if val == current_batch),
        "128 - Recommended (good balance of speed & reliability)"
    )

    batch_size_label = st.selectbox(
        "Embedding Batch Size",
        options=list(batch_size_options.keys()),
        index=list(batch_size_options.keys()).index(current_label),
        help="Controls how many text chunks are embedded per API call. Larger batches are faster but may hit rate limits."
    )
    st.session_state.batch_size = batch_size_options[batch_size_label]

    st.markdown("---")

    st.subheader("Chatbot Settings")
    st.caption("These settings control the AI assistant in the Chat interface")

    chatbot_model = st.text_input(
        "GPT Model",
        value=st.session_state.get('chatbot_model', 'gpt-4-turbo-preview'),
        help="Model name to use for the Themis chatbot (confirm the exact model name)."
    )
    st.session_state.chatbot_model = chatbot_model

    chatbot_temperature = st.slider(
        "Response Creativity",
        min_value=0.0,
        max_value=1.0,
        value=st.session_state.get('chatbot_temperature', 0.7),
        step=0.1,
        help="Higher = more creative, lower = more focused."
    )
    st.session_state.chatbot_temperature = chatbot_temperature

    chatbot_max_tokens = st.number_input(
        "Max Response Length",
        min_value=256,
        max_value=4000,
        value=st.session_state.get('chatbot_max_tokens', 2000),
        step=128,
        help="Maximum tokens in chatbot responses."
    )
    st.session_state.chatbot_max_tokens = chatbot_max_tokens
else:
    # Settings
    st.subheader("Analysis Parameters")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Matching Settings")

        similarity_threshold = st.slider(
            "Similarity Threshold",
            min_value=0.0,
            max_value=1.0,
            value=st.session_state.get('similarity_threshold', 0.40),
            step=0.05,
            help="Minimum similarity score (0-1) for a patent to be considered a match. Higher = more strict."
        )
        st.session_state.similarity_threshold = similarity_threshold

        top_k = st.number_input(
            "Top K Matches per Question",
            min_value=10,
            max_value=500,
            value=st.session_state.get('top_k', 100),
            step=10,
            help="Maximum number of patents to find for each question before filtering by threshold."
        )
        st.session_state.top_k = top_k

    with col2:
        st.markdown("### Filtering Settings")

        enforce_unique = st.checkbox(
            "Enforce Unique Patents",
            value=st.session_state.get('enforce_unique', True),
            help="If enabled, each patent will be assigned to only one question (the best match). If disabled, patents can appear in results for multiple questions."
        )
        st.session_state.enforce_unique = enforce_unique

        enable_assignee_filtering = st.checkbox(
            "Enable Assignee Filtering",
            value=st.session_state.get('enable_assignee_filtering', True),
            help="Parse company names from questions (e.g., 'Has Moen...') and filter results to only patents from those companies."
        )
        st.session_state.enable_assignee_filtering = enable_assignee_filtering

    st.markdown("---")

    # Advanced settings
    with st.expander("🔧 Advanced Settings", expanded=False):
        col1, col2 = st.columns(2)

        with col1:
            batch_size_options = {
                "32 - Very Slow": 32,
                "64 - Slow": 64,
                "128 - Recommended": 128,
                "256 - Fast": 256
            }

            current_batch = st.session_state.get('batch_size', 128)
            current_label = next(
                (label for label, val in batch_size_options.items() if val == current_batch),
                "128 - Recommended"
            )

            batch_size_label = st.selectbox(
                "Embedding Batch Size",
                options=list(batch_size_options.keys()),
                index=list(batch_size_options.keys()).index(current_label),
                help="Number of texts to embed in each API call. Higher = faster but more memory.",
                key="csv_batch_size"
            )
            st.session_state.batch_size = batch_size_options[batch_size_label]

        with col2:
            max_workers = st.number_input(
                "Max Parallel Explanation Workers",
                min_value=1,
                max_value=20,
                value=st.session_state.get('max_workers', 10),
                step=1,
                help="Number of parallel threads for generating explanations. Higher = faster but more API usage."
            )
            st.session_state.max_workers = max_workers

st.markdown("---")

# Cost/time estimate
st.subheader("💰 Cost Estimate")

if use_themis:
    metadata = st.session_state.get('themis_metadata') or {}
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

        st.caption("ℹ️ Estimates are approximate and assume ~30 chunks per patent.")
    else:
        st.info("No analyzed patents found to estimate cost.")
else:
    num_patents = len(st.session_state.patents_df) if st.session_state.patents_df is not None else 0
    num_questions = len(st.session_state.questions_df) if st.session_state.questions_df is not None else 0

    # Rough estimates
    chunks_estimate = num_patents * 3  # Avg 3 chunks per patent
    embedding_cost = (chunks_estimate * 500 / 1_000_000) * 0.13  # text-embedding-3-large
    explanation_cost = (top_k * 0.001)  # Very rough estimate
    total_cost = embedding_cost + explanation_cost

    time_estimate = max(3, num_patents / 500)  # Minutes

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Estimated Time", f"{time_estimate:.1f} min")

    with col2:
        st.metric("Estimated Cost", f"${total_cost:.2f}")

    with col3:
        st.metric("Estimated Chunks", f"~{chunks_estimate:,}")

    st.caption("ℹ️ Estimates are approximate and may vary based on patent length and API response times.")

st.markdown("---")

# Reset button
if st.button("🔄 Reset to Defaults"):
    if use_themis:
        st.session_state.batch_size = 128
        st.session_state.chatbot_model = 'gpt-4-turbo-preview'
        st.session_state.chatbot_temperature = 0.7
        st.session_state.chatbot_max_tokens = 2000
    else:
        st.session_state.similarity_threshold = 0.40
        st.session_state.top_k = 100
        st.session_state.enforce_unique = True
        st.session_state.enable_assignee_filtering = True
        st.session_state.batch_size = 128
        st.session_state.max_workers = 10
    st.rerun()

st.markdown("---")

# Navigation
create_navigation_buttons(
    back_page="pages/1_📤_Upload.py",
    next_page="pages/3_▶️_Run_Analysis.py",
    next_label="Next: Run Analysis"
)
