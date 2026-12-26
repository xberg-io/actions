#!/usr/bin/env python3
"""Remove a new comment or issue that tells the reader to download a script and run it.

A comment is deleted, and one note on the issue says why. The text of an issue is replaced with the note, and the
issue is closed and locked. The rules are in rules.toml. The text is only read: nothing in it runs, no address in it is
opened, and it is never part of a command line.

Adapted from the comment guard of Gentleman-Programming/gentle-ai (MIT, see ATTRIBUTIONS.md).

Inputs (env vars):
    GITHUB_EVENT_PATH: the event, set by the runner
    GH_REPO: owner/name of the repository
    INPUT_ALLOWED_ADDRESSES: newline-separated https:// addresses that an install command can also use
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterator

RULES = Path(__file__).resolve().parents[1] / "rules.toml"
SCOPES = frozenset({"line", "block", "installer"})
RULE_KEYS = frozenset({"name", "pattern", "catch", "leave"})
MARKER = "<!-- comment-guard -->"
# The notes of this action. Anyone can paste MARKER into a comment. ~keep
NOTES = f'.[] | select(.user.login == "github-actions[bot]" and (.body | contains("{MARKER}"))) | .id'
TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
TRUSTED_PERMISSIONS = frozenset({"admin", "maintain", "write"})

# The whole of a genuine install command: a download straight into a shell, with nothing between them and nothing after. ~keep
_ADDRESS = r"(?P<q>[\"']?)(?P<address>(https://)?[a-z0-9][a-z0-9._/-]*)(?P=q)"
_FLAGS = r"( (-[fsl#q]+|-q?o ?-|--proto '?=https'?|--tlsv1\.[23]|--fail|--silent|--show-error|--location)){0,8}"
_CURL = r"(curl|wget)" + _FLAGS + " " + _ADDRESS + _FLAGS
_IRM = r"(irm|iwr|invoke-restmethod|invoke-webrequest)( -useb(asicparsing)?| -uri)* " + _ADDRESS
_IRM += r"( -useb(asicparsing)?)?"
_IEX = r"(iex|invoke-expression)"
INSTALL_COMMANDS = [
    re.compile(r"(?<![\w.-])" + command + r"(?![\w-])(?!\.\w)(?! ?[-+|\[<])(?! ?\d<)")
    for command in (
        _CURL + r" ?\| ?(sudo )?(env [a-z_]+=[\w.]+ )?(ba|z)?sh( -s( --( --?[a-z][\w=.-]*)+)?| -)?",
        r"(/bin/)?(ba|z)?sh -c \"\$\(" + _CURL + r"\)\"",
        _IRM + r" ?\| ?" + _IEX,
        _IEX + r" ?\(" + _IRM + r"\)",
        _IEX + r" \"& \{\$\(" + _IRM + r"\)\} -runasadmin\"",
    )
]
_FENCE = re.compile(r" ?(`{3,}|~{3,})")
_EXTRA_ADDRESS = re.compile(r"https://([a-z0-9-]+\.)+[a-z]{2,}(/[a-z0-9._-]+)*/?")


@dataclass(frozen=True)
class Rule:
    name: str
    pattern: re.Pattern[str]
    scope: str
    catch: list[str]
    leave: list[str]


def expand(pattern: str, parts: dict[str, str]) -> str:
    """Puts the parts in place of their {{names}}."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: f"(?:{expand(parts[m.group(1)], parts)})", pattern)


def load_rules(text: str) -> tuple[list[Rule], list[str]]:
    """The rules and the allowed addresses. Raises ValueError when one of them is missing or malformed."""
    data = tomllib.loads(text)
    rules = []
    for entry in data.get("rules", []):
        scope = entry.get("scope", "line")
        if set(entry) - {"scope"} != RULE_KEYS or not all(entry.values()) or scope not in SCOPES:
            msg = f"a rule needs {', '.join(sorted(RULE_KEYS))}, and a known scope: {entry.get('name')}"
            raise ValueError(msg)
        try:
            pattern = re.compile(expand(entry["pattern"], data.get("parts", {})))
        except (KeyError, RecursionError, re.error) as error:
            msg = f"bad pattern in the rule: {entry['name']}: {error!r}"
            raise ValueError(msg) from error
        rules.append(Rule(entry["name"], pattern, scope, entry["catch"], entry["leave"]))
    allowed = data.get("allowed", [])
    if not rules or not allowed or not all(allowed):
        msg = "no rules or no allowed addresses"
        raise ValueError(msg)
    return rules, allowed


