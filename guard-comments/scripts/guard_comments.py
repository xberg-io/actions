#!/usr/bin/env python3
"""Take the command out of a new comment or issue that tells the reader to download a script and run it.

The command in a comment is replaced with a note, and the rest of the comment stays. The text of an issue is replaced
with the note, and the issue is closed and locked. The rules are in rules.toml, and each one names its action. The text
is only read: nothing in it runs, no address in it is opened, and it is never part of a command line.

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
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterator

RULES = Path(__file__).resolve().parents[1] / "rules.toml"
SCOPES = frozenset({"line", "block", "text"})
ACTIONS = frozenset({"replace", "label", "strip"})
RULE_KEYS = frozenset({"name", "action", "pattern", "catch", "leave"})
LABEL = "needs-check"
NOTE = "A command was removed from this {}."
SPAN_NOTE = "[command removed]"
MAX_TEXT = 65536
STRIPPED = "Invisible characters were removed from this {}."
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
# Backticks with another backtick on the line are code in a line, not the start of a block. ~keep
_FENCE = re.compile(r" ?(`{3,}+(?!.*`)|~{3,}+)")
_EXTRA_ADDRESS = re.compile(r"https://([a-z0-9-]+\.)+[a-z]{2,}(/[a-z0-9._-]+)*/?")
# The variables in the address of a download, and the lines that set them. ~keep
_READS = re.compile(r"[$%]\{?(?:env:)?(\w+)")
# With a space before the "=", only a name after a "$" is a variable: "version = 1.2" can be a sentence. ~keep
_SETS = re.compile(r"(?:\$(?:\w++:)?(?=\w++[ \t]{0,9}\+?=)|\b(?=\w++\+?=))(\w++)[ \t]{0,9}\+?=(?!=)")
_ARGUMENT = r"(?:\"[^\"\n]*\"|'[^'\n]*'|\((?:[^()\n]|\([^()\n]*\))*+\)|[^\s|;]+)"
# The options that take a value which is not an address. ~keep
_VALUED = r"--?(?:[a-z]*[acdehmotux]|headers|user-agent|user|header|data|output|cookie|proxy|proto)[ =]"
_FETCHED = re.compile(
    r"(?:\b(?:irm|iwr|invoke-(?:restmethod|webrequest)|curl|wget)(?:\.exe)?\s+"
    r"(?:" + _VALUED + _ARGUMENT + r"\s+|-[\w-]+\s+(?:\d+\s+)?){0,20}+"
    r"|\b(?:downloadstring|downloadfile|downloaddata|getstringasync)\s*)(" + _ARGUMENT + ")"
)
_SPAN = re.compile(r"(?<!`)(`{1,3})(?!`)(.+?)(?<!`)\1(?!`)")
# The letters in a run of hidden characters. Four of those characters count as letters. ~keep
_LETTER = re.compile(r"\w", re.ASCII)
# A line of a table: what stands before its first "|", and the rest. ~keep
_ROW = re.compile(r"((?: {0,3}>)* {0,3})(\|.*\|)$")
_CELL = re.compile(r"(?<!\\)\|")
_DELIMITERS = re.compile(r"\|(?:[ \t]*:?-+:?[ \t]*\|)+$")
# HTML, and a code block that `units` does not see as GitHub does: each can show a row as it is written. ~keep
_AS_WRITTEN = re.compile(r"[\s>]*(?:<|(?:(?:[-+*]|\d{1,9}[.)])\s+)+(?:<|`{3}|~{3})|(?<=\s{4})(?:`{3}|~{3}))")
_INLINE_TAG = re.compile(r"</?(a|b|big|code|del|em|font|i|ins|kbd|mark|s|small|span|strong|sub|sup|tt|u|var)\b[^<>]*>")


@dataclass(frozen=True)
class Rule:
    name: str
    action: str
    pattern: re.Pattern[str]
    scope: str
    catch: list[str]
    leave: list[str]


@dataclass(frozen=True)
class Guard:
    rules: list[Rule]
    allowed: list[re.Pattern[str]]
    installs: list[re.Pattern[str]]


@dataclass
class Unit:
    """A code block with its fences, or one line outside a block with the lines that continue it."""

    first: int
    last: int
    # Each joined line, and whether a shell runs it: a comment in a code block does nothing. ~keep
    lines: list[tuple[str, bool]] = field(default_factory=list)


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
        if entry["action"] not in ACTIONS or (entry["action"] == "strip") != (scope == "text"):
            msg = f"unknown action, or a scope that does not fit it, in the rule: {entry['name']}"
            raise ValueError(msg)
        try:
            pattern = re.compile(expand(entry["pattern"], data.get("parts", {})))
        except (KeyError, RecursionError, re.error) as error:
            msg = f"bad pattern in the rule: {entry['name']}: {error!r}"
            raise ValueError(msg) from error
        if pattern.groups:
            msg = f"write each group as (?:...) in the rule: {entry['name']}"
            raise ValueError(msg)
        rules.append(Rule(entry["name"], entry["action"], pattern, scope, entry["catch"], entry["leave"]))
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
    line = re.sub(r"[\u00ad\u034f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]", "", line)
    return re.sub(r"(?<=\w)[`^](?=\w)", "", line)


def rendered(body: str) -> str:
    """About the text that a reader copies and a shell sees: no inline markup, entities, empty quotes or escapes."""
    return "\n".join(map(_rendered_line, body.split("\n")))


def _rendered_line(line: str) -> str:
    line = _INLINE_TAG.sub("", re.sub(r"<!--.{0,200}?-->", "", line, flags=re.IGNORECASE))
    if line.lstrip(" >").startswith("|"):
        # In a row of a table, this entity is a "|" in a cell. ~keep
        line = re.sub(r"&#0*124;|&#x0*7c;|&(vert|verbar);", r"\\|", line, flags=re.IGNORECASE)
    # An entity can be a line break. The number of lines stays, because a match is removed by its line numbers. ~keep
    line = re.sub(r"(?<=\w)\\(?=\w)", "", html.unescape(line).replace("\n", " "))
    # A shell reads `c''url` and `'s'h` as one word. ~keep
    return re.sub(r"(?<=\w)([\"'])(\w*)\1|([\"'])(\w+)\3(?=\w)", r"\2\4", line)


def table_rows(body: str) -> dict[int, int]:
    """The lines that GitHub shows as rows of a table, and the number of columns of the table."""
    rows: dict[int, int] = {}
    table = before = None
    for number, line in enumerate(body.split("\n")):
        if _AS_WRITTEN.match(line):
            break
        row = _ROW.match(line.rstrip())
        here = (row[1], len(_CELL.findall(row[2])) - 1) if row else None
        if here and table and here[0] == table[0]:
            rows[number] = table[1]
        elif row and here and here == before and _DELIMITERS.match(row[2]):
            table = here
            rows[number - 1] = rows[number] = here[1]
        else:
            table = None
        before = here
    return rows


def units(body: str, rows: dict[int, int]) -> Iterator[Unit]:
    """The code blocks of the text, and each line outside them, in lower case with single spaces."""
    fence, carry, quote, unit = "", "", 0, None
    for number, line in enumerate(re.sub(r"[ \t]+", " ", body.replace("\r", "")).lower().split("\n")):
        # A code block in a quote. ~keep
        raw = re.sub(r"^( ?>)+", "", line)
        depth = line[: len(line) - len(raw)].count(">")
        # The end of a quote ends the block in it. ~keep
        if fence and unit and depth < quote:
            unit.lines.append((carry, True))
            yield unit
            fence, carry, unit = "", "", None
        # "#>" ends a comment of PowerShell. ~keep
        blank, comment = not raw.strip(), re.match(r"\s*#(?!>)", raw) is not None
        # A shell skips empty lines and comments after a "|". ~keep
        waits = carry[-3:].rstrip().endswith("|")
        if (blank and (waits or not unit)) or (waits and fence and comment):
            continue
        mark = _FENCE.match(raw)
        if mark and not fence:
            if unit:
                unit.lines.append((carry, True))
                yield unit
            # A reader of the source sees what stands after the fence. "iex" alone is the shell of Elixir. ~keep
            after = raw[mark.end() :]
            unit = Unit(number, number, [(after, after.strip() != "iex")])
            fence, carry, quote = mark.group(1), "", depth
            continue
        unit = unit or Unit(number, number)
        unit.last = number
        if fence and mark and depth == quote and mark.group(1).startswith(fence) and not raw[mark.end() :].strip():
            unit.lines.append((carry, True))
            yield unit
            fence, carry, unit = "", "", None
            continue
        # A row is read cell by cell, unless a command goes on in it. GitHub drops the cells that are too many, so a
        # row that has them is read whole. ~keep
        if not fence and not carry and number in rows:
            cells = _CELL.split(raw)
            cells = cells if len(cells) - 2 <= rows[number] else [raw]
            yield from (Unit(number, number, [(cell.replace("\\|", "|"), True)]) for cell in cells)
            unit = None
            continue
        raw = raw if fence else raw.replace("\\|", "|")
        # A shell reads on after a "\" or "|" at the end of a line. ~keep
        if not comment and re.search(r"(\\|\|) ?$", raw):
            # The line alone can be the whole command. ~keep
            if not fence and not carry:
                yield Unit(number, number, [(raw, True)])
            carry += re.sub(r"\\ ?$", " ", raw)
            continue
        unit.lines.append((carry + raw, not (fence and comment)))
        carry = ""
        if not fence:
            yield unit
            unit = None
    if unit:
        unit.lines.append((carry, True))
        yield unit


def matches(body: str, guard: Guard, *actions: str) -> Iterator[tuple[Rule, Unit, list[str]]]:
    """Each rule of these actions that matches a unit of the text, as written or as rendered, and the matching text."""

    def mark(m: re.Match[str]) -> str:
        return " <install> " if is_allowed(m.group("address"), guard.allowed) else m.group(0)

    rules = [rule for rule in guard.rules if rule.action in actions and rule.scope != "text"]
    rows = table_rows(body)
    for text in (body, rendered(body)):
        done = -1
        for unit in units(text, rows):
            # What follows a line that is the whole command stays. ~keep
            if unit.first <= done < unit.last:
                continue
            seen = []
            for line, runs in unit.lines:
                # As written: a shell runs the `true` in "0123`true`4567" and leaves another address. ~keep
                for command in guard.installs:
                    line = command.sub(mark, line)
                seen.append((plain(line), runs))
            texts = {"line": [line for line, _ in seen], "block": ["\n".join(line for line, runs in seen if runs)]}
            for rule in rules:
                found = [part for part in texts[rule.scope] if rule.pattern.search(part)]
                if found:
                    done = unit.last
                    # One line of a block can be the whole command. ~keep
                    yield rule, unit, [line for line in texts["line"] if rule.pattern.search(line)] or found


def verdict(body: str, guard: Guard, *actions: str) -> str | None:
    """The name of the first rule that matches the text, or None. Without actions, every rule counts."""
    hidden = [r.name for r in guard.rules if r.scope == "text" and (not actions or r.action in actions)]
    if hidden and strip(body, guard) != body:
        return hidden[0]
    return next((rule.name for rule, *_ in matches(body, guard, *(actions or ACTIONS))), None)


def strip(text: str, guard: Guard) -> str:
    """The text without what the `strip` rules match."""
    before = None
    # What stands around a removed part can match when it comes together. ~keep
    while text != before:
        before = text
        for rule in guard.rules:
            if rule.action == "strip":
                text = rule.pattern.sub(lambda m: "".join(_LETTER.findall(m.group(0))), text)
    return text


def setters(body: str, commands: list[str]) -> set[int]:
    """The lines that set a variable which one of the commands has in the address of its download."""
    names = {name for text in commands for address in _FETCHED.findall(text) for name in _READS.findall(address)}
    return {n for n, line in enumerate(body.lower().split("\n")) if not names.isdisjoint(_SETS.findall(line))}


def fitted(text: str, before: str) -> str:
    """The text, cut to a length that GitHub takes: it took the text of before."""
    return text[: max(len(before), MAX_TEXT)]


def without_spans(lines: list[str], numbers: set[int], guard: Guard) -> dict[int, str]:
    """The lines of these numbers without the code spans that hold a command, when other words stay."""
    spans = [(n, m) for n in sorted(numbers) for m in _SPAN.finditer(lines[n])]
    # One line for each span. The marks keep a span from starting a block or going on in the next line. ~keep
    text = "\n".join(f"- {m.group(2)} ." for _, m in spans)
    left: dict[int, str] = {}
    for index in sorted({unit.first for _, unit, _ in matches(text, guard, "replace")}, reverse=True):
        n, m = spans[index]
        line = left.get(n, lines[n])
        left[n] = line[: m.start()] + SPAN_NOTE + line[m.end() :]
    return {n: line for n, line in left.items() if re.search(r"[^\W\d_]", line.replace(SPAN_NOTE, ""))}


def without_commands(text: str, guard: Guard, *, spans: bool) -> str:
    """The text with a note in place of its commands. With `spans`, a line can lose only its code spans."""
    found, lines = list(matches(text, guard, "replace")), text.split("\n")
    gone = {n for _, unit, _ in found for n in range(unit.first, unit.last + 1)}
    gone |= setters(text, [command for _, _, commands in found for command in commands])
    single = {unit.first for _, unit, _ in found if unit.first == unit.last}
    left = without_spans(lines, single, guard) if spans else {}
    gone -= left.keys()
    first = min(gone, default=None)
    kept = [f"\n{NOTE.format('comment')}\n" if n == first else left.get(n, line) for n, line in enumerate(lines)]
    kept = [line for n, line in enumerate(kept) if n not in gone or n == first]
    return "\n".join(kept).strip("\n") if gone else "\n".join(kept)


def clean(body: str, guard: Guard) -> str:
    """The text of a comment without its commands and its hidden characters. A note says what went."""
    text = strip(body, guard)
    if text != body:
        text = STRIPPED.format("comment") + "\n\n" + text
    # What is left can still match. ~keep
    for spans in (True, False):
        left = fitted(without_commands(text, guard, spans=spans), body)
        if left == body or not verdict(left, guard, "replace", "strip"):
            return left
    return NOTE.format("comment")


def gh(*args: str, data: dict[str, Any] | None = None, check: bool = True) -> str:
    """Runs `gh` and returns stdout. The data goes through stdin: a long text does not fit in an argument."""
    more = [] if data is None else ["--input", "-"]
    text = None if data is None else json.dumps(data)
    return subprocess.run(["gh", *args, *more], check=check, capture_output=True, text=True, input=text).stdout


def has_write_access(repo: str, login: str) -> bool:
    """Whether `login` can push to `repo`. An account that is gone cannot, and any other error fails the job."""
    try:
        permission = gh("api", f"repos/{repo}/collaborators/{login}/permission", "--jq", ".permission")
    except subprocess.CalledProcessError as error:
        if "HTTP 404" in error.stderr:
            return False
        raise
    return permission.strip() in TRUSTED_PERMISSIONS


def add_label(repo: str, number: str) -> None:
    # The documentation does not say what happens to a label that does not exist, so it is made first. This fails when
    # the label is there. ~keep
    data = {"name": LABEL, "color": "d93f0b", "description": "A person must look at a comment"}
    gh("api", "-X", "POST", f"repos/{repo}/labels", data=data, check=False)
    gh("api", "-X", "POST", f"repos/{repo}/issues/{number}/labels", data={"labels": [LABEL]})


def close_issue(repo: str, number: str, *, bad_title: bool) -> None:
    data = {"body": NOTE.format("issue"), "state": "closed", "state_reason": "not_planned"}
    if bad_title:
        data["title"] = "Removed"
    gh("api", "-X", "PATCH", f"repos/{repo}/issues/{number}", data=data)
    gh("api", "-X", "PUT", f"repos/{repo}/issues/{number}/lock", data={"lock_reason": "spam"})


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
    if subject["user"].get("type") == "Bot" or subject.get("author_association") == "OWNER":
        return
    # The author can change the text while the job waits, so the text of now counts. ~keep
    path = f"issues/comments/{comment['id']}" if comment else f"issues/{number}"
    try:
        now = json.loads(gh("api", f"repos/{repo}/{path}", "--jq", "{title, body}"))
    except subprocess.CalledProcessError as error:
        if "HTTP 404" in error.stderr:
            return
        raise
    title, body = now.get("title") or "", now.get("body") or ""
    clean_title = strip(title, guard)
    text = clean(body, guard) if comment else strip(body, guard)
    link = comment and verdict(text, guard, "label")
    command = not comment and verdict(f"{clean_title}\n{text}", guard, "replace")
    changed = (clean_title, text) != (title, body)
    # An edit by a person with write access can restore a text, so it starts nothing. ~keep
    people = dict.fromkeys([author, event["sender"]["login"]])
    if not (changed or link or command) or any(has_write_access(repo, login) for login in people):
        return
    # The log is public, so it names no rule and no text. ~keep
    print(f"Acted on: {kind} on #{number}")
    if command:
        close_issue(repo, number, bad_title=bool(verdict(clean_title, guard, "replace")))
    elif changed and comment:
        gh("api", "-X", "PATCH", f"repos/{repo}/{path}", data={"body": text})
    elif changed:
        text = STRIPPED.format("issue") + f"\n\n{text}"
        data = {"title": clean_title or "Removed", "body": fitted(text, body)}
        gh("api", "-X", "PATCH", f"repos/{repo}/{path}", data=data)
    if link:
        add_label(repo, number)


if __name__ == "__main__":
    main()
