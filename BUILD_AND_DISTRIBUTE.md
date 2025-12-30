# Building and Distributing the Patent Analysis Application

This guide explains how to create a portable distribution of the Patent Analysis Application that your coworkers can download and run without managing API keys or Python installations.

## Table of Contents
1. [Quick Start](#quick-start)
2. [What Gets Created](#what-gets-created)
3. [Detailed Build Process](#detailed-build-process)
4. [Distributing to Coworkers](#distributing-to-coworkers)
5. [Security Considerations](#security-considerations)
6. [Troubleshooting](#troubleshooting)

---

## Quick Start

### Prerequisites
- Python 3.11 or later installed on your machine
- Your OpenAI API key

### Build Command

```bash
python build_portable.py --api-key sk-your-actual-api-key-here
```

That's it! This creates a `dist_portable` folder with everything needed.

---

## What Gets Created

After running the build script, you'll have:

```
dist_portable/
├── PatentAnalyzer/
│   ├── Launch_Patent_Analyzer.bat       ← Main launcher (users double-click this)
│   ├── SETUP_FIRST_TIME.bat             ← First-time setup script
│   ├── USER_GUIDE.txt                   ← User documentation
│   ├── requirements.txt                  ← Python dependencies
│   └── app/                             ← Application code (with embedded API key)
│       ├── main.py
│       ├── api_key_manager.py          ← Contains encoded API key
│       ├── pages/
│       └── ...
├── README.txt                           ← Distribution instructions
└── PatentAnalyzer_Portable.zip         ← Distributable ZIP file
```

---

## Detailed Build Process

### Step 1: Prepare Your Environment

Make sure you're in the project root directory:

```bash
cd "C:\Users\someb\OneDrive\Desktop\Dev\Distributed HVAC"
```

### Step 2: Run the Build Script

Replace `sk-...` with your actual OpenAI API key:

```bash
python build_portable.py --api-key sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**Optional parameters:**
- `--output` - Change output directory (default: `dist_portable`)
  ```bash
  python build_portable.py --api-key sk-... --output my_custom_dist
  ```

### Step 3: Test the Build

Before distributing, test it yourself:

1. Navigate to the build folder:
   ```bash
   cd dist_portable\PatentAnalyzer
   ```

2. Run the setup (first time only):
   ```
   Double-click: SETUP_FIRST_TIME.bat
   ```

3. Launch the app:
   ```
   Double-click: Launch_Patent_Analyzer.bat
   ```

4. Verify:
   - App opens in browser
   - Can upload files
   - Can run analysis
   - Can save/load projects

---

## Distributing to Coworkers

### Option 1: Share the ZIP File (Recommended)

1. Locate the ZIP file:
   ```
   dist_portable/PatentAnalyzer_Portable.zip
   ```

2. Share via:
   - Email (if size permits, ~50-100MB)
   - Shared network drive
   - Cloud storage (Dropbox, Google Drive, OneDrive)
   - Internal file server

3. Provide instructions:
   ```
   1. Extract PatentAnalyzer_Portable.zip
   2. Open the extracted folder
   3. Run SETUP_FIRST_TIME.bat (first time only)
   4. Run Launch_Patent_Analyzer.bat to use the app
   5. Read USER_GUIDE.txt for detailed help
   ```

### Option 2: Share the Folder Directly

1. Copy the entire `PatentAnalyzer` folder to:
   - Shared network drive
   - Cloud storage
   - USB drive

2. Coworkers copy it to their local machine

3. They run `SETUP_FIRST_TIME.bat` then `Launch_Patent_Analyzer.bat`

---

## How It Works

### For You (Building):
1. Run `build_portable.py` with your API key
2. Script copies app files
3. Script **encodes and embeds** your API key into `api_key_manager.py`
4. Creates launcher scripts
5. Packages everything into a ZIP

### For Coworkers (Using):
1. Extract the ZIP file
2. Run `SETUP_FIRST_TIME.bat`:
   - Checks if Python is installed
   - Installs required packages (pandas, openai, streamlit, etc.)
   - Only needed once
3. Run `Launch_Patent_Analyzer.bat`:
   - Starts Streamlit server
   - Opens app in browser
   - API key is automatically loaded from embedded config

### API Key Security:
- API key is **base64 encoded** (not encrypted)
- Embedded in the source code
- **Not plaintext** but can be decoded if someone examines the code
- Set `OPENAI_API_KEY` environment variable to override if needed

---

## Security Considerations

### ⚠️ Important Security Notes

1. **API Key Distribution**
   - Your API key is embedded in the distribution
   - Anyone with access to the files can potentially extract it
   - **Only share with trusted coworkers within your organization**

2. **Access Control**
   - Consider setting up OpenAI API usage limits
   - Monitor API usage in your OpenAI dashboard
   - You can revoke/rotate the key if needed

3. **Alternative: Environment Variable Approach**
   If you want tighter control:
   - Don't use the build script
   - Share the app without embedded key
   - Have each user set their own `OPENAI_API_KEY` environment variable
   - Trade-off: More secure, but requires each user to manage the key

4. **Recommended for Enterprises**
   - Create a dedicated OpenAI API key for this distribution
   - Set spending limits on that key
   - Monitor usage
   - Rotate the key periodically

---

## Troubleshooting

### Build Issues

**Problem:** `ModuleNotFoundError` during build
```
Solution: Install dependencies first:
pip install -r requirements.txt
```

**Problem:** Build script fails to encode API key
```
Solution: Check that your API key:
- Starts with 'sk-'
- Is a valid OpenAI key
- Has no extra spaces or quotes
```

### Distribution Issues

**Problem:** Coworkers get "Python not found" error
```
Solution: They need to install Python 3.11+
- Download from python.org
- MUST check "Add Python to PATH" during installation
- Restart computer after installing
```

**Problem:** Coworkers get "Module not found" errors
```
Solution: Run SETUP_FIRST_TIME.bat again
- This reinstalls all packages
- May need to run as Administrator
```

**Problem:** API errors when running analysis
```
Solution:
1. Check OpenAI API key is valid
2. Check API key has billing enabled
3. Check internet connection
4. Verify API usage limits not exceeded
```

**Problem:** Streamlit won't start
```
Solution:
1. Check port 8501 isn't already in use
2. Run: netstat -ano | findstr 8501
3. Kill any process using that port
4. Or run: streamlit run app/main.py --server.port 8502
```

---

## Updating the Distribution

When you make changes to the app:

1. Test changes locally
2. Rebuild the distribution:
   ```bash
   python build_portable.py --api-key sk-your-key
   ```
3. Distribute the new ZIP file
4. Coworkers can:
   - Extract new version to a different folder, OR
   - Backup their old folder and replace with new version
   - Saved `.patentproj` files remain compatible

---

## File Size Considerations

The ZIP file will be approximately:
- **50-100 MB** for the app code and requirements.txt
- Users will download **~500-800 MB** of Python packages when they run `SETUP_FIRST_TIME.bat`

To reduce download size for coworkers:
- Consider sharing the app on a local network drive
- First-time setup will still download packages from PyPI

---

## Advanced: Custom Configurations

### Change Default Settings

Edit `app/app_state.py` before building to change defaults:
```python
# Default similarity threshold
'similarity_threshold': 0.40,  # Change this

# Default top K matches
'top_k': 100,  # Change this
```

### Add Custom Branding

Edit `app/main.py` before building:
```python
st.title("🔬 Patent Analysis Application")  # Change title
st.caption("Patent Analysis Application v1.0 | Powered by OpenAI")  # Change footer
```

---

## Summary

**To Build:**
```bash
python build_portable.py --api-key sk-your-openai-key
```

**To Distribute:**
```
Share: dist_portable/PatentAnalyzer_Portable.zip
```

**For Coworkers:**
```
1. Extract ZIP
2. Run SETUP_FIRST_TIME.bat (once)
3. Run Launch_Patent_Analyzer.bat (every time)
```

**Security:**
- API key is embedded (base64 encoded)
- Only share with trusted team members
- Monitor API usage
- Consider dedicated API key for distribution

---

## Questions?

If you encounter issues not covered here:
1. Check the error message carefully
2. Verify Python installation (python --version)
3. Check internet connection
4. Review OpenAI API dashboard for usage/errors
5. Test with a fresh extraction of the ZIP file

For development questions, refer to the main README.md and TECHNICAL_SPECIFICATION.md files.
