#!/usr/bin/env python3
"""
Simplified Patent Analysis Application Build Script
Uses PyInstaller's standard approach without complex bundling.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def get_api_key():
    """Get API key from .env file"""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        return os.getenv("OPENAI_API_KEY")
    except ImportError:
        print("Installing python-dotenv...")
        subprocess.run([sys.executable, "-m", "pip", "install", "python-dotenv"], check=True)
        from dotenv import load_dotenv
        load_dotenv()
        return os.getenv("OPENAI_API_KEY")

def create_simple_launcher(api_key):
    """Create a simple launcher that just runs Streamlit on dashboard.py"""

    import base64
    encoded_key = base64.b64encode(api_key.encode('utf-8')).decode('utf-8')

    launcher = f'''import streamlit.web.cli as stcli
import sys
import os
import tempfile
import atexit
import base64

# Set API key
os.environ["OPENAI_API_KEY"] = base64.b64decode("{encoded_key}").decode('utf-8')

# Configure SSL certificates for frozen app
if getattr(sys, 'frozen', False):
    # Running in PyInstaller bundle
    import certifi
    os.environ['SSL_CERT_FILE'] = certifi.where()
    os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()
    # Also set for httpx (used by OpenAI SDK)
    os.environ['HTTPX_CA_BUNDLE'] = certifi.where()

# Mock pandas._numba to avoid import errors
import types
pandas_numba_mock = types.ModuleType('pandas.core._numba')
pandas_numba_mock.__path__ = []
sys.modules['pandas.core._numba'] = pandas_numba_mock

pandas_numba_executor = types.ModuleType('pandas.core._numba.executor')
pandas_numba_executor.generate_apply_looper = lambda *args, **kwargs: None
sys.modules['pandas.core._numba.executor'] = pandas_numba_executor

pandas_numba_extensions = types.ModuleType('pandas.core._numba.extensions')
sys.modules['pandas.core._numba.extensions'] = pandas_numba_extensions

pandas_numba_kernels = types.ModuleType('pandas.core._numba.kernels')
pandas_numba_kernels.__path__ = []
sys.modules['pandas.core._numba.kernels'] = pandas_numba_kernels

def cleanup_temp_dir(temp_dir):
    """Clean up temporary directory on exit"""
    try:
        if os.path.exists(temp_dir):
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
    except:
        pass

if __name__ == "__main__":
    try:
        print("DEBUG: Starting Patent Analysis Application...")

        # Get the directory where the executable is located
        if getattr(sys, 'frozen', False):
            if hasattr(sys, '_MEIPASS'):
                bundle_dir = sys._MEIPASS
            else:
                bundle_dir = os.path.dirname(sys.executable)
            app_path = os.path.join(bundle_dir, "app", "main.py")
        else:
            app_path = "app/main.py"

        # Verify the app file exists
        if not os.path.exists(app_path):
            print(f"ERROR: Cannot find {{app_path}}")
            input("Press Enter to exit...")
            sys.exit(1)

        # Create a temporary directory for Streamlit files
        temp_dir = tempfile.mkdtemp(prefix="patent_analyzer_")
        atexit.register(cleanup_temp_dir, temp_dir)

        # Create .streamlit config directory
        streamlit_dir = os.path.join(temp_dir, ".streamlit")
        os.makedirs(streamlit_dir, exist_ok=True)

        # Create Streamlit config
        config_content = """[global]
developmentMode = false

[server]
port = 8501
enableCORS = false
enableXsrfProtection = false
headless = false
maxUploadSize = 2000
enableStaticServing = false

[browser]
gatherUsageStats = false
serverAddress = "localhost"
serverPort = 8501

