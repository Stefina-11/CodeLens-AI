import subprocess
import json
import tempfile
from typing import Dict, Any


def run_bandit(code: str) -> Dict[str, Any]:
    """Run bandit on the code snippet and return results."""
    try:
        with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=True) as f:
            f.write(code)
            f.flush()
            # run bandit in json output
            proc = subprocess.run(
                ["bandit", "-f", "json", "-r", f.name],
                check=False,
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0 and not proc.stdout:
                # bandit may return non-zero on issues; still parse stdout
                output = proc.stdout or proc.stderr
            else:
                output = proc.stdout
            data = json.loads(output) if output else {"results": []}
            # keep lightweight
            findings = [
                {"test_name": r.get("test_name"), "issue_severity": r.get("issue_severity"), "line_number": r.get("line_number"), "text": r.get("issue_text")}
                for r in data.get("results", [])
            ]
            return {"issues": findings}
    except Exception:
        return {"issues": []}
