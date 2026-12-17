"""Create a Jenkins JSON report from pytest-json-report output."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PYTEST_REPORT = ROOT / "pytest-report.json"
OUTPUT_REPORT = ROOT / "reports" / "jenkins-test-report.json"


def _failure_message(test: dict[str, Any]) -> str | None:
    for phase_name in ("setup", "call", "teardown"):
        phase = test.get(phase_name) or {}
        longrepr = phase.get("longrepr")
        if longrepr:
            return str(longrepr)
    return None


def main() -> int:
    pytest_data: dict[str, Any] | None = None
    read_error: str | None = None

    if PYTEST_REPORT.is_file():
        try:
            pytest_data = json.loads(PYTEST_REPORT.read_text(encoding="utf-8-sig"))
            if not isinstance(pytest_data, dict):
                raise ValueError("pytest JSON root is not an object")
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            read_error = f"Could not read pytest-report.json: {exc}"
    else:
        read_error = "pytest-report.json was not created by the test stage."

    raw_tests = (pytest_data or {}).get("tests", [])
    results: list[dict[str, Any]] = []
    if isinstance(raw_tests, list):
        for item in raw_tests:
            if not isinstance(item, dict):
                continue
            outcome = str(item.get("outcome", "unknown")).lower()
            results.append(
                {
                    "name": item.get("nodeid", "Unknown test"),
                    "result": outcome,
                    "failure_message": _failure_message(item),
                }
            )

    total = len(results)
    passed = sum(item["result"] == "passed" for item in results)
    failed = sum(item["result"] in {"failed", "error"} for item in results)
    skipped = sum(item["result"] == "skipped" for item in results)
    other = total - passed - failed - skipped

    pytest_exit_code = (pytest_data or {}).get("exitcode")
    status = (
        "PASSED"
        if pytest_data is not None and pytest_exit_code == 0 and failed == 0 and read_error is None
        else "FAILED"
    )

    report: dict[str, Any] = {
        "report_type": "Jenkins automated test report",
        "execution_timestamp": datetime.now(timezone.utc).isoformat(),
        "overall_status": status,
        "repository": os.environ.get("GIT_URL", ""),
        "branch": os.environ.get("GIT_BRANCH", ""),
        "commit_sha": os.environ.get("GIT_COMMIT", ""),
        "jenkins": {
            "job_name": os.environ.get("JOB_NAME", ""),
            "build_number": os.environ.get("BUILD_NUMBER", ""),
            "build_url": os.environ.get("BUILD_URL", ""),
            "agent_name": os.environ.get("NODE_NAME", ""),
        },
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "other": other,
            "overall_status": status,
        },
        "test_results": results,
        "pytest": {
            "exit_code": pytest_exit_code,
            "duration_seconds": (pytest_data or {}).get("duration"),
            "summary": (pytest_data or {}).get("summary", {}),
        },
    }

    if read_error:
        report["report_generation_note"] = read_error

    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=4), encoding="utf-8")

    print(f"JSON report created: {OUTPUT_REPORT}")
    print(f"Overall status: {status}")
    print(f"Total: {total} | Passed: {passed} | Failed: {failed} | Skipped: {skipped}")
    if read_error:
        print(read_error, file=sys.stderr)

    # The Jenkinsfile's Test stage controls the Jenkins build result. This script
    # deliberately exits successfully so report archiving and delivery can run.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
