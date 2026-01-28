"""Chat page for Themis AI-powered patent analysis."""

import streamlit as st
import sys
from pathlib import Path
from datetime import datetime
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.app_state import initialize_session_state
from app.themis_chatbot import ThemisChatbot
from app.db_cache import get_current_themis_db
from app.ui_components import create_navigation_buttons

st.set_page_config(page_title="Chat", page_icon="💬", layout="wide")

initialize_session_state()

st.title("💬 Patent Analysis Chat")
st.markdown("Ask questions about your patent landscape using natural language.")
st.markdown("---")

# Check prerequisites
if not st.session_state.get('use_themis', False):
    st.warning("⚠️ Chat is only available in Themis mode. Please upload a Themis database first.")
    create_navigation_buttons(
        back_page="pages/3_▶️_Run_Analysis.py",
        next_page="pages/5_📊_Results.py",
        next_disabled=True
    )
    st.stop()

if not st.session_state.get('analysis_complete', False):
    st.warning("⚠️ Please run the analysis first to enable the chatbot.")
    create_navigation_buttons(
        back_page="pages/3_▶️_Run_Analysis.py",
        next_page="pages/5_📊_Results.py",
        next_disabled=True
    )
    st.stop()

# Initialize chatbot if not already done
if st.session_state.get('chatbot') is None:
    try:
        with st.spinner("Initializing chatbot..."):
            # Get cached database connection (don't store in session state)
            themis_db = get_current_themis_db()

            chatbot = ThemisChatbot(
                faiss_index=st.session_state.faiss_index,
                faiss_metadata=st.session_state.faiss_metadata,
                themis_db=themis_db,
                model=st.session_state.get('chatbot_model', 'gpt-5.2'),
                temperature=st.session_state.get('chatbot_temperature', 0.7),
                reasoning_effort=st.session_state.get('chatbot_reasoning', 'medium'),
                verbosity=st.session_state.get('chatbot_verbosity', 'medium')
            )
            st.session_state.chatbot = chatbot
    except Exception as e:
        st.error(f"❌ Failed to initialize chatbot: {str(e)}")
        st.code(str(e))
        create_navigation_buttons(
            back_page="pages/3_▶️_Run_Analysis.py",
            next_page="pages/5_📊_Results.py",
            next_disabled=True
        )
        st.stop()

# Initialize current session if needed
if st.session_state.get('current_session') is None:
    st.session_state.current_session = {
        'messages': [],
        'response_ids': [],
        'tool_calls': [],
        'created_at': datetime.now(),
        'title': 'New Conversation'
    }

