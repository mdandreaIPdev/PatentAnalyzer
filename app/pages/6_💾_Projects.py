"""Projects page for saving and loading .patentproj files."""

import streamlit as st
import sys
from pathlib import Path
from datetime import datetime
import time

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.app_state import initialize_session_state, reset_session_state, update_project_stats, get_analysis_summary
from app.project_manager import ProjectManager
from app.ui_components import create_navigation_buttons


st.set_page_config(page_title="Project Management", page_icon="💾", layout="wide")

initialize_session_state()

st.title("💾 Project Management")
st.markdown("Save your analysis as a project file or load an existing project.")
st.markdown("---")

# Current project info
st.subheader("📁 Current Project")

if st.session_state.get('project_name'):
    st.markdown(f"**Name:** {st.session_state.project_name}")

if st.session_state.get('project_path'):
    st.markdown(f"**File:** `{st.session_state.project_path}`")

if st.session_state.get('project_metadata'):
    metadata = st.session_state.project_metadata
    if 'created_at' in metadata:
        st.markdown(f"**Created:** {metadata['created_at']}")

# Project statistics
use_themis = st.session_state.get('use_themis', False)

if use_themis:
    # Themis mode statistics
    metadata = st.session_state.get('themis_metadata') or {}
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Patents", f"{metadata.get('total_patents', 0):,}")
    with col2:
        st.metric("Analyzed Patents", f"{metadata.get('analyzed_patents', 0):,}")
    with col3:
        st.metric("Buckets", metadata.get('bucket_count', 0))
    with col4:
        status = "Complete ✓" if st.session_state.get('analysis_complete', False) else "Not Run"
        st.metric("Analysis", status)
else:
    # CSV mode statistics
    summary = get_analysis_summary()
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Questions", summary['num_questions'])
    with col2:
        st.metric("Patents", summary['num_patents'])
    with col3:
        matches_count = len(st.session_state.matches_df) if st.session_state.get('matches_df') is not None else 0
        st.metric("Matches", matches_count)
    with col4:
        status = "Complete ✓" if st.session_state.get('analysis_complete', False) else "Not Run"
        st.metric("Analysis", status)

if st.session_state.get('project_modified', False):
    st.warning("⚠️ Project has unsaved changes")

st.markdown("---")

# Save project
st.subheader("💾 Save Project")

st.markdown("""
Save your current analysis (questions, patents, settings, and results) to a `.patentproj` file.
You can reload this file later to continue your work.
""")

project_name = st.text_input(
    "Project Name",
    value=st.session_state.get('project_name', 'Untitled Project'),
    help="Enter a descriptive name for your project"
)

# Generate default save path based on project name (use Downloads folder)
default_filename = f"{project_name.replace(' ', '_')}.patentproj"
downloads_folder = Path.home() / "Downloads"
default_save_path = st.session_state.get('project_path') or str(downloads_folder / default_filename)

save_path = st.text_input(
    "Save Location",
    value=default_save_path,
    help="Full path including filename (e.g., C:\\Users\\YourName\\Documents\\MyProject.patentproj). Default location is your Downloads folder."
)

