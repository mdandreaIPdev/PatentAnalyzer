"""Patent Analysis Desktop Application - Main Entry Point

Launch with: streamlit run app/main.py
"""

import streamlit as st
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.app_state import initialize_session_state


# Configure the page
st.set_page_config(
    page_title="Patent Analysis Application",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)


def main():
    """Main application entry point."""

    # Initialize session state on first run
    initialize_session_state()

    # Main page content
    st.title("🔬 Patent Analysis Application")
    st.markdown("---")

    # Welcome message
    st.markdown("""
    ### Welcome to the Patent Analysis Tool

    This application helps you analyze patent documents against key technical questions
    using AI-powered semantic matching and intelligent company filtering.

    #### Getting Started:

    1. **📤 Upload** - Upload your patent CSV files and questions CSV
    2. **⚙️ Configure** - Set analysis parameters (similarity threshold, etc.)
    3. **▶️ Run Analysis** - Execute the analysis pipeline
    4. **📊 Results** - View matched patents and explanations
    5. **💾 Projects** - Save and load complete analysis projects

    #### Navigation:
    Use the sidebar to navigate between pages.

    ---
    """)

    # Status overview
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Questions Loaded",
            st.session_state.get('num_questions', 0)
        )

    with col2:
        st.metric(
            "Patents Loaded",
            st.session_state.get('num_patents', 0)
        )

    with col3:
        status = "Complete ✓" if st.session_state.get('analysis_complete', False) else "Not Run"
        st.metric("Analysis Status", status)

    st.markdown("---")

    # Quick actions
    st.subheader("Quick Actions")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("📤 Start New Analysis", use_container_width=True):
            st.switch_page("pages/1_📤_Upload.py")

    with col2:
        if st.session_state.get('analysis_complete', False):
            if st.button("📊 View Results", use_container_width=True):
                st.switch_page("pages/4_📊_Results.py")
        else:
            st.button("📊 View Results", disabled=True, use_container_width=True)

    with col3:
        if st.button("💾 Manage Projects", use_container_width=True):
            st.switch_page("pages/5_💾_Projects.py")

    # Footer
    st.markdown("---")
    st.caption("Patent Analysis Application v1.0 | Powered by OpenAI")


if __name__ == "__main__":
    main()
