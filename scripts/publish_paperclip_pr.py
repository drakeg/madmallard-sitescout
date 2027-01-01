#!/usr/bin/env python3
"""Trusted, GitHub-hosted PR publisher for approved Paperclip branch revisions.

No branch code is checked out or executed with elevated permissions.
Agents create commits in independently hosted sandboxes and push branches;
this script verifies remote refs before creating or locating a PR.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

BRANCH_PATTERN = re.compile(r"paperclip/[a-z][a-z0-9-]{1,30}/[a-z0-9][a-z0-9-]{1,70}")
SHA_PATTERN = re.compile(r"[0-9a-f]{40}")
ISSUE_PATTERN = re.compile(r"[1-9][0-9]*")


def gh(*args: str) -> object:
    result = subprocess.run(
        ["gh", "api", *args],
        check=True, capture_output=True, text=True, timeout=25
    )
    return json.loads(result.stdout)


def verify() -> tuple[str, str, str, int, list[str]]:
    repo = os.environ["REPOSITORY"]
    branch = os.environ["AGENT_BRANCH"]
    sha = os.environ["EXPECTED_SHA"]
    issue_raw = os.environ["TRACKING_ISSUE"]
    base = os.environ.get("DEFAULT_BRANCH", "main")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Invalid repository")
    if not BRANCH_PATTERN.fullmatch(branch):
        raise ValueError("Only namespaced paperclip/<agent>/<task> branches are allowed")
    if not SHA_PATTERN.fullmatch(sha):
        raise ValueError("Full exact branch-head SHA is required")
    if not ISSUE_PATTERN.fullmatch(issue_raw):
        raise ValueError("Tracking GitHub issue number is required")
    issue = int(issue_raw)
    info = gh(f"repos/{repo}")
    if info["default_branch"] != base:
        raise ValueError("Unexpected default branch")
    source = gh(f"repos/{repo}/git/ref/heads/{branch}")
    if source["object"]["sha"] != sha:
        raise ValueError("Branch moved: refresh SHA and rerun")
    tracked = gh(f"repos/{repo}/issues/{issue}")
    if tracked["state"] != "open" or "pull_request" in tracked:
        raise ValueError("Tracking issue must be an open issue")
    comparison = gh(f"repos/{repo}/compare/{base}...{sha}")
    if comparison["status"] != "ahead" or comparison["behind_by"] != 0:
        raise ValueError("Agent branch must be based on current main and ahead of it")
    changes = [f["filename"] for f in comparison.get("files", [])]
    if not changes or len(changes) > 100 or comparison.get("files") is None:
        raise ValueError("Changeset missing or larger than safe review limit")
    if any(
        p.startswith((".github/workflows/", ".env", ".git/"))
        or any(fragment in p.lower() for fragment in ("secret", "credential", "private-key"))
        for p in changes
    ):
        raise ValueError("Privileged workflow, credential or environment changes need manual publication")
    return repo, branch, sha, issue, changes


def main() -> None:
    repo, branch, sha, issue, files = verify()
    existing = gh(
        f"repos/{repo}/pulls",
        "--method", "GET",
        "-f", "state=open",
        "-f", f"head={repo.split('/')[0]}:{branch}",
        "-f", "base=main",
    )
    if existing:
        pr = existing[0]
        if pr["head"]["sha"] != sha:
            raise ValueError("Existing PR head differs from validated commit")
        print(f"Existing PR: {pr['html_url']}")
        return
    body = (
        f"Paperclip engineering delivery for #{issue}.\n\n"
        f"Exact reviewed source commit: `{sha}`.\n"
        f"Changed files: {len(files)}.\n\n"
        "This workflow only publishes a review request. CI, independent review, "
        "branch protection and release acceptance remain required. No automatic merge."
    )
    process = subprocess.run(
        ["gh", "pr", "create", "--repo", repo, "--base", "main",
         "--head", branch, "--title",
         f"test: Paperclip agent delivery (refs #{issue})",
         "--body", body],
        capture_output=True, text=True, check=True, timeout=30,
    )
    print(f"Created PR: {process.stdout.strip()}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        print(f"Publication refused or failed: {exc}", file=sys.stderr)
        sys.exit(1)
