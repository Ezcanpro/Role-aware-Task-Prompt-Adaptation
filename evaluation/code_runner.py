from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path


DANGEROUS_PATTERNS = ["os.system", "subprocess.", "shutil.rmtree", "__import__('os')", '__import__("os")']


def run_code_with_tests(code: str, tests: list[str], timeout: int = 5) -> dict:
    result = {
        "success": False,
        "passed_tests": 0,
        "total_tests": len(tests),
        "stdout": "",
        "stderr": "",
        "returncode": None,
        "timeout": False,
        "error_message": "",
    }
    if not code.strip():
        result["error_message"] = "No code to execute."
        return result
    for pattern in DANGEROUS_PATTERNS:
        if pattern in code:
            result["error_message"] = f"Blocked potentially dangerous pattern: {pattern}"
            return result

    script = code + "\n\nif __name__ == '__main__':\n    passed = 0\n"
    for index, test in enumerate(tests, 1):
        escaped = test.replace("\\", "\\\\").replace('"', '\\"')
        script += (
            "    try:\n"
            f"        {test}\n"
            "        passed += 1\n"
            "    except Exception as exc:\n"
            f"        raise AssertionError(\"Test {index} failed: {escaped}\") from exc\n"
        )
    script += "    print(f'PASSED_TESTS={passed}')\n"

    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "candidate.py"
            path.write_text(script, encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(path)],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=tmp_dir,
            )
    except subprocess.TimeoutExpired as exc:
        result["timeout"] = True
        result["stdout"] = exc.stdout or ""
        result["stderr"] = exc.stderr or ""
        result["error_message"] = "Execution timed out."
        return result

    result["stdout"] = completed.stdout
    result["stderr"] = completed.stderr
    result["returncode"] = completed.returncode
    if completed.returncode == 0:
        result["success"] = True
        result["passed_tests"] = len(tests)
    else:
        result["error_message"] = completed.stderr.strip() or completed.stdout.strip()
    return result
