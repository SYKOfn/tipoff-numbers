"""Run every test the way GitHub does: from the files as committed, without Playwright. Two halves at once, about 20 s."""
import subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = "import sys, pytest\nsys.modules['playwright'] = sys.modules['playwright.sync_api'] = None\nsys.exit(pytest.main(['-q', '-p', 'no:cacheprovider', *sys.argv[1:]]))"

with tempfile.TemporaryDirectory() as tmp:  # a clean copy of the commit, so files that were never committed can't help
    tar = subprocess.run(["git", "archive", "HEAD", ":(exclude)site/data", ":(exclude)data/odds"], cwd=ROOT, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", tmp], input=tar, check=True)
    files = sorted(str(p.relative_to(tmp)) for p in (Path(tmp) / "tests").glob("test_*.py"))
    runs = [subprocess.Popen([sys.executable, "-c", RUN, *files[i::2]], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in (0, 1)]
    bad = False
    for r in runs:
        out = r.communicate()[0]
        print(out.strip().splitlines()[-1])
        if r.returncode:
            bad = True
            print("\n".join(out.splitlines()[-25:]))
sys.exit(bad)
