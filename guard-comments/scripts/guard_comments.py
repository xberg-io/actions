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

import html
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
SCOPES = frozenset({"line", "block"})
RULE_KEYS = frozenset({"name", "pattern", "catch", "leave"})
MARKER = "<!-- comment-guard -->"
# The notes of this action. Anyone can paste MARKER into a comment. ~keep
NOTES = f'.[] | select(.user.login == "github-actions[bot]" and (.body | contains("{MARKER}"))) | .id'
TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
TRUSTED_PERMISSIONS = frozenset({"admin", "maintain", "write"})

# The whole of a genuine install command: a download straight into a shell, with nothing between them and nothing after. ~keep
_ADDRESS = r"(?P<q>[\"']?)(?P<address>(https://)?[a-z0-9][a-z0-9._/-]*(\?\w+=\w+)?)(?P=q)"
_FLAGS = r"( (-[fsl#q]+|-q?o ?-|--proto '?=https'?|--tlsv1\.[23]|--fail|--silent|--show-error|--location)){0,8}"
_CURL = r"(curl|wget)" + _FLAGS + " " + _ADDRESS + _FLAGS
_IRM = r"(irm|iwr|invoke-restmethod|invoke-webrequest)( -useb(asicparsing)?| -uri)* " + _ADDRESS
_IRM += r"( -useb(asicparsing)?)?"
_IEX = r"(iex|invoke-expression)"
# `SETTINGS` stands for the names in the rules file. The value is a word or a version, never an address. ~keep
_SETTINGS = r"((SETTINGS)=(\w+|v?[\dxyz]+(\.[\dxyz]+){1,2}(rc\w+)?) )"
INSTALL_COMMANDS = [
    r"(?<![\w.-])" + command + r"(?![\w-])(?!\.\w)(?! ?[-+|\[<])(?! ?\d<)"
    for command in (
        _CURL + r" ?\| ?(sudo )?(env )?" + _SETTINGS + r"{0,3}(ba|z)?sh( -s( --( --?[a-z][\w=.-]*)+)?| -)?",
        r"(/bin/)?(ba|z)?sh -c \"\$\(" + _CURL + r"\)\"",
        _IRM + r" ?\| ?" + _IEX,
        _IEX + r" ?\(" + _IRM + r"\)",
        _IEX + r" \"& \{\$\(" + _IRM + r"\)\} -runasadmin\"",
    )
]
_FENCE = re.compile(r" ?(`{3,}|~{3,})")
_EXTRA_ADDRESS = re.compile(r"https://([a-z0-9-]+\.)+[a-z]{2,}(/[a-z0-9._-]+)*/?")
_INLINE_TAG = re.compile(r"</?(a|b|big|code|del|em|font|i|ins|kbd|mark|s|small|span|strong|sub|sup|tt|u|var)\b[^<>]*>")


@dataclass(frozen=True)
class Rule:
    name: str
    pattern: re.Pattern[str]
    scope: str
    catch: list[str]
    leave: list[str]


@dataclass(frozen=True)
class Guard:
    rules: list[Rule]
    allowed: list[re.Pattern[str]]
    installs: list[re.Pattern[str]]


