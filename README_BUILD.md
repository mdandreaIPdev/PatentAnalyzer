# Building the Portable Distribution

## Quick Build (Just One Command!)

```bash
python build_portable.py
```

That's it! The script automatically:
- Reads your API key from `.env` file
- Copies all application files
- Embeds the API key securely
- Creates launchers
- Generates documentation
- Creates `PatentAnalyzer_Portable.zip`

---

## What You Get

After running the build command, you'll have:

```
dist_portable/
├── PatentAnalyzer/              (Main folder)
│   ├── Patent_Analyzer.bat      ← One-click launcher
│   ├── USER_GUIDE.txt           ← User documentation
│   └── app/                     ← Your app with embedded API key
└── PatentAnalyzer_Portable.zip  ← Send this to coworkers!
```

---

## Testing Before Distribution

1. Navigate to `dist_portable/PatentAnalyzer/`
2. Double-click `Patent_Analyzer.bat`
3. App opens in browser automatically
4. Test uploading files and running analysis

---

## Sharing with Coworkers

**Send them:** `dist_portable/PatentAnalyzer_Portable.zip`

**Tell them:**
1. Extract the ZIP
2. Double-click `Patent_Analyzer.bat`
3. Done!

First launch takes 2-5 minutes (auto-installs packages). After that, it's instant.

---

## Requirements

**For you (building):**
- Python 3.11+
- `.env` file with `OPENAI_API_KEY=sk-...`

**For coworkers (using):**
- Windows 10+
- Python 3.11+ (with "Add to PATH" checked)
- Internet connection

---

## Optional: Use a Different API Key

If you want to use a different API key than what's in `.env`:

```bash
python build_portable.py --api-key sk-different-key-here
```

---

## Files Created

| File | Description |
|------|-------------|
| `Patent_Analyzer.bat` | One-click launcher (handles everything automatically) |
| `USER_GUIDE.txt` | End-user documentation |
| `README.txt` | Quick reference for distribution |
| `app/` | Full application with embedded API key |
| `.setup_complete` | Created on first run (marker file) |

---

## How the Distribution Works

**First Launch:**
- User double-clicks `Patent_Analyzer.bat`
- Script checks for Python
- Auto-installs required packages (2-5 min)
- Creates `.setup_complete` marker file
- Opens browser to app

**Subsequent Launches:**
- Sees `.setup_complete` file
- Skips installation
- Opens immediately
- Browser auto-opens

**API Key:**
- Embedded in `app/api_key_manager.py` (base64 encoded)
- Automatically loaded at startup
- Users never see or manage it

---

## Troubleshooting

**Build fails with "No API key found"**
- Check that `.env` file exists in project root
- Check that it contains `OPENAI_API_KEY=sk-...`
- Or provide key manually: `--api-key sk-xxx`

**Want to rebuild?**
- Just run `python build_portable.py` again
- Old build is automatically cleaned and replaced

**Need to reset coworker's installation?**
- Tell them to delete `.setup_complete` file
- Run `Patent_Analyzer.bat` again

---

## Security Note

⚠️ The API key is base64-encoded in the distribution (not encrypted)
⚠️ Only share with trusted team members
⚠️ Monitor usage in your OpenAI dashboard
⚠️ Consider creating a dedicated API key for this distribution

---

## Full Documentation

- **`QUICK_START.md`** - One-page quick reference
- **`BUILD_AND_DISTRIBUTE.md`** - Comprehensive guide
- **`USER_GUIDE.txt`** (in build) - For end users

---

**Ready to build?**

```bash
python build_portable.py
```

Then share `dist_portable/PatentAnalyzer_Portable.zip` with your team!
