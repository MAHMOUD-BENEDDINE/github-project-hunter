import os
from pathlib import Path
import subprocess
import sys


def main():
    print("=" * 60)
    print(" Launching GitHub Project Hunter Modern Web Dashboard")
    print("=" * 60)

    app_path = Path(__file__).parent / "app.py"
    if not app_path.exists():
        print(f"Error: {app_path} not found!", file=sys.stderr)
        sys.exit(1)

    port = os.getenv("PORT", "8501")
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(app_path),
        f"--server.port={port}",
        "--server.headless=true",
        "--browser.gatherUsageStats=false",
    ]

    print(f"Server starting on http://localhost:{port}")
    print("Press Ctrl+C to stop the server.\n")

    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\nStopping GitHub Project Hunter Web UI. Goodbye!")


if __name__ == "__main__":
    main()
