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

    This application helps you analyze patent landscapes using AI-powered semantic search
    and interactive chatbot capabilities with Themis patent databases.

    #### Getting Started:

    1. **📤 Upload** - Upload your Themis database (.db file) or CSV files
    2. **⚙️ Configure** - Set analysis parameters (similarity threshold, etc.)
    3. **▶️ Run Analysis** - Execute the analysis pipeline and build search index
    4. **💬 Chat** - Ask questions about patents using the AI chatbot (Themis mode)
    5. **📊 Results** - View matched patents and analysis results
    6. **💾 Projects** - Save and load complete analysis projects

    #### Navigation:
    Use the sidebar to navigate between pages.

    ---
    """)

    # Status overview
    use_themis = st.session_state.get('use_themis', True)

    if use_themis:
        # Themis mode metrics
        col1, col2, col3 = st.columns(3)

        with col1:
            themis_metadata = st.session_state.get('themis_metadata') or {}
            total_patents = themis_metadata.get('total_patents', 0)
            st.metric("Patents in Database", f"{total_patents:,}")

        with col2:
            db_loaded = "✓ Loaded" if st.session_state.get('themis_db') else "Not Loaded"
            st.metric("Themis Database", db_loaded)

        with col3:
            status = "Complete ✓" if st.session_state.get('analysis_complete', False) else "Not Run"
            st.metric("Analysis Status", status)
    else:
        # CSV mode metrics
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

    # Quick upload for Themis mode (no database loaded)
    if use_themis and not st.session_state.get('themis_db_path'):
        st.subheader("Quick Start: Upload Themis Database")
        st.markdown("Upload your `.db` file to begin analysis")

        import tempfile
        from uuid import uuid4
        from app.themis_importer import ThemisImporter

        db_file = st.file_uploader(
            "Choose Themis database file (.db)",
            type=['db'],
            key='quick_themis_uploader',
            help="Upload a .db file from Themis landscape analysis"
        )

        if db_file is not None:
            try:
                # Save to temp location
                temp_dir = Path(tempfile.gettempdir()) / "patent_analysis"
                temp_dir.mkdir(exist_ok=True)
                safe_name = Path(db_file.name).name
                db_path = temp_dir / f"{uuid4().hex}_{safe_name}"

                with open(db_path, 'wb') as f:
                    f.write(db_file.getbuffer())

                # Validate
                with st.spinner("Validating database..."):
                    is_valid, error = ThemisImporter.validate_themis_db(str(db_path))

                if is_valid:
                    info = ThemisImporter.get_db_info(str(db_path))

                    # Store in session (db connection is cached, not stored in session state)
                    st.session_state.themis_db_path = str(db_path)
                    st.session_state.themis_metadata = info
                    st.session_state.themis_optimized = info.get('has_optimization', False)
                    st.session_state.faiss_index = None
                    st.session_state.faiss_metadata = None

                    st.success(f"✓ Loaded: {db_file.name}")

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Patents", f"{info['analyzed_patents']:,}")
                    with col2:
                        st.metric("Buckets", info['bucket_count'])
                    with col3:
                        st.metric("Size", f"{info['file_size_mb']:.1f} MB")

                    st.info("👉 Click 'Run Analysis' below to process the database")

                    # Direct action buttons
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("▶️ Run Analysis Now", type="primary", use_container_width=True):
                            # Set flags to trigger analysis automatically when page loads
                            st.session_state.analysis_running = True
                            st.session_state.analysis_complete = False
                            st.session_state.analysis_error = None
                            st.switch_page("pages/3_▶️_Run_Analysis.py")
                    with col2:
                        if st.button("⚙️ Configure Settings", use_container_width=True):
                            st.switch_page("pages/2_⚙️_Configure.py")
                else:
                    st.error(f"Invalid database: {error}")
                    st.session_state.themis_db_path = None

            except Exception as e:
                st.error(f"Failed to load database: {str(e)}")
                st.session_state.themis_db_path = None

        st.markdown("---")

    # Quick actions
    st.subheader("Quick Actions")

    if use_themis:
        # Themis mode quick actions
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            if st.button("📤 Upload Database", use_container_width=True):
                st.switch_page("pages/1_📤_Upload.py")

        with col2:
            if st.session_state.get('analysis_complete', False):
                if st.button("💬 Chat with AI", use_container_width=True):
                    st.switch_page("pages/4_💬_Chat.py")
            else:
                st.button("💬 Chat with AI", disabled=True, use_container_width=True)

        with col3:
            if st.session_state.get('analysis_complete', False):
                if st.button("📊 View Results", use_container_width=True):
                    st.switch_page("pages/5_📊_Results.py")
            else:
                st.button("📊 View Results", disabled=True, use_container_width=True)

        with col4:
            if st.button("💾 Manage Projects", use_container_width=True):
                st.switch_page("pages/6_💾_Projects.py")
    else:
        # CSV mode quick actions
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("📤 Upload Files", use_container_width=True):
                st.switch_page("pages/1_📤_Upload.py")

        with col2:
            if st.session_state.get('analysis_complete', False):
                if st.button("📊 View Results", use_container_width=True):
                    st.switch_page("pages/5_📊_Results.py")
            else:
                st.button("📊 View Results", disabled=True, use_container_width=True)

        with col3:
            if st.button("💾 Manage Projects", use_container_width=True):
                st.switch_page("pages/6_💾_Projects.py")

    # Footer
    st.markdown("---")
    st.caption("Patent Analysis Application v1.0 | Powered by OpenAI")


if __name__ == "__main__":
    main()
