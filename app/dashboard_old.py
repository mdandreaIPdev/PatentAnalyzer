from __future__ import annotations

"""Streamlit dashboard for exploring HVAC patent IP space analysis."""

import sys
import pathlib
import pandas as pd
import streamlit as st
from datetime import datetime

# Add parent directory to path to find hvac_patents module
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from hvac_patents import config
from hvac_patents.loader import load_csv
# No longer needed, as explanations are pre-computed
# from hvac_patents.explain import generate_explanation

_DEFAULT_MATCHES = pathlib.Path("matches.parquet")
_DEFAULT_CSV = pathlib.Path("data/carrier_distributed_compute.csv")


@st.cache_data
def load_data(matches_path: pathlib.Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load all matches from Parquet and identify the single best-matching question for each patent."""
    df = pd.read_parquet(matches_path)
    
    # For each patent, find its best matching question (highest similarity)
    best_matches = df.loc[df.groupby('publication_number')['similarity'].idxmax()]
    
    return df, best_matches


@st.cache_data  
def load_patent_metadata() -> pd.DataFrame:
    """Load patent metadata (titles, assignees) from CSV."""
    try:
        if _DEFAULT_CSV.exists():
            full_df = load_csv(_DEFAULT_CSV)
            subset_df: pd.DataFrame = full_df[['Publication Number', 'Title', 'Standardized Current Assignee']].copy()  # type: ignore
            return subset_df
        else:
            return pd.DataFrame({'Publication Number': [], 'Title': [], 'Standardized Current Assignee': []})
    except Exception:
        return pd.DataFrame({'Publication Number': [], 'Title': [], 'Standardized Current Assignee': []})


def get_patent_info(publication_number: str, metadata_df: pd.DataFrame) -> tuple[str, str]:
    """Get title and assignee for a publication number."""
    try:
        row = metadata_df[metadata_df['Publication Number'] == publication_number]
        if not row.empty:
            title = row.iloc[0]['Title']
            assignee = row.iloc[0]['Standardized Current Assignee']
            return str(title), str(assignee)
    except Exception:
        pass
    return 'Title not available', 'Assignee not available'


def main():
    """Main dashboard application for HVAC Patent IP Analysis."""
    st.set_page_config(
        page_title="HVAC Patent IP Explorer", 
        layout="wide",
        page_icon="🏗️"
    )
    
    # Header with context
    st.title("🏗️ HVAC Patent IP Space Analysis")
    st.markdown("""
    **Distributed Computing in HVAC & Building Management Systems**
    
    *Exploring pre-computed patent analysis related to GPU integration, distributed computing, and intelligent HVAC systems.*
    """)
    
    # Load matches file (or prompt user)
    if not _DEFAULT_MATCHES.exists():
        st.error(
            f"⚠️ Patent analysis data not found at `{_DEFAULT_MATCHES}`", 
            icon="🚨"
        )
        st.markdown("""
        **To get started:**
        1. Ensure your patent CSV file is in `data/carrier_distributed_compute.csv`
        2. Run the processing command: `python -m hvac_patents load`
        3. Refresh this page
        """)
        st.stop()
    
    all_matches_df, best_matches_df = load_data(_DEFAULT_MATCHES)
    
    # Simple analysis - no sidebar bullshit
    show_key_considerations(best_matches_df, all_matches_df)


# ----------------------- NEW KEY CONSIDERATION VIEW ----------------------- #

def show_key_considerations(best_matches_df: pd.DataFrame, all_matches_df: pd.DataFrame):
    """Simple, clean interface for viewing questions and their top patents."""
    st.header("🧩 Key Questions & Example Patents")
    
    # Load patent metadata separately
    metadata_df = load_patent_metadata()

    # --- Add Full Data Export ---
    st.sidebar.header("Data Export")
    
    # Merge all matches with metadata for a comprehensive export
    export_df = pd.merge(
        all_matches_df,
        metadata_df,
        left_on='publication_number',
        right_on='Publication Number',
        how='left'
    )
    
    csv_export_data = export_df.to_csv(index=False)
    
    st.sidebar.download_button(
        "💾 Export All Findings",
        data=csv_export_data,
        file_name="hvac_patent_all_findings.csv",
        mime="text/csv",
        help="Download the complete dataset of all patent-question matches with metadata."
    )
    # --- End Full Data Export ---
    
    # Get ALL questions directly from config, not from the dataset
    all_questions = []
    for category, questions in config.KEY_ITEMS.items():
        for question in questions:
            all_questions.append(question)
    
    st.info(f"📋 Found {len(all_questions)} key questions across all categories")
    
    # Simple question selector - no bullshit
    selected_question = st.selectbox(
        "Select a question to view example patents:",
        all_questions,
        key="question_select"
    )
    
    if not selected_question:
        st.warning("Please select a question.")
        return
        
    st.markdown("---")
    
    # Show the selected question prominently
    st.subheader("🔑 Question:")
    st.markdown(f"**{selected_question}**")
    
    # Get patents assigned to this question (each patent appears only once across all questions)
    question_patents = best_matches_df[best_matches_df['key_text'] == selected_question].head(3)
    
    # If no patents are found as a "best match", find the top patent for this question from all matches
    is_best_match = True
    if question_patents.empty:
        is_best_match = False
        # Find the best available patent for this question from the complete dataset
        fallback_patents = all_matches_df[all_matches_df['key_text'] == selected_question]
        question_patents = pd.DataFrame(fallback_patents).sort_values(by='similarity', ascending=False).head(1)

    if question_patents.empty:
        st.warning("No patents found for this question, even after searching all matches.")
        return
    
    st.subheader(f"📄 Top {len(question_patents)} Example Patents:")

    # Add a note if we're showing a "next-best" match
    if not is_best_match:
        st.info("ℹ️ No patent had this question as its top match. Showing the most relevant patent found overall.", icon="💡")
    
    # Show patents in clean columns
    cols = st.columns(len(question_patents))
    for i, col in enumerate(cols):
        with col:
            patent = question_patents.iloc[i]
            st.markdown(f"#### Patent {i+1}: {patent['publication_number']}")
            
            # Get patent title and assignee from metadata
            title, assignee = get_patent_info(str(patent['publication_number']), metadata_df)
            st.markdown(f"**Title:** {title}")
            st.markdown(f"**Assignee:** {assignee}")
            
            # Display pre-computed analysis
            if 'explanation' in patent and patent['explanation']:
                st.markdown("**Analysis:**")
                st.markdown(patent['explanation'])
            else:
                st.warning("No analysis available.")

            # Show other questions this patent was considered for
            other_matches_data = all_matches_df[
                (all_matches_df['publication_number'] == patent['publication_number']) &
                (all_matches_df['key_text'] != selected_question)
            ]
            
            # Ensure it's a DataFrame and sort
            other_matches = pd.DataFrame(other_matches_data).sort_values(by='similarity', ascending=False)

            if not other_matches.empty:
                with st.expander("Also relevant for:", expanded=False):
                    for _, other_match in other_matches.head(2).iterrows():
                        st.caption(f"- {other_match['key_text'][:80]}... (Score: {other_match['similarity']:.3f})")
            
            # Show excerpt in clean format
            st.markdown("**Patent Excerpt:**")
            excerpt = str(patent['chunk_text'])
            if len(excerpt) > 500:
                excerpt = excerpt[:500] + "..."
            st.text_area(
                f"Excerpt {i+1}", 
                value=excerpt,
                height=200,
                disabled=True,
                label_visibility="collapsed"
            )
    
    st.markdown("---")
    
    # Export option
    if not question_patents.empty:
        csv_data = question_patents.to_csv(index=False)
        st.download_button(
            "💾 Export Results",
            csv_data,
            f"question_patents.csv",
            "text/csv"
        )


if __name__ == "__main__":
    main()