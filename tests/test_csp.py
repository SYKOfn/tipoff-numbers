"""The app shell's CSP (plan W3, 2026-12-19) must allow its one inline script, or the theme script stops running."""
import base64
import hashlib
import re
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "site" / "index.html"


def test_inline_script_hash_matches_csp():
    s = INDEX.read_text()
    csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', s).group(1)
    for body in re.findall(r"<script>(.*?)</script>", s, re.S):
        h = "sha256-" + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
        assert f"'{h}'" in csp, "inline script changed: update its hash in the CSP"
    assert "object-src 'none'" in csp and "unsafe-eval" not in csp
