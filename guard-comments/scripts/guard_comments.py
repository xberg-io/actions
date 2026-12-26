#!/usr/bin/env python3
"""Replace a command that downloads and runs code in a new comment, issue or pull request.

The text of a stranger is data here. It comes from the API as JSON and goes back as JSON on
stdin. It is never printed, and it is never part of a command line.

Inputs (env vars):
    GITHUB_EVENT_PATH, GITHUB_EVENT_NAME, GITHUB_REPOSITORY: set by the runner
    INPUT_ALLOWED_ADDRESSES: newline-separated https:// addresses to add to the allowed list
    INPUT_TRUSTED_BOTS: newline-separated logins to leave alone, added to the known bots
    INPUT_LABEL: label for the thread
    INPUT_DRY_RUN: "true" to report and change nothing (default false)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comment_guard import blocks, verdict

# People with an accepted commit or access to the repository, and the placeholder of an imported account. ~keep
TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR", "MANNEQUIN"})
TRUSTED_PERMISSIONS = frozenset({"admin", "maintain", "write"})
TRUSTED_BOTS = frozenset(
    {
        "chatgpt-codex-connector[bot]",
        "coderabbitai[bot]",
        "dependabot[bot]",
        "github-actions[bot]",
        "renovate[bot]",
    }
)
# The longest body that GitHub accepts. ~keep
MAX_BODY = 65536
ATTEMPTS = 3
RETRY_SECONDS = 2

NOTICE = (
    "> **A command was removed here.** It told the reader to download code and run it. "
    "Malware is spread in this way, often as a fix for the problem in the issue.\n"
    ">\n"
    "> If you ran it, treat the machine as compromised, and change your passwords and tokens from another device. "
    "A maintainer can find the original text in the edit history.\n"
)
TITLE_NOTICE = "[A command was removed from this title]"
HIDE = (
    "mutation($id: ID!) { minimizeComment(input: {subjectId: $id, classifier: SPAM}) "
    "{ minimizedComment { isMinimized } } }"
)

_ADDRESS = re.compile(r"https://([a-z0-9-]+\.)+[a-z]{2,}(/[a-z0-9._-]+)*/?")
_LOGIN = re.compile(r"[A-Za-z0-9_-]{1,100}(\[bot\])?")
_LINK = re.compile(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9._/#-]+")


class ApiError(Exception):
    """A call to GitHub that failed. It holds the status only, because an answer can repeat the text."""

    def __init__(self, status: str) -> None:
        super().__init__(f"HTTP {status}" if status else "no HTTP status")
        self.status = status


@dataclass(frozen=True)
class Target:
    """The comment, issue or pull request that the event is about."""

    path: str
    thread: int
    is_comment: bool


def env_str(key: str, default: str = "") -> str:
    return (os.environ.get(key, default) or default).strip()


def env_lines(key: str) -> list[str]:
    lines = (line.strip() for line in env_str(key).splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def parse_addresses(lines: list[str]) -> set[str]:
    """The addresses in the form of the rules: lower case and without the scheme."""
    parsed = set()
    for line in lines:
        address = line.lower()
        if not _ADDRESS.fullmatch(address) or re.search(r"/\.{1,2}(/|$)", address):
            print(f"::error::allowed-addresses: not a plain https:// address: {json.dumps(line)}", file=sys.stderr)
            sys.exit(1)
        host, _, path = address.removeprefix("https://").partition("/")
        parsed.add(f"{host}/{path}" if path else host)
    return parsed


def call(path: str, *args: str, payload: dict[str, Any] | None = None) -> Any:
    """Calls the API through `gh` and returns the JSON answer. A server error is tried again."""
    argv = ["gh", "api", path, *args]
    if payload is not None:
        argv += ["--input", "-"]
    status = ""
    for attempt in range(1, ATTEMPTS + 1):
        done = subprocess.run(
            argv,
            input=json.dumps(payload) if payload is not None else None,
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode == 0:
            return json.loads(done.stdout)
        found = re.search(r"\(HTTP (\d{3})\)", done.stderr)
        status = found.group(1) if found else ""
        if status.startswith("4") or attempt == ATTEMPTS:
            break
        time.sleep(RETRY_SECONDS)
    raise ApiError(status)


def find_target(name: str, event: dict[str, Any]) -> Target:
    if name == "issue_comment":
        return Target(f"issues/comments/{int(event['comment']['id'])}", int(event["issue"]["number"]), is_comment=True)
    if name == "pull_request_review_comment":
        number = int(event["pull_request"]["number"])
        return Target(f"pulls/comments/{int(event['comment']['id'])}", number, is_comment=True)
    if name == "issues":
        number = int(event["issue"]["number"])
        return Target(f"issues/{number}", number, is_comment=False)
    if name == "pull_request_target":
        number = int(event["pull_request"]["number"])
        return Target(f"pulls/{number}", number, is_comment=False)
    print(f"::error::guard-comments does not support the event {json.dumps(name)}", file=sys.stderr)
    sys.exit(1)


def has_write_access(repo: str, login: str) -> bool:
    """Whether `login` can push to `repo`. A failed call counts as no."""
    try:
        return call(f"repos/{repo}/collaborators/{login}/permission").get("permission") in TRUSTED_PERMISSIONS
    except ApiError:
        return False


def cleaned(body: str, allowed: set[str]) -> str:
    """The body with a notice in place of each block that has a command."""
    text = "".join(f"\n{NOTICE}\n" if verdict(block, allowed) else block for block in blocks(body))
    return NOTICE if verdict(text, allowed) or len(text) > MAX_BODY else text


def write_output(name: str, value: str) -> None:
    """Writes one output. Each value is a constant or passed a pattern without a line end."""
    path = env_str("GITHUB_OUTPUT")
    if path:
        with Path(path).open("a", encoding="utf-8") as handle:
            handle.write(f"{name}={value}\n")


def report(result: str, rule: str, author: str, url: str, steps: list[str]) -> None:
    write_output("result", result)
    write_output("rule", rule)
    write_output("author", author)
    write_output("url", url)
    print(f"::warning title=guard-comments::{url} by {author}: {rule} ({result})")
    path = env_str("GITHUB_STEP_SUMMARY")
    if path:
        rows = [("Link", url), ("Author", author), ("Rule", rule), *(("Step", step) for step in steps)]
        table = "".join(f"| {name} | `{value}` |\n" for name, value in rows)
        with Path(path).open("a", encoding="utf-8") as handle:
            handle.write(f"### A command that downloads and runs code: {result}\n\n| | |\n| --- | --- |\n{table}")


def act(repo: str, target: Target, now: dict[str, Any], changes: dict[str, str], label: str) -> tuple[bool, list[str]]:
    """Makes every change, also when one of them fails. Returns whether all succeeded, and a line for each."""
    calls: list[tuple[str, str, list[str], dict[str, Any]]] = [
        ("replace the command", f"repos/{repo}/{target.path}", ["-X", "PATCH"], changes)
    ]
    if target.is_comment:
        hide = {"query": HIDE, "variables": {"id": now["node_id"]}}
        calls.append(("hide the comment", "graphql", [], hide))
    if label:
        path = f"repos/{repo}/issues/{target.thread}/labels"
        calls.append(("label the thread", path, ["-X", "POST"], {"labels": [label]}))
    ok, steps = True, []
    for name, path, args, payload in calls:
        try:
            call(path, *args, payload=payload)
            steps.append(f"{name}: done")
        except ApiError as error:
            ok = False
            steps.append(f"{name}: failed, {error}")
            print(f"::error title=guard-comments::Could not {name}: {error}")
    return ok, steps


def main() -> int:
    allowed = parse_addresses(env_lines("INPUT_ALLOWED_ADDRESSES"))
    bots = TRUSTED_BOTS | {login.lower() for login in env_lines("INPUT_TRUSTED_BOTS")}
    dry_run = env_str("INPUT_DRY_RUN", "false").lower() == "true"
    repo = os.environ["GITHUB_REPOSITORY"]
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    target = find_target(env_str("GITHUB_EVENT_NAME"), event)

    # The author can change the text while the job waits, so the text of now counts. ~keep
    try:
        now = call(f"repos/{repo}/{target.path}")
    except ApiError as error:
        if error.status in {"404", "410"}:
            print("The text is already deleted.")
            write_output("result", "clean")
            return 0
        print(f"::error title=guard-comments::Could not read the text: {error}")
        return 1

    login = (now.get("user") or {}).get("login") or "ghost"
    author = login if _LOGIN.fullmatch(login) else "unknown"
    # Only someone with write access can edit the text of another person, for example to restore it. ~keep
    edited_by_other = event.get("action") == "edited" and (event.get("sender") or {}).get("login") != login
    if now.get("author_association") in TRUSTED_ASSOCIATIONS or login.lower() in bots or edited_by_other:
        print("The text is from a trusted author or editor.")
        write_output("result", "trusted")
        return 0

    body, title = now.get("body") or "", now.get("title") or ""
    in_body, in_title = verdict(body, allowed), verdict(title, allowed)
    rule = in_body or in_title
    if not rule:
        print("No command that downloads and runs code.")
        write_output("result", "clean")
        return 0
    if author != "unknown" and has_write_access(repo, author):
        print("The author has write access.")
        write_output("result", "trusted")
        return 0

    link = now.get("html_url") or ""
    url = link if _LINK.fullmatch(link) else f"{target.path}"
    if dry_run:
        report("dry-run", rule, author, url, ["nothing was changed"])
        return 0
    changes = {}
    if in_body:
        changes["body"] = cleaned(body, allowed)
    if in_title:
        changes["title"] = TITLE_NOTICE
    ok, steps = act(repo, target, now, changes, env_str("INPUT_LABEL"))
    report("replaced" if ok else "failed", rule, author, url, steps)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
