"""
Launcher for the vendored MoneyPrinterTurbo (MPT) video generator.

MPT is a full, standalone application that lives in <repo_root>/MoneyPrinterTurbo
and runs in its OWN Python 3.14 virtual environment (.venv) with its own pinned
dependencies. AvenirStudio never imports MPT — the two apps keep separate
virtual environments so their dependency sets can never collide. This module
only shells out to MPT's venv to start its WebUI or run its headless CLI, so
MPT's output quality is exactly what upstream produces.

See docs/MoneyPrinterTurbo.md for one-time setup and configuration.
"""
import os
import subprocess

from config import ROOT_DIR
from status import info, success, warning, error

# Vendored MoneyPrinterTurbo lives next to src/ at the repository root.
MPT_DIR = os.path.join(ROOT_DIR, "MoneyPrinterTurbo")
# MoneyPrinter Studio (multi-channel GUI) lives at <repo>/studio.
STUDIO_DIR = os.path.join(ROOT_DIR, "studio")

# Defaults mirror MoneyPrinterTurbo/webui.bat.
WEBUI_HOST = os.environ.get("MPT_WEBUI_HOST", "127.0.0.1")
WEBUI_PORT = os.environ.get("MPT_WEBUI_PORT", "8501")


def _venv_python():
    """Path to the Python interpreter inside MPT's own virtual environment."""
    if os.name == "nt":
        return os.path.join(MPT_DIR, ".venv", "Scripts", "python.exe")
    return os.path.join(MPT_DIR, ".venv", "bin", "python")


def _subprocess_env():
    """Environment for MPT subprocesses (PYTHONPATH=MPT_DIR, as webui.bat sets)."""
    env = os.environ.copy()
    env["PYTHONPATH"] = MPT_DIR
    # Force UTF-8 stdio so MPT's unicode log lines (emoji, ①②③) don't raise
    # UnicodeEncodeError when stdout is redirected on Windows (cp1252 default).
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _is_ready():
    """Verify MPT is vendored, its venv exists, and config.toml is present."""
    if not os.path.isdir(MPT_DIR):
        error(f"MoneyPrinterTurbo is not installed at {MPT_DIR}.")
        info("See docs/MoneyPrinterTurbo.md for the one-time setup.", False)
        return False
    if not os.path.exists(_venv_python()):
        error("MoneyPrinterTurbo's Python 3.14 virtual environment is missing.")
        info("Run the one-time setup in docs/MoneyPrinterTurbo.md.", False)
        return False
    if not os.path.exists(os.path.join(MPT_DIR, "config.toml")):
        warning(
            "MoneyPrinterTurbo/config.toml not found. Copy config.example.toml to "
            "config.toml and add your Pexels + LLM settings before generating."
        )
    return True


def launch_webui():
    """Start the MoneyPrinterTurbo Streamlit WebUI in its own venv."""
    if not _is_ready():
        return
    info(f"Starting MoneyPrinterTurbo WebUI at http://{WEBUI_HOST}:{WEBUI_PORT} ...")
    info("It will open in your browser. Press Ctrl+C here to stop and return.", False)
    cmd = [
        _venv_python(), "-m", "streamlit", "run", os.path.join("webui", "Main.py"),
        f"--server.address={WEBUI_HOST}",
        f"--server.port={WEBUI_PORT}",
        f"--browser.serverAddress={WEBUI_HOST}",
        "--browser.gatherUsageStats=False",
        "--server.showEmailPrompt=False",
        "--server.enableCORS=True",
    ]
    try:
        subprocess.run(cmd, cwd=MPT_DIR, env=_subprocess_env())
    except KeyboardInterrupt:
        warning("MoneyPrinterTurbo WebUI stopped.")


def launch_cli(subject):
    """Generate one video headlessly via MoneyPrinterTurbo's CLI."""
    if not _is_ready():
        return
    info(f"Generating a MoneyPrinterTurbo video for: {subject}")
    info("This downloads footage and renders with MoviePy; it can take a few minutes.", False)
    cmd = [_venv_python(), "cli.py", "--video-subject", subject]
    try:
        result = subprocess.run(cmd, cwd=MPT_DIR, env=_subprocess_env())
        if result.returncode == 0:
            success("MoneyPrinterTurbo finished. Check MoneyPrinterTurbo/storage/tasks/.")
        else:
            warning(f"MoneyPrinterTurbo CLI exited with code {result.returncode}.")
    except KeyboardInterrupt:
        warning("MoneyPrinterTurbo CLI interrupted.")


def launch_batch():
    """Batch-generate videos from MoneyPrinterTurbo/video_scripts.xlsx (no LLM)."""
    if not _is_ready():
        return
    xlsx = os.path.join(MPT_DIR, "video_scripts.xlsx")
    if not os.path.exists(xlsx):
        warning(f"Spreadsheet not found: {xlsx}")
        info("Expected a template at MoneyPrinterTurbo/video_scripts.xlsx.", False)
        return
    info("Batch-generating videos from video_scripts.xlsx (rows marked 'pending')...")
    info("Tip: close the spreadsheet in Excel first, and set a Pexels key in config.toml.", False)
    cmd = [_venv_python(), "batch_generate.py"]
    try:
        subprocess.run(cmd, cwd=MPT_DIR, env=_subprocess_env())
    except KeyboardInterrupt:
        warning("Batch generation interrupted.")


def launch_studio():
    """Open the MoneyPrinter Studio GUI (multi-channel sheets + YouTube upload)."""
    if not _is_ready():
        return
    app = os.path.join(STUDIO_DIR, "app.py")
    if not os.path.exists(app):
        error("Studio app not found at studio/app.py.")
        return
    info("Opening MoneyPrinter Studio — it will open in your browser.")
    info("Press Ctrl+C here to stop it and return to the menu.", False)
    cmd = [
        _venv_python(), "-m", "streamlit", "run", app,
        "--server.headless=false", "--browser.gatherUsageStats=false",
    ]
    try:
        subprocess.run(cmd, cwd=STUDIO_DIR, env=_subprocess_env())
    except KeyboardInterrupt:
        warning("Studio GUI stopped.")


def launch():
    """Interactive entry point used by the main menu: WebUI, CLI, or batch."""
    if not _is_ready():
        return
    info("\n======= MoneyPrinterTurbo =======", False)
    print(" 1. Open WebUI (recommended)")
    print(" 2. Generate one video from a topic (headless CLI)")
    print(" 3. Batch-generate from spreadsheet (video_scripts.xlsx, no LLM)")
    print(" 4. Back to main menu")
    info("=================================\n", False)

    choice = input("Select an option: ").strip()
    if choice == "1":
        launch_webui()
    elif choice == "2":
        subject = input("Enter the video topic/subject: ").strip()
        if subject:
            launch_cli(subject)
        else:
            warning("No subject entered; returning to menu.")
    elif choice == "3":
        launch_batch()
    # any other input returns to the main menu
