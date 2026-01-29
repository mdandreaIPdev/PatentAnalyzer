"""
Patent Analyzer - Flet Desktop App
Fast, modern, responsive UI for patent analysis with Themis integration.
"""

import flet as ft
from flet import Icons
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.themis_importer import ThemisImporter
from app.themis_embedder import ThemisEmbedder
from app.db_cache import get_themis_db, clear_db_cache
from app.themis_chatbot import ThemisChatbot
from datetime import datetime


class PatentAnalyzerApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Patent Analyzer"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.padding = 0

        # App state (replaces Streamlit session_state)
        self.state = {
            'themis_db_path': None,
            'themis_metadata': None,
            'faiss_index': None,
            'faiss_metadata': None,
            'chatbot': None,
            'chat_sessions': [],
            'current_session': None,
            'analysis_complete': False,
            'similarity_threshold': 0.40,
            'top_k': 100,
            'batch_size': 128,
            'chatbot_temperature': 0.7,
            'chatbot_reasoning': 'medium',
            'chatbot_verbosity': 'medium',
        }

        # Build UI
        self.build_ui()

    def build_ui(self):
        """Build the main application UI"""

        # App bar
        self.page.appbar = ft.AppBar(
            title=ft.Text("🔬 Patent Analyzer", size=20, weight=ft.FontWeight.BOLD),
            center_title=False,
            bgcolor="blue700",
        )

        # Navigation rail (left sidebar)
        self.nav_rail = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=100,
            min_extended_width=200,
            group_alignment=-0.9,
            destinations=[
                ft.NavigationRailDestination(
                    icon=Icons.UPLOAD_FILE,
                    selected_icon=Icons.UPLOAD_FILE,
                    label="Upload"
                ),
                ft.NavigationRailDestination(
                    icon=Icons.SETTINGS,
                    selected_icon=Icons.SETTINGS,
                    label="Configure"
                ),
                ft.NavigationRailDestination(
                    icon=Icons.PLAY_ARROW,
                    selected_icon=Icons.PLAY_ARROW,
                    label="Analysis"
                ),
                ft.NavigationRailDestination(
                    icon=Icons.CHAT,
                    selected_icon=Icons.CHAT,
                    label="Chat",
                    disabled=not self.state['analysis_complete']
                ),
                ft.NavigationRailDestination(
                    icon=Icons.TABLE_CHART,
                    selected_icon=Icons.TABLE_CHART,
                    label="Results"
                ),
                ft.NavigationRailDestination(
                    icon=Icons.SAVE,
                    selected_icon=Icons.SAVE,
                    label="Projects"
                ),
            ],
            on_change=self.nav_changed,
        )

        # Content area (changes based on navigation)
        self.content = ft.Container(
            content=self.build_upload_view(),
            expand=True,
            padding=20,
        )

        # Layout
        self.page.add(
            ft.Row(
                [
                    self.nav_rail,
                    ft.VerticalDivider(width=1),
                    self.content,
                ],
                expand=True,
            )
        )

    def nav_changed(self, e):
        """Handle navigation changes"""
        index = e.control.selected_index

        if index == 0:
            self.content.content = self.build_upload_view()
        elif index == 1:
            self.content.content = self.build_config_view()
        elif index == 2:
            self.content.content = self.build_analysis_view()
        elif index == 3:
            self.content.content = self.build_chat_view()
        elif index == 4:
            self.content.content = self.build_results_view()
        elif index == 5:
            self.content.content = self.build_projects_view()

        self.page.update()

    def build_upload_view(self):
        """Upload database screen"""

        self.upload_status = ft.Text("", size=14)
        self.upload_info = ft.Column(visible=False)

        def pick_file(e):
            # Use native file dialog
            from tkinter import filedialog
            import tkinter as tk

            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)

            filepath = filedialog.askopenfilename(
                title="Select Themis Database",
                filetypes=[("Database files", "*.db"), ("All files", "*.*")]
            )

            root.destroy()

            if not filepath:
                return

            # Validate
            self.upload_status.value = "Validating database..."
            self.upload_status.color = ft.Colors.BLUE
            self.page.update()

            is_valid, error = ThemisImporter.validate_themis_db(filepath)

            if is_valid:
                info = ThemisImporter.get_db_info(filepath)

                # Store in state
                self.state['themis_db_path'] = filepath
                self.state['themis_metadata'] = info
                self.state['themis_optimized'] = info.get('has_optimization', False)

                # Update UI
                self.upload_status.value = f"✓ Loaded: {Path(filepath).name}"
                self.upload_status.color = "green"

                # Show info
                self.upload_info.controls = [
                    ft.Divider(),
                    ft.Row([
                        ft.Container(
                            content=ft.Column([
                                ft.Text("Total Patents", size=12, color="grey700"),
                                ft.Text(f"{info['total_patents']:,}", size=24, weight=ft.FontWeight.BOLD),
                            ]),
                            bgcolor="blue50",
                            padding=15,
                            border_radius=10,
                            expand=True,
                        ),
                        ft.Container(
                            content=ft.Column([
                                ft.Text("Analyzed", size=12, color="grey700"),
                                ft.Text(f"{info['analyzed_patents']:,}", size=24, weight=ft.FontWeight.BOLD),
                            ]),
                            bgcolor="green50",
                            padding=15,
                            border_radius=10,
                            expand=True,
                        ),
                        ft.Container(
                            content=ft.Column([
                                ft.Text("Buckets", size=12, color="grey700"),
                                ft.Text(f"{info['bucket_count']}", size=24, weight=ft.FontWeight.BOLD),
                            ]),
                            bgcolor="orange50",
                            padding=15,
                            border_radius=10,
                            expand=True,
                        ),
                    ]),
                    ft.Container(height=20),
                    ft.ElevatedButton(
                        "Run Analysis Now →",
                        icon=Icons.PLAY_ARROW,
                        on_click=lambda _: self.go_to_analysis(),
                        style=ft.ButtonStyle(
                            color="white",
                            bgcolor="blue700",
                        ),
                    ),
                ]
                self.upload_info.visible = True

            else:
                self.upload_status.value = f"✗ Error: {error}"
                self.upload_status.color = "red"
                self.upload_info.visible = False

            self.page.update()

        return ft.Column(
            [
                ft.Text("Upload Themis Database", size=28, weight=ft.FontWeight.BOLD),
                ft.Divider(),
                ft.Container(height=20),
                ft.Text(
                    "Upload your .db file generated by Themis landscape analysis.",
                    size=16,
                    color=ft.Colors.GREY_700,
                ),
                ft.Container(height=30),
                ft.ElevatedButton(
                    "Choose Database File (.db)",
                    icon=Icons.UPLOAD_FILE,
                    on_click=pick_file,
                    style=ft.ButtonStyle(
                        padding=20,
                    ),
                ),
                ft.Container(height=20),
                self.upload_status,
                self.upload_info,
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def build_config_view(self):
        """Configuration screen"""

        threshold_value = ft.Text(f"{self.state['similarity_threshold']:.2f}")
        top_k_value = ft.Text(f"{self.state['top_k']}")
        batch_value = ft.Text(f"{self.state['batch_size']}")

        def threshold_changed(e):
            self.state['similarity_threshold'] = e.control.value
            threshold_value.value = f"{e.control.value:.2f}"
            self.page.update()

        def top_k_changed(e):
            self.state['top_k'] = int(e.control.value)
            top_k_value.value = f"{int(e.control.value)}"
            self.page.update()

        def batch_changed(e):
            self.state['batch_size'] = int(e.control.value)
            batch_value.value = f"{int(e.control.value)}"
            self.page.update()

        return ft.Column(
            [
                ft.Text("Configuration", size=28, weight=ft.FontWeight.BOLD),
                ft.Divider(),
                ft.Container(height=20),

                # Similarity threshold
                ft.Text("Similarity Threshold", size=16, weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.Slider(
                        min=0.1,
                        max=0.9,
                        value=self.state['similarity_threshold'],
                        on_change=threshold_changed,
                        expand=True,
                    ),
                    threshold_value,
                ]),

                ft.Container(height=20),

                # Top K
                ft.Text("Top Results (K)", size=16, weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.Slider(
                        min=10,
                        max=500,
                        value=self.state['top_k'],
                        on_change=top_k_changed,
                        expand=True,
                    ),
                    top_k_value,
                ]),

                ft.Container(height=20),

                # Batch size
                ft.Text("Embedding Batch Size", size=16, weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.Slider(
                        min=32,
                        max=256,
                        divisions=7,
                        value=self.state['batch_size'],
                        on_change=batch_changed,
                        expand=True,
                    ),
                    batch_value,
                ]),
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def build_analysis_view(self):
        """Analysis execution screen"""

        if not self.state.get('themis_db_path'):
            return ft.Column([
                ft.Text("Analysis", size=28, weight=ft.FontWeight.BOLD),
                ft.Divider(),
                ft.Container(height=20),
                ft.Text("⚠️ Please upload a database first", color=ft.Colors.ORANGE_700, size=16),
                ft.ElevatedButton(
                    "Go to Upload",
                    icon=Icons.UPLOAD_FILE,
                    on_click=lambda _: self.go_to_upload(),
                ),
            ])

        self.progress_bar = ft.ProgressBar(width=400, value=0)
        self.progress_text = ft.Text("Ready to start", size=14)
        self.analysis_btn = ft.ElevatedButton(
            "START ANALYSIS",
            icon=Icons.PLAY_ARROW,
            on_click=self.run_analysis,
            style=ft.ButtonStyle(
                color=ft.Colors.WHITE,
                bgcolor=ft.Colors.GREEN_700,
                padding=20,
            ),
        )

        metadata = self.state.get('themis_metadata', {})

        return ft.Column(
            [
                ft.Text("Run Analysis", size=28, weight=ft.FontWeight.BOLD),
                ft.Divider(),
                ft.Container(height=20),

                ft.Row([
                    ft.Container(
                        content=ft.Column([
                            ft.Text("Patents", size=12),
                            ft.Text(f"{metadata.get('analyzed_patents', 0):,}", size=20, weight=ft.FontWeight.BOLD),
                        ]),
                        bgcolor=ft.Colors.BLUE_50,
                        padding=15,
                        border_radius=10,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Column([
                            ft.Text("Buckets", size=12),
                            ft.Text(f"{metadata.get('bucket_count', 0)}", size=20, weight=ft.FontWeight.BOLD),
                        ]),
                        bgcolor=ft.Colors.GREEN_50,
                        padding=15,
                        border_radius=10,
                        expand=True,
                    ),
                ]),

                ft.Container(height=30),
                self.analysis_btn,
                ft.Container(height=20),
                self.progress_text,
                self.progress_bar,
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def run_analysis(self, e):
        """Execute the analysis using Flet's run_thread for proper UI updates"""

        self.analysis_btn.disabled = True
        self.page.update()

        def do_analysis():
            try:
                def update_progress(msg, pct):
                    self.progress_text.value = msg
                    self.progress_bar.value = pct
                    self.page.update()

                update_progress("Connecting to database...", 0.02)

                # Get cached DB connection
                db = get_themis_db(self.state['themis_db_path'])

                # Optimize if needed
                if not db.is_optimized():
                    update_progress("Optimizing database...", 0.05)
                    importer = ThemisImporter(self.state['themis_db_path'])

                    def opt_progress(msg, pct):
                        update_progress(msg, 0.05 + (pct * 0.15))

                    importer.optimize(progress_callback=opt_progress)
                    clear_db_cache()
                    db = get_themis_db(self.state['themis_db_path'])

                # Embed patents
                update_progress("Embedding patents...", 0.25)
                embedder = ThemisEmbedder(db)

                def embed_progress(msg, pct):
                    update_progress(msg, 0.25 + (pct * 0.70))

                chunk_df, faiss_index, metadata = embedder.embed_patents(
                    batch_size=self.state['batch_size'],
                    progress_callback=embed_progress
                )

                # Store results
                self.state['faiss_index'] = faiss_index
                self.state['faiss_metadata'] = metadata
                self.state['analysis_complete'] = True

                # Enable chat in navigation
                self.nav_rail.destinations[3].disabled = False

                update_progress("✓ Analysis complete!", 1.0)
                self.analysis_btn.text = "Analysis Complete!"
                self.analysis_btn.icon = Icons.CHECK_CIRCLE
                self.page.update()

            except Exception as ex:
                self.progress_text.value = f"✗ Error: {str(ex)}"
                self.progress_text.color = ft.Colors.RED
                self.analysis_btn.disabled = False
                self.page.update()

        # Use Flet's run_thread which properly handles UI updates from background threads
        self.page.run_thread(do_analysis)

    def build_chat_view(self):
        """Chat interface"""

        if not self.state['analysis_complete']:
            return ft.Column([
                ft.Text("Chat", size=28, weight=ft.FontWeight.BOLD),
                ft.Divider(),
                ft.Container(height=20),
                ft.Text("⚠️ Please run analysis first", color=ft.Colors.ORANGE_700, size=16),
            ])

        # Initialize chatbot if needed
        if not self.state.get('chatbot'):
            themis_db = get_themis_db(self.state['themis_db_path'])
            self.state['chatbot'] = ThemisChatbot(
                faiss_index=self.state['faiss_index'],
                faiss_metadata=self.state['faiss_metadata'],
                themis_db=themis_db,
                model='gpt-5.2',
                temperature=self.state.get('chatbot_temperature', 0.7),
                reasoning_effort=self.state.get('chatbot_reasoning', 'medium'),
                verbosity=self.state.get('chatbot_verbosity', 'medium'),
            )

            # Store debug info about loaded instructions
            if hasattr(self.state['chatbot'], '_instructions_debug'):
                self.state['chatbot_debug'] = self.state['chatbot']._instructions_debug
            else:
                self.state['chatbot_debug'] = {
                    'bucket_count': 'Unknown',
                    'total_chars': len(self.state['chatbot'].instructions)
                }

        # Initialize current session if needed
        if not self.state.get('current_session'):
            self.state['current_session'] = {
                'messages': [],
                'created_at': datetime.now(),
                'title': 'New Conversation',
                'previous_response_id': None,
            }

        self.chat_messages = ft.ListView(
            expand=True,
            spacing=10,
            padding=20,
            auto_scroll=True,
        )

        # Load existing messages
        for msg in self.state['current_session']['messages']:
            self.add_chat_message(msg['role'], msg['content'], update=False)

        self.chat_input = ft.TextField(
            hint_text="Ask a question about your patents...",
            multiline=True,
            min_lines=2,
            max_lines=5,
            expand=True,
        )

        def send_message(e):
            user_msg = self.chat_input.value.strip()
            if not user_msg:
                return

            # Add user message
            self.add_chat_message("user", user_msg)
            self.state['current_session']['messages'].append({
                'role': 'user',
                'content': user_msg
            })

            # Clear input
            self.chat_input.value = ""
            self.page.update()

            # Get AI response in background thread (same pattern as analysis)
            self.get_ai_response_threaded(user_msg)

        send_btn = ft.IconButton(
            icon=Icons.SEND,
            on_click=send_message,
            tooltip="Send",
        )

        # Settings panel
        def update_settings(e=None):
            # Recreate chatbot with new settings
            themis_db = get_themis_db(self.state['themis_db_path'])
            self.state['chatbot'] = ThemisChatbot(
                faiss_index=self.state['faiss_index'],
                faiss_metadata=self.state['faiss_metadata'],
                themis_db=themis_db,
                model='gpt-5.2',
                temperature=self.state.get('chatbot_temperature', 0.7),
                reasoning_effort=self.state.get('chatbot_reasoning', 'medium'),
                verbosity=self.state.get('chatbot_verbosity', 'medium'),
            )
            # Update debug info
            if hasattr(self.state['chatbot'], '_instructions_debug'):
                self.state['chatbot_debug'] = self.state['chatbot']._instructions_debug
            if e:
                self.page.update()

        def on_reasoning_change(e):
            self.state['chatbot_reasoning'] = e.control.value
            update_settings(e)

        def on_verbosity_change(e):
            self.state['chatbot_verbosity'] = e.control.value
            update_settings(e)

        def on_temperature_change(e):
            self.state['chatbot_temperature'] = e.control.value
            update_settings(e)

        # Get debug info about study structure
        debug_info = self.state.get('chatbot_debug', {})
        bucket_count = debug_info.get('bucket_count', 'Unknown')
        buckets_loaded = debug_info.get('buckets_loaded', [])

        settings_panel = ft.ExpansionTile(
            title=ft.Text("Settings"),
            subtitle=ft.Text(f"Reasoning settings | {bucket_count} buckets in study"),
            controls=[
                ft.Container(
                    content=ft.Column([
                        ft.Text("Reasoning Effort", size=14, weight=ft.FontWeight.BOLD),
                        ft.Dropdown(
                            value=self.state.get('chatbot_reasoning', 'medium'),
                            options=[
                                ft.dropdown.Option("none", "None"),
                                ft.dropdown.Option("low", "Low"),
                                ft.dropdown.Option("medium", "Medium"),
                                ft.dropdown.Option("high", "High"),
                            ],
                            on_select=on_reasoning_change,
                        ),
                        ft.Container(height=10),
                        ft.Text("Verbosity", size=14, weight=ft.FontWeight.BOLD),
                        ft.Dropdown(
                            value=self.state.get('chatbot_verbosity', 'medium'),
                            options=[
                                ft.dropdown.Option("low", "Low - Concise responses"),
                                ft.dropdown.Option("medium", "Medium - Balanced detail"),
                                ft.dropdown.Option("high", "High - Comprehensive answers"),
                            ],
                            on_select=on_verbosity_change,
                        ),
                        ft.Container(height=10),
                        ft.Text("Temperature (only for reasoning=none)", size=14, weight=ft.FontWeight.BOLD),
                        ft.Slider(
                            min=0.0,
                            max=1.0,
                            value=self.state.get('chatbot_temperature', 0.7),
                            divisions=10,
                            label="{value}",
                            on_change=on_temperature_change,
                        ),
                        ft.Container(height=10),
                        ft.Divider(),
                        ft.Text("Study Info", size=14, weight=ft.FontWeight.BOLD),
                        ft.Text(f"Buckets available: {bucket_count}", size=12),
                        ft.Text(f"AI can use get_study_info tool to retrieve bucket definitions on-demand", size=10, color=ft.Colors.GREY_700),
                    ]),
                    padding=10,
                )
            ],
        )

        # Conversation management buttons
        def new_conversation(e):
            # Save current session to history if it has messages
            if self.state['current_session']['messages']:
                # Auto-generate title from first user message
                first_user_msg = next(
                    (msg['content'] for msg in self.state['current_session']['messages'] if msg['role'] == 'user'),
                    'Untitled'
                )
                self.state['current_session']['title'] = first_user_msg[:50] + ('...' if len(first_user_msg) > 50 else '')
                self.state['chat_sessions'].append(self.state['current_session'].copy())

            # Reset current session
            self.state['current_session'] = {
                'messages': [],
                'created_at': datetime.now(),
                'title': 'New Conversation',
                'previous_response_id': None,
            }

            # Rebuild chat view
            self.content.content = self.build_chat_view()
            self.page.update()

        def load_session(session_index):
            def _load(e):
                # Save current if it has messages
                if self.state['current_session']['messages']:
                    self.state['chat_sessions'].append(self.state['current_session'].copy())

                # Load selected session
                session = self.state['chat_sessions'].pop(session_index)
                self.state['current_session'] = session

                # Rebuild chat view
                self.content.content = self.build_chat_view()
                self.page.update()
            return _load

        def export_chat(e):
            import json
            from tkinter import filedialog
            import tkinter as tk

            export_data = {
                'title': self.state['current_session']['title'],
                'created_at': self.state['current_session']['created_at'].isoformat(),
                'messages': self.state['current_session']['messages'],
            }

            # Get save location
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)

            filepath = filedialog.asksaveasfilename(
                title="Export Chat History",
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
                initialfile=f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )

            root.destroy()

            if filepath:
                with open(filepath, 'w') as f:
                    json.dump(export_data, f, indent=2)

        # Build conversation history list
        history_items = []
        if self.state.get('chat_sessions'):
            for idx, session in enumerate(reversed(self.state['chat_sessions'])):
                history_items.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Text(session['title'], size=14, weight=ft.FontWeight.BOLD),
                            ft.Text(f"Created: {session['created_at'].strftime('%Y-%m-%d %H:%M')}", size=10),
                            ft.Text(f"Messages: {len(session['messages'])}", size=10),
                            ft.ElevatedButton(
                                "Load",
                                on_click=load_session(len(self.state['chat_sessions']) - 1 - idx),
                            ),
                        ]),
                        bgcolor=ft.Colors.BLUE_50,
                        padding=10,
                        border_radius=5,
                        margin=ft.margin.only(bottom=5),
                    )
                )
        else:
            history_items.append(ft.Text("No previous conversations", size=12, color=ft.Colors.GREY_700))

        conversation_sidebar = ft.Column(
            [
                ft.Text("Conversations", size=16, weight=ft.FontWeight.BOLD),
                ft.ElevatedButton(
                    "🔄 New Conversation",
                    on_click=new_conversation,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
                ),
                ft.Divider(),
                ft.Text("History", size=14, weight=ft.FontWeight.BOLD),
                ft.Column(history_items, scroll=ft.ScrollMode.AUTO, height=300),
                ft.Divider(),
                ft.ElevatedButton(
                    "📥 Export Current Chat",
                    on_click=export_chat,
                    disabled=not bool(self.state['current_session']['messages']),
                ),
            ],
            width=250,
            scroll=ft.ScrollMode.AUTO,
        )

        return ft.Row(
            [
                conversation_sidebar,
                ft.VerticalDivider(width=1),
                ft.Column(
                    [
                        ft.Text("Chat with AI", size=28, weight=ft.FontWeight.BOLD),
                        ft.Divider(),
                        settings_panel,
                        ft.Divider(),
                        self.chat_messages,
                        ft.Divider(),
                        ft.Row(
                            [self.chat_input, send_btn],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    ],
                    expand=True,
                ),
            ],
            expand=True,
        )

    def add_chat_message(self, role, content, update=True):
        """Add a message to chat display"""
        is_user = role == "user"

        message = ft.Container(
            content=ft.Column([
                ft.Text(
                    "You" if is_user else "AI Assistant",
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.BLUE_700 if is_user else ft.Colors.GREEN_700,
                ),
                ft.Text(content, size=14, selectable=True),
            ]),
            bgcolor=ft.Colors.BLUE_50 if is_user else ft.Colors.GREEN_50,
            border_radius=10,
            padding=15,
            margin=ft.margin.only(bottom=10),
        )

        self.chat_messages.controls.append(message)

        if update:
            self.page.update()

    def get_ai_response_threaded(self, user_msg):
        """Get AI response in a background thread using Flet's run_thread for proper UI updates"""
        import traceback
        import sys

        # Show thinking indicator
        thinking_msg = ft.Container(
            content=ft.Row([
                ft.ProgressRing(width=16, height=16, stroke_width=2),
                ft.Text("Thinking...", size=14, italic=True),
            ]),
            bgcolor=ft.Colors.GREEN_50,
            border_radius=10,
            padding=15,
        )
        self.chat_messages.controls.append(thinking_msg)
        self.page.update()

        def do_chat():
            try:
                print(f"DEBUG FLET: Starting chat request", file=sys.stderr)

                # Get conversation history (all messages except the last user message we just added)
                conversation_history = self.state['current_session']['messages'][:-1]
                previous_response_id = self.state['current_session'].get('previous_response_id')

                # Call the chatbot API
                chatbot = self.state['chatbot']
                result = chatbot.chat(
                    user_input=user_msg,
                    conversation_history=conversation_history,
                    previous_response_id=previous_response_id,
                )

                print(f"DEBUG FLET: Got result, response length: {len(result.get('response', ''))}", file=sys.stderr)

                # Remove thinking indicator
                if thinking_msg in self.chat_messages.controls:
                    self.chat_messages.controls.remove(thinking_msg)

                # Add actual response
                response_text = result.get('response', '')
                tool_calls = result.get('tool_calls', [])

                if not response_text and tool_calls:
                    # Model used tools but didn't provide text - summarize what happened
                    tool_names = [tc.get('name', 'unknown') for tc in tool_calls]
                    response_text = f"I processed your request using these tools: {', '.join(tool_names)}. However, I didn't generate a text response. Please try rephrasing your question."

                if not response_text:
                    response_text = "(No response received from API)"

                self.add_chat_message("assistant", response_text, update=False)
                self.state['current_session']['messages'].append({
                    'role': 'assistant',
                    'content': response_text
                })

                # Store response ID for next message
                self.state['current_session']['previous_response_id'] = result.get('response_id')

                # Force UI update - this works because we're using page.run_thread
                print(f"DEBUG FLET: Updating UI", file=sys.stderr)
                self.page.update()

            except Exception as e:
                print(f"DEBUG FLET: Error: {str(e)}", file=sys.stderr)
                traceback.print_exc(file=sys.stderr)

                # Remove thinking indicator if it exists
                if thinking_msg in self.chat_messages.controls:
                    self.chat_messages.controls.remove(thinking_msg)

                error_msg = ft.Container(
                    content=ft.Column([
                        ft.Text(f"Error: {str(e)}", color=ft.Colors.RED, weight=ft.FontWeight.BOLD),
                        ft.Text(traceback.format_exc(), size=10, color=ft.Colors.RED_700),
                    ]),
                    bgcolor=ft.Colors.RED_50,
                    border_radius=10,
                    padding=15,
                )
                self.chat_messages.controls.append(error_msg)
                self.page.update()

        # Use Flet's run_thread which properly handles UI updates from background threads
        self.page.run_thread(do_chat)

    def build_results_view(self):
        """Results display (placeholder)"""
        return ft.Column([
            ft.Text("Results", size=28, weight=ft.FontWeight.BOLD),
            ft.Divider(),
            ft.Container(height=20),
            ft.Text("Results view - Coming soon", size=16),
        ])

    def build_projects_view(self):
        """Projects save/load"""

        from app.project_manager import ProjectManager
        from datetime import datetime

        self.save_status = ft.Text("", size=14)
        self.project_name_field = ft.TextField(
            label="Project Name",
            value="Patent Analysis",
            width=400,
        )

        def save_project(e):
            from tkinter import filedialog
            import tkinter as tk

            # Get save location
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)

            downloads = Path.home() / "Downloads"
            default_name = f"{self.project_name_field.value.replace(' ', '_')}.patentproj"

            filepath = filedialog.asksaveasfilename(
                title="Save Project",
                initialdir=str(downloads),
                initialfile=default_name,
                defaultextension=".patentproj",
                filetypes=[("Patent Project", "*.patentproj"), ("All files", "*.*")]
            )

            root.destroy()

            if not filepath:
                return

            self.save_status.value = "Saving..."
            self.save_status.color = "blue"
            self.page.update()

            try:
                # Prepare data
                chat_sessions = self.state.get('chat_sessions') or []
                current_session = self.state.get('current_session') or {
                    'messages': [],
                    'response_ids': [],
                    'tool_calls': [],
                    'created_at': datetime.now(),
                    'title': 'New Conversation'
                }
                themis_metadata = self.state.get('themis_metadata') or {}

                settings = {
                    'similarity_threshold': self.state['similarity_threshold'],
                    'top_k': self.state['top_k'],
                    'batch_size': self.state['batch_size'],
                    'chatbot_temperature': self.state['chatbot_temperature'],
                    'chatbot_reasoning': self.state['chatbot_reasoning'],
                    'chatbot_verbosity': self.state['chatbot_verbosity'],
                }

                # Save
                ProjectManager.save_themis_project(
                    project_path=Path(filepath),
                    themis_db_path=self.state['themis_db_path'],
                    faiss_index=self.state['faiss_index'],
                    faiss_metadata=self.state.get('faiss_metadata', []),
                    chat_sessions=chat_sessions,
                    current_session=current_session,
                    settings=settings,
                    project_name=self.project_name_field.value,
                    themis_metadata=themis_metadata
                )

                self.save_status.value = f"✓ Saved: {Path(filepath).name}"
                self.save_status.color = "green"

            except Exception as ex:
                self.save_status.value = f"✗ Error: {str(ex)}"
                self.save_status.color = "red"

            self.page.update()

        def load_project(e):
            from tkinter import filedialog
            import tkinter as tk
            from app.db_cache import get_themis_db, clear_db_cache

            # Get file to load
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)

            filepath = filedialog.askopenfilename(
                title="Load Project",
                filetypes=[("Patent Project", "*.patentproj"), ("All files", "*.*")]
            )

            root.destroy()

            if not filepath:
                return

            self.save_status.value = "Loading..."
            self.save_status.color = "blue"
            self.page.update()

            try:
                project_data = ProjectManager.load_themis_project(Path(filepath))

                # Clear cache
                clear_db_cache()

                # Update state
                self.state['themis_db_path'] = project_data['themis_db_path']
                self.state['faiss_index'] = project_data['faiss_index']
                self.state['faiss_metadata'] = project_data['faiss_metadata']
                self.state['chat_sessions'] = project_data['chat_sessions']
                self.state['current_session'] = project_data['current_session']
                self.state['analysis_complete'] = True

                # Get metadata
                themis_db = get_themis_db(project_data['themis_db_path'])
                self.state['themis_metadata'] = themis_db.get_metadata()

                # Load settings
                settings = project_data['settings']
                self.state['similarity_threshold'] = settings.get('similarity_threshold', 0.40)
                self.state['top_k'] = settings.get('top_k', 100)
                self.state['batch_size'] = settings.get('batch_size', 128)
                self.state['chatbot_temperature'] = settings.get('chatbot_temperature', 0.7)
                self.state['chatbot_reasoning'] = settings.get('chatbot_reasoning', 'medium')
                self.state['chatbot_verbosity'] = settings.get('chatbot_verbosity', 'medium')

                # Enable chat
                self.nav_rail.destinations[3].disabled = False
                self.state['chatbot'] = None  # Will reinitialize on chat page

                self.save_status.value = f"✓ Loaded: {Path(filepath).name}"
                self.save_status.color = "green"

                self.page.update()

            except Exception as ex:
                self.save_status.value = f"✗ Error: {str(ex)}"
                self.save_status.color = "red"
                self.page.update()

        # Check if we have data to save
        can_save = (
            self.state.get('themis_db_path') is not None and
            self.state.get('faiss_index') is not None
        )

        return ft.Column([
            ft.Text("Projects", size=28, weight=ft.FontWeight.BOLD),
            ft.Divider(),
            ft.Container(height=20),

            ft.Text("Save Project", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(height=10),
            self.project_name_field,
            ft.Container(height=10),
            ft.ElevatedButton(
                "💾 Save Project",
                on_click=save_project,
                disabled=not can_save,
                style=ft.ButtonStyle(
                    color="white",
                    bgcolor="green700" if can_save else "grey",
                ),
            ),

            ft.Container(height=30),
            ft.Divider(),
            ft.Container(height=20),

            ft.Text("Load Project", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(height=10),
            ft.ElevatedButton(
                "📂 Load Project",
                on_click=load_project,
                style=ft.ButtonStyle(
                    color="white",
                    bgcolor="blue700",
                ),
            ),

            ft.Container(height=20),
            self.save_status,

        ], scroll=ft.ScrollMode.AUTO, expand=True)

    def go_to_upload(self):
        """Navigate to upload"""
        self.nav_rail.selected_index = 0
        self.nav_changed(type('', (), {'control': self.nav_rail})())

    def go_to_analysis(self):
        """Navigate to analysis"""
        self.nav_rail.selected_index = 2
        self.nav_changed(type('', (), {'control': self.nav_rail})())


def main(page: ft.Page):
    PatentAnalyzerApp(page)


if __name__ == "__main__":
    # Desktop app
    ft.app(target=main)