if st.button("💾 Save Project", type="primary", use_container_width=True):
    # Ensure save directory exists
    save_dir = Path(save_path).parent
    try:
        save_dir.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        st.error(f"❌ Cannot create directory: {save_dir}")
        st.error(f"Error: {e}")
        st.info("💡 Try saving to your Desktop or Documents folder instead")
        st.stop()

    # Validate we have data to save
    if use_themis:
        # Themis mode validation
        if st.session_state.get('themis_db_path') is None or st.session_state.get('faiss_index') is None:
            st.error("❌ Cannot save: No Themis data loaded. Please run analysis first.")
        else:
            try:
                with st.spinner("Saving Themis project..."):
                    # Prepare settings
                    settings = {
                        'similarity_threshold': st.session_state.similarity_threshold,
                        'top_k': st.session_state.top_k,
                        'batch_size': st.session_state.batch_size,
                        'chatbot_model': st.session_state.get('chatbot_model', 'gpt-5.2'),
                        'chatbot_temperature': st.session_state.get('chatbot_temperature', 0.7),
                        'chatbot_max_tokens': st.session_state.get('chatbot_max_tokens', 2000),
                    }

                    # Ensure chat data has proper defaults
                    chat_sessions = st.session_state.get('chat_sessions') or []
                    current_session = st.session_state.get('current_session') or {
                        'messages': [],
                        'response_ids': [],
                        'tool_calls': [],
                        'created_at': datetime.now(),
                        'title': 'New Conversation'
                    }
                    themis_metadata = st.session_state.get('themis_metadata') or {}

                    # Save Themis project
                    ProjectManager.save_themis_project(
                        project_path=Path(save_path),
                        themis_db_path=st.session_state.themis_db_path,
                        faiss_index=st.session_state.faiss_index,
                        faiss_metadata=st.session_state.get('faiss_metadata', []),
                        chat_sessions=chat_sessions,
                        current_session=current_session,
                        settings=settings,
                        project_name=project_name,
                        themis_metadata=themis_metadata
                    )

                    # Update session state
                    st.session_state.project_name = project_name
                    st.session_state.project_path = str(Path(save_path))
                    st.session_state.project_modified = False

                    st.success(f"✓ Themis project saved successfully to: {save_path}")

            except Exception as e:
                st.error(f"❌ Failed to save project: {str(e)}")
                st.exception(e)
    else:
        # CSV mode validation
        if st.session_state.get('questions_df') is None or st.session_state.get('patents_df') is None:
            st.error("❌ Cannot save: No data loaded. Please upload files first.")
        else:
            try:
                with st.spinner("Saving project..."):
                    # Prepare settings
                    settings = {
                        'similarity_threshold': st.session_state.similarity_threshold,
                        'top_k': st.session_state.top_k,
                        'enforce_unique': st.session_state.enforce_unique,
                        'enable_assignee_filtering': st.session_state.enable_assignee_filtering,
                        'batch_size': st.session_state.batch_size,
                        'max_workers': st.session_state.max_workers,
                    }

                    # Save CSV project
                    ProjectManager.save_project(
                        project_path=Path(save_path),
                        questions_df=st.session_state.questions_df,
                        patents_df=st.session_state.patents_df,
                        matches_df=st.session_state.get('matches_df'),
                        settings=settings,
                        project_name=project_name,
                        chunk_df=st.session_state.get('chunk_df'),
                        assignee_metadata=st.session_state.get('assignee_metadata'),
                        key_items=st.session_state.get('key_items')
                    )

                    # Update session state
                    st.session_state.project_name = project_name
                    st.session_state.project_path = str(Path(save_path))
                    st.session_state.project_modified = False

                    st.success(f"✓ Project saved successfully to: {save_path}")

            except Exception as e:
                st.error(f"❌ Failed to save project: {str(e)}")
                st.exception(e)

st.markdown("---")

# Load project
st.subheader("📂 Load Existing Project")

st.markdown("""
**Note:** Loading a project will replace the current session data.
Make sure to save your current project if you have unsaved changes.
""")

load_path = st.text_input(
    "Project File Path",
    value="",
    help="Enter the path to a .patentproj file",
    key="load_path_input"
)

# File upload alternative
uploaded_project = st.file_uploader(
    "Or upload a .patentproj file",
    type=['patentproj'],
    help="Select a .patentproj file from your computer"
)

