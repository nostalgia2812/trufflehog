#!/usr/bin/env python3
"""
Ghost AI — TruffleHog Bridge
Sentinel Dark deep-entropy secret scanning backend.
NO wallet integration.
"""
from __future__ import annotations
import json
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class TruffleFinding:
    detector_type: str
    detector_name: str
    verified: bool
    raw_secret: str  # always redacted on output
    source_name: str
    source_type: str
    repository: str
    file: str
    line: int
    commit: str
    author: str
    timestamp: str

    @property
    def severity(self) -> str:
        return "critical" if self.verified else "high"

    def to_dict(self) -> dict:
        return {
            "detector": self.detector_name,
            "verified": self.verified,
            "severity": self.severity,
            "source": self.source_name,
            "file": self.file,
            "line": self.line,
            "commit": self.commit[:8] if self.commit else "",
            "author": self.author,
            "timestamp": self.timestamp,
        }


class TruffleHogBridge:
    """
    Ghost AI bridge to TruffleHog v3.
    Supports Git, GitHub, S3, filesystem sources.
    """

    def __init__(self, bin_path: str = "trufflehog") -> None:
        self.bin = bin_path

    def _run(self, args: list[str]) -> list[TruffleFinding]:
        cmd = [self.bin] + args + ["--json", "--no-update"]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        findings = []
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                findings.append(TruffleFinding(
                    detector_type=item.get("DetectorType", ""),
                    detector_name=item.get("DetectorName", "unknown"),
                    verified=item.get("Verified", False),
                    raw_secret=item.get("Raw", ""),
                    source_name=item.get("SourceName", ""),
                    source_type=item.get("SourceType", ""),
                    repository=item.get("SourceMetadata", {}).get("Data", {}).get("Git", {}).get("repository", ""),
                    file=item.get("SourceMetadata", {}).get("Data", {}).get("Git", {}).get("file", ""),
                    line=item.get("SourceMetadata", {}).get("Data", {}).get("Git", {}).get("line", 0),
                    commit=item.get("SourceMetadata", {}).get("Data", {}).get("Git", {}).get("commit", ""),
                    author=item.get("SourceMetadata", {}).get("Data", {}).get("Git", {}).get("email", ""),
                    timestamp=item.get("SourceMetadata", {}).get("Data", {}).get("Git", {}).get("timestamp", ""),
                ))
            except json.JSONDecodeError:
                pass
        return findings

    def scan_git(self, repo_path: str, since_commit: Optional[str] = None) -> list[TruffleFinding]:
        args = ["git", "--repo", repo_path]
        if since_commit:
            args += ["--since-commit", since_commit]
        return self._run(args)

    def scan_github(self, org: str, token: str) -> list[TruffleFinding]:
        return self._run(["github", "--org", org, "--token", token])

    def scan_filesystem(self, path: str) -> list[TruffleFinding]:
        return self._run(["filesystem", "--directory", path])

    def generate_ghost_ai_report(self, findings: list[TruffleFinding]) -> dict:
        verified = [f for f in findings if f.verified]
        return {
            "tool": "trufflehog",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total": len(findings),
            "verified_critical": len(verified),
            "findings": [f.to_dict() for f in findings],
        }


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "."
    bridge = TruffleHogBridge()
    findings = bridge.scan_filesystem(path)
    print(json.dumps(bridge.generate_ghost_ai_report(findings), indent=2))