# Sidebar: Session management
with st.sidebar:
    st.subheader("💬 Conversations")

    # New conversation button
    if st.button("🔄 Start New Conversation", use_container_width=True):
        # Save current session to history if it has messages
        if st.session_state.current_session['messages']:
            # Auto-generate title from first user message
            first_user_msg = next(
                (msg['content'] for msg in st.session_state.current_session['messages'] if msg['role'] == 'user'),
                'Untitled'
            )
            st.session_state.current_session['title'] = first_user_msg[:50] + ('...' if len(first_user_msg) > 50 else '')
            st.session_state.chat_sessions.append(st.session_state.current_session)

        # Reset current session
        st.session_state.current_session = {
            'messages': [],
            'response_ids': [],
            'tool_calls': [],
            'created_at': datetime.now(),
            'title': 'New Conversation'
        }
        st.rerun()

    st.markdown("---")

    # List previous sessions
    if st.session_state.get('chat_sessions'):
        st.caption(f"**Previous Conversations ({len(st.session_state.chat_sessions)})**")

        for idx, session in enumerate(reversed(st.session_state.chat_sessions)):
            with st.expander(f"📝 {session['title']}", expanded=False):
                st.caption(f"Created: {session['created_at'].strftime('%Y-%m-%d %H:%M')}")
                st.caption(f"Messages: {len(session['messages'])}")

                if st.button(f"Load", key=f"load_{idx}", use_container_width=True):
                    # Save current if it has messages
                    if st.session_state.current_session['messages']:
                        st.session_state.chat_sessions.append(st.session_state.current_session)

                    # Load selected session
                    st.session_state.current_session = session
                    # Remove from history
                    st.session_state.chat_sessions.remove(session)
                    st.rerun()
    else:
        st.caption("No previous conversations")

    st.markdown("---")

    # Export chat
    if st.session_state.current_session['messages']:
        st.subheader("📥 Export")

        export_data = {
            'title': st.session_state.current_session['title'],
            'created_at': st.session_state.current_session['created_at'].isoformat(),
            'messages': st.session_state.current_session['messages'],
            'tool_calls': st.session_state.current_session.get('tool_calls', [])
        }

        export_json = json.dumps(export_data, indent=2)

        st.download_button(
            label="Download Chat History",
            data=export_json,
            file_name=f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True
        )

    st.markdown("---")

    # Chatbot settings
    st.subheader("⚙️ Model Settings")

    # Reasoning effort selector
    reasoning_options = ["none", "low", "medium", "high", "xhigh"]
    reasoning_descriptions = {
        "none": "Fastest - No extended reasoning (similar to GPT-4)",
        "low": "Quick - Minimal reasoning time",
        "medium": "Balanced - Moderate reasoning effort (recommended)",
        "high": "Thorough - Maximum reasoning for complex questions",
        "xhigh": "Maximum - Deepest reasoning for hardest problems"
    }

    current_reasoning = st.session_state.get('chatbot_reasoning', 'medium')
    reasoning_index = reasoning_options.index(current_reasoning)

    new_reasoning = st.selectbox(
        "Reasoning Effort",
        options=reasoning_options,
        index=reasoning_index,
        format_func=lambda x: f"{x.title()} - {reasoning_descriptions[x]}",
        help="Controls how much the model thinks before responding. Higher = slower but more thorough."
    )

    # Verbosity selector
    verbosity_options = ["low", "medium", "high"]
    verbosity_descriptions = {
        "low": "Concise answers",
        "medium": "Balanced detail",
        "high": "Detailed explanations"
    }

    current_verbosity = st.session_state.get('chatbot_verbosity', 'medium')
    verbosity_index = verbosity_options.index(current_verbosity)

    new_verbosity = st.selectbox(
        "Response Verbosity",
        options=verbosity_options,
        index=verbosity_index,
        format_func=lambda x: f"{x.title()} - {verbosity_descriptions[x]}",
        help="Controls response length. Low = concise, High = detailed explanations."
    )

    # Show temperature control only if reasoning is "none"
    if new_reasoning == "none":
        current_temp = st.session_state.get('chatbot_temperature', 0.7)
        new_temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.0,
            value=current_temp,
            step=0.1,
            help="Controls randomness. Only available when reasoning effort is 'none'."
        )
    else:
        new_temperature = st.session_state.get('chatbot_temperature', 0.7)
        st.caption("💡 Temperature disabled when using reasoning effort > none")

    # Apply settings button
    if (new_reasoning != current_reasoning or
        new_verbosity != current_verbosity or
        (new_reasoning == "none" and new_temperature != st.session_state.get('chatbot_temperature', 0.7))):

        if st.button("🔄 Apply Settings", use_container_width=True):
            st.session_state.chatbot_reasoning = new_reasoning
            st.session_state.chatbot_verbosity = new_verbosity
            st.session_state.chatbot_temperature = new_temperature
            st.session_state.chatbot = None  # Force reinitialize
            st.rerun()

    st.markdown("---")

    # Available buckets
    with st.expander("📊 Available Buckets", expanded=False):
        try:
            themis_db = get_current_themis_db()
            buckets = themis_db.list_buckets()
            for bucket in buckets:
                st.caption(f"• {bucket}")
        except Exception as e:
            st.caption(f"Error loading buckets: {e}")

    # Debug: Show if bucket definitions are loaded into system prompt
    with st.expander("🔍 System Prompt Debug", expanded=False):
        try:
            chatbot = st.session_state.get('chatbot')
            if chatbot and hasattr(chatbot, '_instructions_debug'):
                debug_info = chatbot._instructions_debug
                st.write(f"**Buckets loaded:** {debug_info.get('bucket_count', 'Unknown')}")
                st.write(f"**Prompt size:** {debug_info.get('total_chars', 'Unknown')} chars")
                if 'buckets_loaded' in debug_info:
                    st.write("**Bucket names:**")
                    for name in debug_info.get('buckets_loaded', []):
                        st.caption(f"  • {name}")
                if 'error' in debug_info:
                    st.error(f"Error: {debug_info['error']}")
            elif chatbot:
                st.write(f"**Prompt size:** {len(chatbot.instructions)} chars")
                st.caption("(No debug info - chatbot may need reinitialization)")
            else:
                st.caption("Chatbot not initialized yet")
        except Exception as e:
            st.caption(f"Debug error: {e}")

# Main chat area
st.subheader("Conversation")

# Display chat history
chat_container = st.container()