def extra_addresses(text: str) -> list[str]:
    """Patterns that match each address of the input as a whole."""
    patterns = []
    for line in filter(None, map(str.strip, text.lower().splitlines())):
        if not _EXTRA_ADDRESS.fullmatch(line):
            msg = f"allowed-addresses: not a plain https:// address: {json.dumps(line)}"
            raise ValueError(msg)
        patterns.append(re.escape(line.removeprefix("https://").rstrip("/")) + "/?$")
    return patterns


def compile_allowed(patterns: list[str], owner: str) -> list[re.Pattern[str]]:
    return [re.compile(pattern.replace("{owner}", re.escape(owner.lower()))) for pattern in patterns]


def is_allowed(address: str, allowed: list[re.Pattern[str]]) -> bool:
    address = address.removeprefix("https://")
    # Nothing that curl rewrites: "owner/../other" is "other". ~keep
    if re.search(r"(^|/)\.{1,2}(/|$)|//", address):
        return False
    return any(pattern.match(address.rstrip(".,")) for pattern in allowed)


def plain(line: str) -> str:
    """Without the characters that break up a name: invisible ones, and the backtick or caret that escapes a letter."""
    return re.sub(r"(?<=\w)[`^](?=\w)", "", re.sub(r"[\u200b-\u200f\u2060\ufeff\u00ad]", "", line))


def lines(body: str) -> Iterator[tuple[str, int]]:
    """Each line, and the number of its code block. The number is 0 for a comment and for a line outside a block."""
    fence, block, carry = "", 0, ""
    for raw in re.sub(r"[ \t]+", " ", body.replace("\r", "")).lower().split("\n"):
        mark = _FENCE.match(raw)
        if mark and not fence:
            fence, block = mark.group(1), block + 1
            continue
        if fence and mark and mark.group(1).startswith(fence) and not raw[mark.end() :].strip():
            yield carry, block
            fence, carry = "", ""
            continue
        comment = raw.lstrip().startswith("#")
        # In a code block a shell reads on after a "\" or "|" at the end of a line. ~keep
        if fence and not comment and re.search(r"(\\|\|) ?$", raw):
            carry += re.sub(r"\\ ?$", " ", raw)
            continue
        yield carry + raw, block if fence and not comment else 0
        carry = ""
    yield carry, block if fence else 0


def verdict(body: str, rules: list[Rule], allowed: list[re.Pattern[str]]) -> str | None:
    """The name of the first rule that matches, or None."""

    def blank(m: re.Match[str]) -> str:
        return " " if is_allowed(m.group("address"), allowed) else m.group(0)

    blocks: dict[int, list[str]] = {}
    for line, block in lines(body):
        # As written: a shell runs the `true` in "0123`true`4567" and leaves another address. ~keep
        rest = line
        for command in INSTALL_COMMANDS:
            rest = command.sub(blank, rest)
        text = plain(rest)
        scopes = {"line"} if rest == line else {"line", "installer"}
        for rule in rules:
            if rule.scope in scopes and rule.pattern.search(text):
                return rule.name
        if block:
            blocks.setdefault(block, []).append(text)
    texts = ["\n".join(block) for block in blocks.values()]
    return next((r.name for r in rules if r.scope == "block" and any(map(r.pattern.search, texts))), None)


def gh(*args: str, check: bool = True) -> str:
    """Runs `gh` and returns stdout."""
    return subprocess.run(["gh", *args], check=check, capture_output=True, text=True).stdout


