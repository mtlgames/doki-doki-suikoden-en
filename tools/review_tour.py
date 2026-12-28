"""Submit completed pairs to the skill's read-only reviewer in resumable waves."""
from pathlib import Path
import argparse
import subprocess
import sys

QA = Path("work/qa")
MANIFEST = QA/"manifest.tsv"
VERDICTS = QA/"verdicts"
SPEC = "antigravity:gemini-helium-high"


def run(*args, capture=False):
    proc = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", *args],
                          stdout=subprocess.PIPE if capture else None, check=True)
    if capture:
        return proc.stdout.decode("utf8").splitlines()


def register():
    run("qa_gate.py", "init", MANIFEST, QA/"tour", "--glob", "*.png",
        "--build", "build/english.iso", "--text-src", "script/**", "--export", "build/text.tsv",
        "--cover", QA/"cover", "--strings", "build/strings.tsv")


def review(new_only=False,only=()):
    known = set()
    if new_only and MANIFEST.exists():
        known = {row.split("\t")[0] for row in MANIFEST.read_text().splitlines()}
    register()
    chunks = run("qa_gate.py", "todo", MANIFEST, VERDICTS, "--out-dir", QA/"chunks",
                 "--size", "24", capture=True)
    queue = []
    for chunk in chunks:
        # In a pipelined run the earlier manifest is still under review. Keep
        # its pending rows in the gate, but don't send any of them twice.
        rows = [r for r in Path(chunk).read_text(encoding="utf8").splitlines()
                if r.split("\t")[0] not in known and (not only or r.startswith(tuple(only)))]
        if rows:
            todo = Path(chunk).with_suffix(".todo")
            todo.write_text("\n".join(rows)+"\n",encoding="utf8")
            queue.append(todo)
    for i in range(0,len(queue),3):
        run("vqa.py", SPEC, *queue[i:i+3], "--verdicts", VERDICTS,
            "--brief", "docs/visual-qa-brief.md", "--glossary", "glossary.md")


def ready():
    return sorted(p.parent.name for p in (QA/"sweep/en").glob("*/inputs")
                  if (QA/"sweep/jp"/p.parent.name/"inputs").is_file())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sweep",action="store_true",help="pair complete viewer blocks first")
    parser.add_argument("--new",action="store_true",help="leave the prior manifest to its reviewers")
    parser.add_argument("--only",nargs="+",help="send only IDs starting with these prefixes")
    args = parser.parse_args()
    if args.sweep:
        subprocess.run([sys.executable, "-X", "utf8", "tools/debug/sheets.py", *ready()], check=True)
    review(args.new,args.only)
