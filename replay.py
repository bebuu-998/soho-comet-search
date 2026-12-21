"""Run the selected C2 fit and local time-shuffle test without editing saved results."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIVE = ROOT / "comet-lab" / "live"


def run():
    with tempfile.TemporaryDirectory(prefix="soho-replay-") as folder:
        work = Path(folder)
        lab = work / "comet-lab"
        dest = lab / "live"
        dest.mkdir(parents=True)
        shutil.copyfile(ROOT / "verify.py", work / "verify.py")
        shutil.copyfile(LIVE.parent / "tracker.py", lab / "tracker.py")
        for f in ("deep.py", "search.py", "weak.py", "follow_signal.py", "alignment.json",
                  "sheets.npz", "c2.jsonl", "faint/20261220_2312.json"):
            (dest / f).parent.mkdir(exist_ok=True)
            shutil.copyfile(LIVE / f, dest / f)
        (dest / "c2").mkdir()
        for image in (LIVE / "c2").glob("*.png"):
            if "20261220_2312" <= image.name[:13] <= "20261221_0348":
                shutil.copyfile(image, dest / "c2" / image.name)
        (work / "outputs").mkdir()
        table = ROOT / "outputs" / "SOHO-weak-track.csv"
        shutil.copyfile(table, work / "outputs" / table.name)
        for job in ("weak.py", "follow_signal.py", "../../verify.py"):
            print("Running", job, flush=True)
            subprocess.run([sys.executable, job], cwd=dest, check=True)
        new = json.loads((dest / "local-control.json").read_text())
        saved = json.loads((LIVE / "local-control.json").read_text())
        if len(new["controls"]) != 199 or new["ge"] != saved["ge"]:
            raise ValueError("Local shuffle check differs from archived run")
        print(f"Local shuffles matching or beating the selected score: {new['ge']}/199")
        print("This test was selected after inspecting the data. It is not a discovery probability.")


if __name__ == "__main__":
    run()