with chat_container:
    if not st.session_state.current_session['messages']:
        st.info("""
        👋 **Welcome to the Themis Patent Analysis Chatbot!**

        You can ask questions like:
        - "Find patents about [technology or concept]"
        - "Show me top patents in the [bucket name] bucket"
        - "Which companies dominate the [bucket name] space?"
        - "Compare [publication number 1] and [publication number 2]"
        - "Find patents about [concept] that score high in [bucket name]"

        The chatbot has access to:
        - **Semantic search** - Find patents by meaning/concept
        - **Bucket analysis** - Query Themis bucket scores
        - **Competitive intelligence** - Analyze company portfolios
        - **Patent comparison** - Side-by-side analysis
        """)
    else:
        # Display message history
        for msg in st.session_state.current_session['messages']:
            if msg['role'] == 'user':
                with st.chat_message("user"):
                    st.write(msg['content'])

            elif msg['role'] == 'assistant':
                with st.chat_message("assistant"):
                    content = msg.get('content', '')
                    if content and content != "(No text response)":
                        st.write(content)
                    elif content == "(No text response)":
                        st.info("Model used tools but did not provide a text summary.")

                    # Show tool calls if present
                    msg_idx = st.session_state.current_session['messages'].index(msg)
                    tool_calls = [
                        tc for tc in st.session_state.current_session.get('tool_calls', [])
                        if tc.get('message_index') == msg_idx
                    ]

                    if tool_calls:
                        with st.expander("🔧 Tools Used", expanded=False):
                            for tc in tool_calls:
                                st.markdown(f"**{tc['name']}**")
                                if tc.get('arguments'):
                                    st.json(tc['arguments'])
                                if tc.get('output'):
                                    st.caption(str(tc['output'])[:200] + '...' if len(str(tc['output'])) > 200 else str(tc['output']))

# User input
user_input = st.chat_input("Ask a question about the patents...")

if user_input:
    # Add user message to history
    st.session_state.current_session['messages'].append({
        'role': 'user',
        'content': user_input
    })

    # Display user message immediately
    with chat_container:
        with st.chat_message("user"):
            st.write(user_input)

    # Get chatbot response
    with chat_container:
        with st.chat_message("assistant"):
            # Show reasoning effort so user knows what to expect
            reasoning = st.session_state.get('chatbot_reasoning', 'medium')
            effort_times = {
                'none': '~30 seconds',
                'low': '~1-2 minutes',
                'medium': '~2-5 minutes',
                'high': '~5-15 minutes',
                'xhigh': '~10-30 minutes'
            }
            expected_time = effort_times.get(reasoning, '~2-5 minutes')

            with st.spinner(f"Thinking... (reasoning: {reasoning}, typically {expected_time})"):
                try:
                    chatbot = st.session_state.chatbot

                    # Get previous response ID for conversation continuity
                    previous_response_id = (
                        st.session_state.current_session['response_ids'][-1]
                        if st.session_state.current_session['response_ids']
                        else None
                    )

                    # Query chatbot
                    response = chatbot.query(
                        user_input=user_input,
                        previous_response_id=previous_response_id
                    )

                    # Debug: Check response
                    response_text = response.get('response', '')

                    if not response_text:
                        st.warning("⚠️ Model returned empty response. This may indicate an API issue.")
                        st.json({"response_keys": list(response.keys()), "tool_calls": len(response.get('tool_calls', []))})

                    # Display response
                    if response_text:
                        st.write(response_text)
                    else:
                        st.info("The model did not return a text response (may have only used tools).")

                    # Add to message history
                    st.session_state.current_session['messages'].append({
                        'role': 'assistant',
                        'content': response_text if response_text else "(No text response)"
                    })

                    # Store response ID
                    st.session_state.current_session['response_ids'].append(
                        response.get('response_id', '')
                    )

                    # Store tool calls with message index
                    if response.get('tool_calls'):
                        message_index = len(st.session_state.current_session['messages']) - 1
                        for tc in response['tool_calls']:
                            tc['message_index'] = message_index
                        st.session_state.current_session['tool_calls'].extend(
                            response['tool_calls']
                        )

                        # Display tool calls
                        with st.expander("🔧 Tools Used", expanded=False):
                            for tc in response['tool_calls']:
                                st.markdown(f"**{tc['name']}**")
                                if tc.get('arguments'):
                                    st.json(tc['arguments'])
                                if tc.get('output'):
                                    st.caption(str(tc['output'])[:200] + '...' if len(str(tc['output'])) > 200 else str(tc['output']))

                except Exception as e:
                    error_msg = f"Error: {str(e)}"
                    st.error(error_msg)

                    # Add error to history
                    st.session_state.current_session['messages'].append({
                        'role': 'assistant',
                        'content': f"❌ {error_msg}"
                    })

                    # Show detailed error in expander
                    with st.expander("Error Details", expanded=True):
                        st.code(str(e))
                        import traceback
                        st.code(traceback.format_exc())

    # Rerun to update UI
    st.rerun()

# Statistics
st.markdown("---")

col1, col2, col3 = st.columns(3)

with col1:
    msg_count = len([m for m in st.session_state.current_session['messages'] if m['role'] == 'user'])
    st.metric("Questions Asked", msg_count)

with col2:
    tool_count = len(st.session_state.current_session.get('tool_calls', []))
    st.metric("Tools Used", tool_count)

with col3:
    session_count = len(st.session_state.get('chat_sessions', []))
    st.metric("Saved Conversations", session_count)

# Navigation
st.markdown("---")
create_navigation_buttons(
    back_page="pages/3_▶️_Run_Analysis.py",
    next_page="pages/5_📊_Results.py"
)
