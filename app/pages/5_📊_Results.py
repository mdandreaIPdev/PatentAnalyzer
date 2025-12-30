"""Results page - adapted from original dashboard to use session state."""

import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.app_state import initialize_session_state
from app.ui_components import create_navigation_buttons


st.set_page_config(page_title="Results", page_icon="📊", layout="wide")

initialize_session_state()

st.title("📊 Analysis Results")
st.markdown("View matched patents and AI-generated explanations for each question.")
st.markdown("---")

# Check if analysis is complete
if not st.session_state.get('analysis_complete', False):
    st.warning("⚠️ No analysis results available. Please run the analysis first.")
    if st.button("← Go to Run Analysis"):
        st.switch_page("pages/3_▶️_Run_Analysis.py")
    st.stop()

# Load results from session state
matches_df = st.session_state.get('matches_df')
patents_df = st.session_state.get('patents_df')

if matches_df is None or len(matches_df) == 0:
    st.info("No matches found. Try adjusting the similarity threshold or questions.")
    if st.button("← Go to Configure"):
        st.switch_page("pages/2_⚙️_Configure.py")
    st.stop()

# Get best matches (highest similarity per patent)
best_matches_df = matches_df.loc[matches_df.groupby('publication_number')['similarity'].idxmax()]

# Sidebar - export
st.sidebar.header("Data Export")

# Export all matches
export_df = pd.merge(
    matches_df,
    patents_df[['Publication Number', 'Title (Translated)(English)', 'Standardized Current Assignee']] if 'Standardized Current Assignee' in patents_df.columns else patents_df[['Publication Number', 'Title (Translated)(English)']],
    left_on='publication_number',
    right_on='Publication Number',
    how='left'
)

csv_export_data = export_df.to_csv(index=False)

st.sidebar.download_button(
    "💾 Export All Findings (CSV)",
    data=csv_export_data,
    file_name=f"{st.session_state.get('project_name', 'analysis')}_all_findings.csv",
    mime="text/csv",
    help="Download the complete dataset of all patent-question matches with metadata."
)

# Main content
all_questions = sorted(matches_df['key_text'].dropna().unique().tolist())

st.info(f"📋 Found {len(all_questions)} questions with matches | {len(matches_df)} total matches | {len(best_matches_df)} unique patents")

# Question selector
selected_question = st.selectbox(
    "Select a question to view example patents:",
    all_questions,
    key="question_select"
)

if not selected_question:
    st.warning("Please select a question.")
    st.stop()

st.markdown("---")

# Show the selected question prominently
st.subheader("🔑 Question:")
st.markdown(f"**{selected_question}**")

# Check if assignee filtering was applied
if 'assignee_filter_applied' in matches_df.columns:
    question_matches_all = matches_df[matches_df['key_text'] == selected_question]
    if not question_matches_all.empty and question_matches_all.iloc[0]['assignee_filter_applied']:
        st.info("🎯 **Assignee Filtering Active:** Results limited to patents from specific companies mentioned in the question.", icon="🔍")

# Get patents assigned to this question
question_patents = best_matches_df[best_matches_df['key_text'] == selected_question].head(3)

# Fallback if no "best match"
is_best_match = True
if question_patents.empty:
    is_best_match = False
    fallback_patents = matches_df[matches_df['key_text'] == selected_question]
    question_patents = pd.DataFrame(fallback_patents).sort_values(by='similarity', ascending=False).head(1)

if question_patents.empty:
    st.warning("No patents found for this question.")
    st.stop()

st.subheader(f"📄 Top {len(question_patents)} Example Patents:")

if not is_best_match:
    st.info("ℹ️ No patent had this question as its top match. Showing the most relevant patent found overall.", icon="💡")

# Display patents
cols = st.columns(len(question_patents))

for i, col in enumerate(cols):
    with col:
        patent = question_patents.iloc[i]
        pub_num = str(patent['publication_number'])

        st.markdown(f"#### Patent {i+1}: {pub_num}")

        # Get patent metadata
        patent_info = patents_df[patents_df['Publication Number'] == pub_num]

        if not patent_info.empty:
            title = patent_info.iloc[0]['Title (Translated)(English)']
            st.markdown(f"**Title:** {title}")

            if 'Standardized Current Assignee' in patent_info.columns:
                assignee = patent_info.iloc[0]['Standardized Current Assignee']
                st.markdown(f"**Assignee:** {assignee}")

        # Similarity score
        st.metric("Similarity Score", f"{patent['similarity']:.3f}")

        # Display pre-computed analysis
        if 'explanation' in patent and patent['explanation']:
            st.markdown("**Analysis:**")
            st.markdown(patent['explanation'])
        else:
            st.warning("No analysis available.")

        # Show other relevant questions
        other_matches_data = matches_df[
            (matches_df['publication_number'] == pub_num) &
            (matches_df['key_text'] != selected_question)
        ]

        other_matches = pd.DataFrame(other_matches_data).sort_values(by='similarity', ascending=False)

        if not other_matches.empty:
            with st.expander("Also relevant for:", expanded=False):
                for _, other_match in other_matches.head(2).iterrows():
                    st.caption(f"- {other_match['key_text'][:80]}... (Score: {other_match['similarity']:.3f})")

        # Show excerpt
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

# Export results for this question
if not question_patents.empty:
    csv_data = question_patents.to_csv(index=False)
    st.download_button(
        "💾 Export Results for This Question",
        csv_data,
        f"question_results_{selected_question[:30]}.csv",
        "text/csv"
    )

st.markdown("---")

# Navigation
create_navigation_buttons(
    back_page="pages/3_▶️_Run_Analysis.py",
    next_page="pages/6_💾_Projects.py",
    next_label="Save Project →"
)
