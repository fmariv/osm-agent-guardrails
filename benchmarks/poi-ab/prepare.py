import argparse
import json
import random
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("destination", type=Path)
    dest = p.parse_args().destination.resolve()
    if dest == ROOT or ROOT in dest.parents:
        p.error("Use a directory outside the repository")
    dest.mkdir(parents=True, exist_ok=True)
    names = [f"{group}-{i}" for group in ("baseline", "skills") for i in range(1,4)]
    if any((dest / name).exists() for name in names):
        p.error("Run directories already exist; use a fresh destination")
    for name in names:
        run = dest / name
        run.mkdir()
        shutil.copyfile(HERE / "PROMPT.md", run / "PROMPT.md")
        if name.startswith("skills"):
            shutil.copytree(ROOT / "skills", run / ".cursor" / "skills")
        (run / "metadata.json").write_text(json.dumps({
            "condition": name.rsplit("-",1)[0], "agent": None, "model": None,
            "version": None, "settings": None, "generation_seconds": None,
            "tokens": None, "skill_activation": None, "repo_revision": None
        }, indent=2))
    random.Random(42).shuffle(names)
    (dest / "order.txt").write_text("\n".join(names)+"\n")
    print("Run order:", ", ".join(names))

if __name__ == "__main__":
    main()