def expand(pattern: str, parts: dict[str, str]) -> str:
    """Puts the parts in place of their {{names}}."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: f"(?:{expand(parts[m.group(1)], parts)})", pattern)


def load_guard(text: str, owner: str, extra: str = "") -> Guard:
    """Reads the rules file and the addresses of the input. Raises ValueError when a part is missing or malformed."""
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
        if pattern.groups:
            msg = f"write each group as (?:...) in the rule: {entry['name']}"
            raise ValueError(msg)
        rules.append(Rule(entry["name"], pattern, scope, entry["catch"], entry["leave"]))
    allowed, settings = data.get("allowed", []), data.get("settings", [])
    if not rules or not allowed or not all(allowed):
        msg = "no rules or no allowed addresses"
        raise ValueError(msg)
    if not settings or not all(re.fullmatch(r"[a-z][a-z_]+", name) for name in settings):
        msg = "settings: a list of names in lower case is needed"
        raise ValueError(msg)
    addresses = [pattern.replace("{owner}", re.escape(owner.lower())) for pattern in allowed] + extra_addresses(extra)
    installs = [command.replace("SETTINGS", "|".join(settings)) for command in INSTALL_COMMANDS]
    try:
        return Guard(rules, [re.compile(a) for a in addresses], [re.compile(command) for command in installs])
    except re.error as error:
        msg = f"bad pattern in the allowed addresses: {error}"
        raise ValueError(msg) from error


def extra_addresses(text: str) -> list[str]:
    """Patterns that match each address of the input as a whole."""
    patterns = []
    for line in filter(None, map(str.strip, text.lower().splitlines())):
        if not _EXTRA_ADDRESS.fullmatch(line):
            msg = f"allowed-addresses: not a plain https:// address: {json.dumps(line)}"
            raise ValueError(msg)
        patterns.append(re.escape(line.removeprefix("https://").rstrip("/")) + "/?$")
    return patterns


def is_allowed(address: str, allowed: list[re.Pattern[str]]) -> bool:
    address = address.removeprefix("https://")
    # Nothing that curl rewrites: "owner/../other" is "other". ~keep
    if re.search(r"(^|/)\.{1,2}(/|$)|//", address):
        return False
    return any(pattern.match(address.rstrip(".,")) for pattern in allowed)


def plain(line: str) -> str:
    """Without the characters that break up a name: invisible ones, and the backtick or caret that escapes a letter."""
    return re.sub(r"(?<=\w)[`^](?=\w)", "", re.sub(r"[\u200b-\u200f\u2060\ufeff\u00ad]", "", line))


def rendered(body: str) -> str:
    """About the text that a reader copies and a shell sees: no inline markup, entities, empty quotes or escapes."""
    text = _INLINE_TAG.sub("", re.sub(r"<!--[^\n]{0,200}?-->", "", body, flags=re.IGNORECASE))
    text = re.sub(r"(?<=\w)\\(?=\w)", "", html.unescape(text))
    # A shell reads `c''url` and `'s'h` as one word. ~keep
    return re.sub(r"(?<=\w)([\"'])(\w*)\1|([\"'])(\w+)\3(?=\w)", r"\2\4", text)


def lines(body: str) -> Iterator[tuple[str, int]]:
    """Each line, and the number of its code block. The number is 0 for a comment and for a line outside a block."""
    fence, block, carry = "", 0, ""
    for raw in re.sub(r"[ \t]+", " ", body.replace("\r", "")).lower().split("\n"):
        # A code block in a quote. ~keep
        raw = re.sub(r"^( ?>)+", "", raw)
        mark = _FENCE.match(raw)
        if mark and not fence:
            fence, block = mark.group(1), block + 1
            continue
        if fence and mark and mark.group(1).startswith(fence) and not raw[mark.end() :].strip():
            yield carry, block
            fence, carry = "", ""
            continue
        comment = raw.lstrip().startswith("#")
        # A shell reads on after a "\" or "|" at the end of a line. Outside a code block, "| a |" is a table row. ~keep
        table = not fence and raw.lstrip().startswith("|")
        if not comment and not table and re.search(r"(\\|\|) ?$", raw):
            carry += re.sub(r"\\ ?$", " ", raw)
            continue
        yield carry + raw, block if fence and not comment else 0
        carry = ""
    yield carry, block if fence else 0


def judge(body: str, guard: Guard) -> str | None:
    """The name of the first rule that matches the text as it is, or None."""

    def mark(m: re.Match[str]) -> str:
        return " <install> " if is_allowed(m.group("address"), guard.allowed) else m.group(0)

    texts: dict[str, list[str]] = {"line": [], "block": []}
    blocks: dict[int, list[str]] = {}
    for line, block in lines(body):
        # As written: a shell runs the `true` in "0123`true`4567" and leaves another address. ~keep
        for command in guard.installs:
            line = command.sub(mark, line)
        text = plain(line)
        texts["line"].append(text)
        if block:
            blocks.setdefault(block, []).append(text)
        else:
            texts["block"].append(text)
    texts["block"] += ["\n".join(block) for block in blocks.values()]
    return next((r.name for r in guard.rules if any(map(r.pattern.search, texts[r.scope]))), None)


def verdict(body: str, guard: Guard) -> str | None:
    """The name of the first rule that matches the text as written or as rendered, or None."""
    return judge(body, guard) or judge(rendered(body), guard)


def gh(*args: str, check: bool = True) -> str:
    """Runs `gh` and returns stdout."""
    return subprocess.run(["gh", *args], check=check, capture_output=True, text=True).stdout


def has_write_access(repo: str, login: str) -> bool:
    """Whether `login` can push to `repo`. An account that is gone cannot, and any other error fails the job."""
    try:
        permission = gh("api", f"repos/{repo}/collaborators/{login}/permission", "--jq", ".permission")
    except subprocess.CalledProcessError as error:
        if "HTTP 404" in error.stderr:
            return False
        raise
    return permission.strip() in TRUSTED_PERMISSIONS


def notes(repo: str, number: str) -> list[int]:
    """The ids of the notes on the issue, oldest first."""
    path = f"repos/{repo}/issues/{number}/comments?per_page=100"
    return sorted(int(i) for i in gh("api", "--paginate", path, "--jq", NOTES).split())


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
    gh("api", "-X", "PUT", f"repos/{repo}/issues/{number}/lock", "-f", "lock_reason=spam")


def main() -> None:
    repo = os.environ["GH_REPO"]
    try:
        text, extra = RULES.read_text(encoding="utf-8"), os.environ.get("INPUT_ALLOWED_ADDRESSES", "")
        guard = load_guard(text, repo.split("/")[0], extra)
    except (OSError, ValueError) as error:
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
    reason = verdict(f"{title}\n{now.get('body') or ''}", guard)
    if not reason or has_write_access(repo, author):
        return
    print(f"{kind} by {author} on #{number}: {reason}")
    text = note(author, reason, kind)
    if comment:
        remove_comment(repo, number, comment["id"], text)
    else:
        close_issue(repo, number, text, bad_title=bool(verdict(title, guard)))


if __name__ == "__main__":
    main()
