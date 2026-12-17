"""Send the generated Jenkins report to the assignment's local Flask receiver."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPORT_FILE = ROOT / "reports" / "jenkins-test-report.json"
DEFAULT_REPORT_URL = "http://host.docker.internal:5001/report"


def main() -> int:
    token = os.environ.get("REPORT_TOKEN", "")
    report_url = os.environ.get("REPORT_URL", DEFAULT_REPORT_URL)

    if not token:
        print("REPORT_TOKEN credential is missing.", file=sys.stderr)
        return 1
    if not REPORT_FILE.is_file():
        print(f"Generated report not found: {REPORT_FILE}", file=sys.stderr)
        return 1

    try:
        report = json.loads(REPORT_FILE.read_text(encoding="utf-8"))
        payload = json.dumps(report).encode("utf-8")
        request = Request(
            report_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "X-Report-Token": token,
            },
            method="POST",
        )
        with urlopen(request, timeout=30) as response:
            response_text = response.read().decode("utf-8", errors="replace")
            print(f"Receiver HTTP status: {response.status}")
            print(f"Receiver response: {response_text}")
            if response.status < 200 or response.status >= 300:
                return 1
    except (OSError, json.JSONDecodeError, HTTPError, URLError, TimeoutError) as exc:
        print(f"Could not deliver report: {exc}", file=sys.stderr)
        return 1

    summary = report.get("summary", {})
    print("JSON report delivered successfully.")
    print(
        "Summary: "
        f"status={summary.get('overall_status')}, "
        f"total={summary.get('total')}, "
        f"passed={summary.get('passed')}, "
        f"failed={summary.get('failed')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