[logger]
level = "error"
"""

        with open(os.path.join(streamlit_dir, "config.toml"), "w") as f:
            f.write(config_content)

        # Change to temp directory
        os.chdir(temp_dir)

        # Set up Streamlit arguments
        sys.argv = [
            "streamlit",
            "run",
            app_path,
            "--server.port=8501",
            "--server.headless=false",
            "--browser.gatherUsageStats=false",
            "--server.enableCORS=false",
            "--server.enableXsrfProtection=false"
        ]

        print("\\n" + "="*60)
        print("Starting Patent Analysis Application...")
        print("Opening in your browser at http://localhost:8501")
        print("Press Ctrl+C to stop")
        print("="*60 + "\\n")

        # Start Streamlit
        sys.exit(stcli.main())

    except KeyboardInterrupt:
        print("\\nApplication stopped.")
        sys.exit(0)
    except Exception as e:
        print(f"ERROR: {{str(e)}}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")
        sys.exit(1)
'''

    with open("simple_launcher.py", "w", encoding="utf-8") as f:
        f.write(launcher)

    return "simple_launcher.py"

def build_executable():
    """Build the executable using PyInstaller with standard approach"""

    print("Building executable with simplified approach...")

    # Install PyInstaller
    try:
        import PyInstaller
    except ImportError:
        print("Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

    # Clean up old builds
    for path in [Path("dist"), Path("build")]:
        if path.exists():
            try:
                shutil.rmtree(path)
            except:
                pass

    # Build command - simpler approach
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--name", "PatentAnalyzer",
        "--console",
        "--noconfirm",
        "--clean",
        "--log-level", "WARN",
        # Add the entire app directory
        "--add-data=app;app",
        # Add SQL scripts directory (required for Themis database optimization)
        "--add-data=sql;sql",
    ]

    # Include runtime data if present
    if Path("matches.parquet").exists():
        cmd.append("--add-data=matches.parquet;.")

    default_csv = Path("data/carrier_distributed_compute.csv")
    if default_csv.exists():
        cmd.append("--add-data=data/carrier_distributed_compute.csv;data")

    # Add essential hidden imports
    hidden_imports = [
        "streamlit",
        "streamlit.web.cli",
        "streamlit.web.server",
        "streamlit.web.bootstrap",
        "pandas",
        "numpy",
        "openai",
        "openai.resources",
        "openai.resources.responses",
        "openai._client",
        "openai._base_client",
        "tiktoken",
        "tiktoken_ext",
        "tiktoken_ext.openai_public",
        "faiss",
        "openpyxl",
        "altair",
        "tornado",
        "pyarrow",
        "click",
        "blinker",
        "httpx",
        "httpcore",
        "anyio",
        "sniffio",
        "certifi",
        "ssl",
        "h11",
        "socksio",
    ]

    for imp in hidden_imports:
        cmd.extend(["--hidden-import", imp])

    # Collect packages (including all data files)
    for pkg in ["streamlit", "openai", "altair", "pyarrow", "tiktoken", "httpx", "certifi", "httpcore"]:
        cmd.extend(["--collect-all", pkg])

    # Exclude problematic modules
    exclude_modules = ["numba", "pandas.core._numba", "typer"]
    for mod in exclude_modules:
        cmd.extend(["--exclude-module", mod])

    cmd.append("simple_launcher.py")

    # Run PyInstaller
    print("Running PyInstaller...")
    env = os.environ.copy()
    env.pop("PYTHONWARNINGS", None)
    result = subprocess.run(cmd, env=env)

    return result.returncode == 0

def cleanup_build_files():
    """Clean up temporary build files"""
    files_to_remove = [
        "simple_launcher.py",
        "PatentAnalyzer.spec"
    ]

    for file in files_to_remove:
        if os.path.exists(file):
            try:
                os.remove(file)
            except:
                pass

    if os.path.exists("build"):
        try:
            shutil.rmtree("build")
        except:
            pass

def main():
    print("=" * 60)
    print("Patent Analysis Application - Simplified EXE Builder")
    print("=" * 60)
    print()

    # Get API key from .env
    api_key = get_api_key()
    if not api_key:
        print("Error: No API key found in .env file")
        print("Please ensure your .env file contains: OPENAI_API_KEY=sk-...")
        return

    print(f"Found API key: {api_key[:8]}...{api_key[-4:]}")
    print()
    print("WARNING: Your API key will be embedded in the .exe file!")
    print("Only share this executable with trusted users.")
    print()

    # Check for auto-confirm
    auto_confirm = os.getenv("AUTO_CONFIRM_BUILD")
    if auto_confirm != "yes":
        try:
            confirm = input("Continue? (yes/no): ").lower().strip()
            if confirm != "yes":
                print("Build cancelled.")
                return
        except (EOFError, KeyboardInterrupt):
            print("Auto-confirming (non-interactive mode)...")
            pass

    try:
        print()
        print("Creating launcher...")
        launcher_file = create_simple_launcher(api_key)
        print(f"Created {launcher_file}")

        # Build the executable
        if build_executable():
            print()
            print("=" * 60)
            print("SUCCESS! Executable created!")
            print("=" * 60)
            print()
            print(f"Location: dist/PatentAnalyzer.exe")
            print()
            print("Ready to share!")
            print("- No setup required for users")
            print("- API key is embedded")
            print("- Users just double-click the .exe")
            print()
            print("To run: Double-click PatentAnalyzer.exe")
            print("The app opens in the browser automatically")
            print()
        else:
            print("Build failed. Check the error messages above.")

    except Exception as e:
        print(f"Build error: {str(e)}")
        import traceback
        traceback.print_exc()

    finally:
        cleanup_build_files()
        if not os.getenv("AUTO_CONFIRM_BUILD"):
            try:
                input("Press Enter to exit...")
            except:
                pass

if __name__ == "__main__":
    main()
