"""Report curated provider set changes against the checked-out Git revision."""
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def payload(raw):
    return set(yaml.load(raw, Loader=yaml.BaseLoader)["payload"])


def main():
    print("### Curated provider build changes")
    print("Compared with the checked-out revision; counts ignore ordering and comments.")
    print("| Provider | Before | After | Added | Removed |")
    print("| --- | ---: | ---: | ---: | ---: |")
    config = yaml.safe_load((ROOT / "Code/config.yaml").read_bytes())
    filenames = [Path(entry["path"]).name for entry in config] + ["skk-reject-drop.yaml"]
    for filename in filenames:
        path = Path("Mihomo/Provider") / filename
        old = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT,
                             capture_output=True, check=False)
        before = payload(old.stdout) if old.returncode == 0 else set()
        after = payload((ROOT / path).read_bytes())
        print(f"| {path.stem} | {len(before)} | {len(after)} | "
              f"{len(after - before)} | {len(before - after)} |")
    print("\nThis is a set diff, not a proof of routing or DNS equivalence.")


if __name__ == "__main__":
    main()
