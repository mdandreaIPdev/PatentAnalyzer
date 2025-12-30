# Save Function Fix

## Problem
Save function crashed with:
```
NoneType object has no attribute get
Traceback: line 118 (save_themis_project call)
           line 214 (total_messages calculation)
```

## Root Cause
The code tried to call `.get()` on `chat_sessions` and `current_session` when they were `None`.

## Fixes Applied

### 1. Fixed `project_manager.py` line 214
Added proper None checking for chat sessions:

```python
# BEFORE (crashed):
'total_messages': sum(len(s.get('messages', [])) for s in chat_sessions) + len(current_session.get('messages', []))

# AFTER (safe):
'total_messages': (sum(len(s.get('messages', [])) for s in chat_sessions if s) if chat_sessions else 0) + (len(current_session.get('messages', [])) if current_session else 0)
```

### 2. Added directory creation check in `6_💾_Projects.py`
Ensures the save directory exists before attempting to save:

```python
# Create directory if it doesn't exist
save_dir = Path(save_path).parent
try:
    save_dir.mkdir(parents=True, exist_ok=True)
except Exception as e:
    st.error(f"Cannot create directory: {save_dir}")
    st.info("Try saving to Desktop or Documents instead")
```

### 3. Added proper default values
Ensures None values are replaced with safe defaults:

```python
chat_sessions = st.session_state.get('chat_sessions') or []
current_session = st.session_state.get('current_session') or {...}
themis_metadata = st.session_state.get('themis_metadata') or {}
```

## Test Now

**Rebuild and test:**
```bash
python build_simple.py
```

Then try saving a project. It should now:
✓ Work even with no chat history
✓ Create the save directory if needed
✓ Give helpful error if directory can't be created
✓ Save to Downloads folder by default

If it still fails, you'll get a much better error message!