if st.button("📂 Load Project", use_container_width=True):
    project_to_load = None

    if uploaded_project:
        # Save uploaded file to temp location
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.patentproj') as tmp:
            tmp.write(uploaded_project.read())
            project_to_load = Path(tmp.name)
    elif load_path:
        project_to_load = Path(load_path)
    else:
        st.error("❌ Please provide a project file path or upload a file")

    if project_to_load:
        try:
            with st.spinner("Loading project..."):
                # First, check the manifest to determine project type
                import zipfile
                import json

                is_themis = False
                try:
                    with zipfile.ZipFile(project_to_load, 'r') as zipf:
                        if 'manifest.json' in zipf.namelist():
                            with zipf.open('manifest.json') as f:
                                manifest_check = json.load(f)
                                is_themis = manifest_check.get('mode') == 'themis'
                except Exception:
                    pass  # Will fail validation below

                if is_themis:
                    # Load Themis project
                    from app.db_cache import get_themis_db, clear_db_cache

                    project_data = ProjectManager.load_themis_project(project_to_load)

                    # Clear any existing cached connection
                    clear_db_cache()

                    # Update session state for Themis mode
                    st.session_state.use_themis = True
                    st.session_state.themis_db_path = project_data['themis_db_path']
                    st.session_state.faiss_index = project_data['faiss_index']
                    st.session_state.faiss_metadata = project_data['faiss_metadata']
                    st.session_state.chat_sessions = project_data['chat_sessions']
                    st.session_state.current_session = project_data['current_session']

                    # Get metadata from cached connection
                    themis_db = get_themis_db(project_data['themis_db_path'])
                    st.session_state.themis_metadata = themis_db.get_metadata()

                    # Load settings
                    settings = project_data['settings']
                    st.session_state.similarity_threshold = settings.get('similarity_threshold', 0.40)
                    st.session_state.top_k = settings.get('top_k', 100)
                    st.session_state.batch_size = settings.get('batch_size', 128)
                    st.session_state.chatbot_model = settings.get('chatbot_model', 'gpt-5.2')
                    st.session_state.chatbot_temperature = settings.get('chatbot_temperature', 0.7)
                    st.session_state.chatbot_max_tokens = settings.get('chatbot_max_tokens', 2000)

                    # Load manifest
                    manifest = project_data['manifest']
                    st.session_state.project_name = manifest.get('project_name', 'Loaded Themis Project')
                    st.session_state.project_metadata = manifest
                    st.session_state.project_path = str(project_to_load)

                    # Set analysis state
                    st.session_state.analysis_complete = True
                    st.session_state.project_modified = False

                    # Reset chatbot (will be reinitialized on Chat page)
                    st.session_state.chatbot = None

                    st.success(f"✓ Themis project loaded successfully: {st.session_state.project_name}")
                    st.info("Navigate to the Chat page to continue your conversations.")

                    time.sleep(1)
                    st.rerun()

                else:
                    # Load CSV project
                    # Validate project file
                    is_valid, error_msg = ProjectManager.validate_project(project_to_load)

                    if not is_valid:
                        st.error(f"❌ Invalid project file: {error_msg}")
                    else:
                        project_data = ProjectManager.load_project(project_to_load)

                        # Update session state
                        st.session_state.use_themis = False
                        st.session_state.questions_df = project_data['questions_df']
                        st.session_state.patents_df = project_data['patents_df']
                        st.session_state.matches_df = project_data.get('matches_df')
                        st.session_state.chunk_df = project_data.get('chunk_df')
                        st.session_state.assignee_metadata = project_data.get('assignee_metadata')
                        st.session_state.key_items = project_data.get('key_items')

                        # Load settings
                        settings = project_data['settings']
                        st.session_state.similarity_threshold = settings.get('similarity_threshold', 0.40)
                        st.session_state.top_k = settings.get('top_k', 100)
                        st.session_state.enforce_unique = settings.get('enforce_unique', True)
                        st.session_state.enable_assignee_filtering = settings.get('enable_assignee_filtering', True)
                        st.session_state.batch_size = settings.get('batch_size', 128)
                        st.session_state.max_workers = settings.get('max_workers', 10)

                        # Load manifest
                        manifest = project_data['manifest']
                        st.session_state.project_name = manifest.get('project_name', 'Loaded Project')
                        st.session_state.project_metadata = manifest
                        st.session_state.project_path = str(project_to_load)

                        # Set analysis state
                        if st.session_state.matches_df is not None:
                            st.session_state.analysis_complete = True
                        else:
                            st.session_state.analysis_complete = False

                        st.session_state.project_modified = False

                        # Update stats
                        update_project_stats()

                        st.success(f"✓ Project loaded successfully: {st.session_state.project_name}")
                        st.info("Navigate to other pages to view the loaded data.")

                        time.sleep(1)
                        st.rerun()

        except Exception as e:
            st.error(f"❌ Failed to load project: {str(e)}")
            st.exception(e)

st.markdown("---")

# New project
st.subheader("🆕 Start New Project")

st.markdown("""
Start a completely new project. This will clear all current data from the session.
""")

if st.button("🆕 New Project", use_container_width=True):
    if st.session_state.get('project_modified', False):
        st.warning("⚠️ You have unsaved changes. Are you sure you want to start a new project?")
        if st.button("Yes, discard changes and start new project"):
            reset_session_state()
            st.success("✓ New project started")
            st.rerun()
    else:
        reset_session_state()
        st.success("✓ New project started")
        st.rerun()

st.markdown("---")

# Navigation
create_navigation_buttons(
    back_page="pages/5_📊_Results.py" if st.session_state.get('analysis_complete', False) else "app/main.py",
    next_page="app/main.py",
    next_label="Home →"
)
