#!/usr/bin/env python3
"""
Build Patent Analyzer Flet Desktop App as .exe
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


def build_executable():
    """Build the Flet app as executable"""

    print("=" * 60)
    print("Patent Analyzer - Flet Build")
    print("=" * 60)
    print()

    # Get API key
    api_key = get_api_key()
    if not api_key:
        print("Error: No API key found in .env file")
        print("Please ensure your .env file contains: OPENAI_API_KEY=sk-...")
        return False

    print(f"Found API key: {api_key[:8]}...{api_key[-4:]}")
    print()

    # Embed API key in api_key_manager.py
    api_key_manager_path = Path("app/api_key_manager.py")
    backup_path = Path("app/api_key_manager.py.backup")

    try:
        # Backup original file
        shutil.copy(api_key_manager_path, backup_path)
        print("Backed up api_key_manager.py")

        # Encode API key
        import base64
        encoded_key = base64.b64encode(api_key.encode('utf-8')).decode('utf-8')

        # Read and modify api_key_manager.py
        with open(api_key_manager_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Replace placeholder with actual encoded key
        modified_content = content.replace(
            'EMBEDDED_API_KEY = "PLACEHOLDER_API_KEY"',
            f'EMBEDDED_API_KEY = "{encoded_key}"'
        )

        # Write modified file
        with open(api_key_manager_path, 'w', encoding='utf-8') as f:
            f.write(modified_content)

        print("Embedded API key in api_key_manager.py")
        print()

        # Clean up old builds
        for path in [Path("dist"), Path("build")]:
            if path.exists():
                try:
                    shutil.rmtree(path)
                    print(f"Cleaned up {path}")
                except:
                    pass

        print()
        print("Building Flet application...")
        print()

        # Find tiktoken data directory
        import tiktoken
        tiktoken_path = Path(tiktoken.__file__).parent

        # Build with PyInstaller directly
        cmd = [
            sys.executable, "-m", "PyInstaller",
            "flet_app.py",
            "--name=PatentAnalyzer",
            "--onefile",
            "--windowed",
            "--add-data=sql;sql",
            f"--add-data={tiktoken_path};tiktoken",
            "--hidden-import=tiktoken_ext.openai_public",
            "--hidden-import=tiktoken_ext",
            "--hidden-import=tkinter",
            "--hidden-import=tkinter.filedialog",
            "--hidden-import=faiss",
            "--collect-data=tiktoken",
            "--copy-metadata=tiktoken",
            "--copy-metadata=openai",
        ]

        # Add icon if it exists
        if Path("assets/logo.png").exists():
            cmd.append("--icon=assets/logo.png")

        result = subprocess.run(cmd, check=True)

        if result.returncode == 0:
            print()
            print("=" * 60)
            print("SUCCESS! Executable created!")
            print("=" * 60)
            print()
            print("Location: dist/PatentAnalyzer.exe")
            print()
            print("Features:")
            print("✓ Fast navigation (instant tab switching)")
            print("✓ Responsive UI (adapts to any screen size)")
            print("✓ Modern Material Design")
            print("✓ API key embedded")
            print("✓ Single .exe file")
            print()
            return True
        else:
            return False

    except subprocess.CalledProcessError as e:
        print(f"Build failed with error: {e}")
        return False

    except Exception as e:
        print(f"Build error: {str(e)}")
        return False

    finally:
        # Always restore original file
        if backup_path.exists():
            shutil.copy(backup_path, api_key_manager_path)
            backup_path.unlink()
            print()
            print("Restored original api_key_manager.py")


def main():
    # Auto-install requirements
    print("Checking requirements...")
    try:
        import flet
        import PyInstaller
    except ImportError:
        print("Installing requirements...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements_flet.txt"], check=True)
        print()

    success = build_executable()

    if success:
        print("To run the app during development:")
        print("  python flet_app.py")
        print()
        print("To distribute:")
        print("  Share dist/PatentAnalyzer.exe")
    else:
        print("Build failed. Check the error messages above.")

    try:
        input("Press Enter to exit...")
    except:
        pass


if __name__ == "__main__":
    main()