def has_write_access(repo: str, login: str) -> bool:
    """Whether `login` can push to `repo`. An error counts as no."""
    try:
        permission = gh("api", f"repos/{repo}/collaborators/{login}/permission", "--jq", ".permission")
    except subprocess.CalledProcessError:
        return False
    return permission.strip() in TRUSTED_PERMISSIONS


def notes(repo: str, number: str) -> list[int]:
    """The ids of the notes on the issue, oldest first."""
    path = f"repos/{repo}/issues/{number}/comments?per_page=100"
    return sorted(int(i) for i in gh("api", "--paginate", path, "--jq", NOTES, check=False).split())


def note(author: str, reason: str, kind: str) -> str:
    what = "A comment" if kind == "comment" else "This issue's text"
    return (
        f"{MARKER}\n"
        f"**Don't run commands from comments.** {what} from `{author}` was removed automatically: it {reason}. "
        "That is how malware is spread on GitHub, usually as a fix for the bug being reported.\n\n"
        "Maintainers never ask you to paste a command that downloads and runs a script. "
        "The only install commands for this project are the ones in its README.\n\n"
        "If you ran it, treat the machine as compromised: from another device, change your passwords and "
        "revoke your tokens, SSH keys and API keys.\n\n"
        f"`{author}`, if this was a mistake, write again without the command. "
        "Maintainers: report the account to GitHub if it was not."
    )


def remove_comment(repo: str, number: str, comment_id: int, text: str) -> None:
    gh("api", "-X", "DELETE", f"repos/{repo}/issues/comments/{comment_id}")
    # One note for each issue, however many comments a spam run leaves. ~keep
    if notes(repo, number):
        return
    gh("api", "-X", "POST", f"repos/{repo}/issues/{number}/comments", "-f", f"body={text}")
    # Two jobs can both find no note and both write one. Each keeps the oldest. ~keep
    for extra in notes(repo, number)[1:]:
        gh("api", "-X", "DELETE", f"repos/{repo}/issues/comments/{extra}", check=False)


def close_issue(repo: str, number: str, text: str, *, bad_title: bool) -> None:
    fields = ["-f", f"body={text}", "-f", "state=closed", "-f", "state_reason=not_planned"]
    if bad_title:
        fields += ["-f", "title=Removed by Comment guard"]
    gh("api", "-X", "PATCH", f"repos/{repo}/issues/{number}", *fields)
    gh("api", "-X", "PUT", f"repos/{repo}/issues/{number}/lock", "-f", "lock_reason=spam", check=False)


def main() -> None:
    repo = os.environ["GH_REPO"]
    try:
        rules, patterns = load_rules(RULES.read_text(encoding="utf-8"))
        patterns = patterns + extra_addresses(os.environ.get("INPUT_ALLOWED_ADDRESSES", ""))
        allowed = compile_allowed(patterns, repo.split("/")[0])
    except (OSError, ValueError, re.error) as error:
        sys.exit(f"::error title=guard-comments::{error}")
    event: dict[str, Any] = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    issue, comment = event["issue"], event.get("comment")
    kind, subject = ("comment", comment) if comment else ("issue", issue)
    author, number = subject["user"]["login"], str(issue["number"])
    if subject["user"].get("type") == "Bot" or subject.get("author_association") in TRUSTED_ASSOCIATIONS:
        return
    # The author can change the text while the job waits, so the text of now counts. ~keep
    path = f"issues/comments/{comment['id']}" if comment else f"issues/{number}"
    try:
        now = json.loads(gh("api", f"repos/{repo}/{path}", "--jq", "{title, body}"))
    except subprocess.CalledProcessError as error:
        if "HTTP 404" in error.stderr:
            return
        raise
    title = now.get("title") or ""
    reason = verdict(f"{title}\n{now.get('body') or ''}", rules, allowed)
    if not reason or has_write_access(repo, author):
        return
    print(f"{kind} by {author} on #{number}: {reason}")
    text = note(author, reason, kind)
    if comment:
        remove_comment(repo, number, comment["id"], text)
    else:
        close_issue(repo, number, text, bad_title=bool(verdict(title, rules, allowed)))


if __name__ == "__main__":
    main()
