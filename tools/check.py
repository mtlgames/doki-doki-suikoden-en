"""Run the project's tests and, once available, translation checks."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    result = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT)
    if result.returncode:
        sys.exit(result.returncode)


if __name__ == "__main__":
    run("-m", "pytest", "-q", "tests")
    if (ROOT / "tools/batches.py").is_file():
        run("tools/batches.py", "check")
        run("tools/batches.py", "lint")
        run("-m", "tools.fit")
