"""Exercise 5.1: the readers with LEGE missing from read_office's conditions, run in a folder of their own."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    for name in ["test_parsers.py", "read_exports.py"]:
        shutil.copy(f"scripts/{name}", folder)
    source = Path("scripts/parsers.py").read_text()
    faulty = source.replace('{"CHARGE": "LADEN", "LEGE": "BALLAST"}', '{"CHARGE": "LADEN"}')
    assert faulty != source
    Path(folder, "parsers.py").write_text(faulty)
    # Python looks first in the folder of the script it runs, so the faulty module is found there
    for name in ["test_parsers.py", "read_exports.py"]:
        done = subprocess.run([sys.executable, str(Path(folder, name))], capture_output=True, text=True)
        print(f"{name}: exit code {done.returncode}")
        print("   " + "\n   ".join(done.stdout.strip().splitlines()[-3:]))
