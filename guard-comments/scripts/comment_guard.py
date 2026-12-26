"""Finds commands in a text that download code and run it in one step.

Adapted from the comment guard of Gentleman-Programming/gentle-ai (MIT, see ATTRIBUTIONS.md).
The text is only read: no command in it runs and no address in it is opened.
"""

from __future__ import annotations

import html
import re
import unicodedata
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Collection, Iterator

# Official installers, without the scheme. The whole host and path must match. ~keep
ALLOWED = frozenset(
    {
        "raw.githubusercontent.com/homebrew/install/head/install.sh",
        "raw.githubusercontent.com/homebrew/install/head/uninstall.sh",
        "sh.rustup.rs",
        "astral.sh/uv/install.sh",
        "astral.sh/uv/install.ps1",
        "mise.run",
        "mise.run/bash",
        "mise.run/fish",
        "mise.run/powershell",
        "mise.run/zsh",
        "mise.jdx.dev/install.sh",
        "get.pnpm.io/install.sh",
        "get.pnpm.io/install.ps1",
        "bun.sh/install",
        "bun.sh/install.ps1",
        "bun.com/install",
        "bun.com/install.ps1",
        "get.scoop.sh",
        "ollama.com/install.sh",
        "ollama.com/install.ps1",
        "claude.ai/install.sh",
        "claude.ai/install.ps1",
        "opencode.ai/install",
        "opencode.ai/v2/install",
        "getcomposer.org/installer",
    }
)

# "hxxps://" is how people quote a dangerous address on purpose, and no tool opens it. ~keep
_URL = re.compile(r"(?<![a-z0-9+.-])(?!hxxps?:)[a-z][a-z0-9+.-]{0,20}://[a-z0-9\[][^\s\"'`<>)|;]*")
# An address written without its scheme, as in "irm get.scoop.sh". ~keep
_BARE = re.compile(
    r"(?<![\w./:@=-])([a-z0-9][a-z0-9-]*(\.[a-z0-9-]+)*\.[a-z]{2,}|\d{1,3}(\.\d{1,3}){3}|\d{8,10})"
    r"(:\d+)?(/[^\s\"'`<>)|;]*)?"
)
_FETCH_NAME = r"(irm|iwr|invoke-restmethod|invoke-webrequest|curl|wget|start-bitstransfer)(\.exe)?(?![\w-])"
_FETCH = re.compile(
    r"(?<![\w.-])"
    + _FETCH_NAME
    + r"|downloadstring|downloadfile|downloaddata|getstringasync|openread|net\.webrequest|xmlhttp"
)
# An address put together when the command runs: a variable, "{0}.{1}" -f ..., 'a' + 'b'. ~keep
_DYNAMIC = re.compile(r"\$|%\w+%|\{\d\}|[\"')]\s?-f\s|-join|\[char\]|[\"']\s?\+")
# Arguments longer than any honest quote are not read: they count as a download. ~keep
LONGEST = 1000

_IEX = r"(iex|invoke-expression)"
_PS_RUN = re.compile(
    r"(?<![\w.-])" + _IEX + r"(?![\w-])|\[scriptblock\]::create|invokescript|\|\s?[&.]\s?[(\"'$]|(?<![\w&])&\s?\(\s?\$"
)
# The prompt and the start command of the Elixir shell, which is also called iex. ~keep
_ELIXIR = re.compile(r"^[ >$]*iex(\(\d+\)> ?|> | -s mix\b)")

_OPTS = r"(\s+-\w+){0,20}"
# The bound keeps a text such as "a/a/a/" from a run time that grows with its square. ~keep
_PATH = r"([\w.:\\/-]{0,200}[\\/])?"
_BEFORE = r"((sudo|doas|exec|nohup|command|xargs)(\s+-u\s+\w+|\s+-\w+){0,8}\s+){0,3}"
_VARS = r"([a-z_]\w{0,60}=\S{0,200}\s+){0,8}"
_SHELL = r"((ba|z|da|k|fi|a|c|tc)?sh|pwsh|powershell|cmd)(\.exe)?"
# An interpreter with its own program (`python3 -u -c ...`, `node parse.js`) reads the download as data. ~keep
_SH_RUN = (
    r"[\"'({]{0,2}\s?" + _BEFORE + _VARS + _PATH + r"(env\s+" + _VARS + _PATH + r")?"
    r"(" + _SHELL + r"|\$\{?(shell|0)\b\}?|(python[0-9.]*|node|perl|ruby|php)(\.exe)?"
    r"(?!" + _OPTS + r"\s+(-[cmenrp]|-[nlpa]{1,3}e|--eval)\b)"
    r"(?!" + _OPTS + r"\s+[\"']?[\w./-]+\.(py|js|mjs|pl|rb|php)\b))(?![\w.-])"
)
_PIPE = r"((?<!\|)\|&?(?!\|)|>\()\s*"
_SH_FETCH = r"(?<![\w.-])(curl|wget)(\.exe)?(?![\w-])"
_PIPED = re.compile(_PIPE + _SH_RUN + r"|\|[^|]*\b(exec|eval)\s?\(")
_SUBSHELL = re.compile(
    r"((ba|z|da|k)?sh|source|eval|\.)\s+(-\w*c\s+|<\s*)?[\"']?(<|\$)\(\s*(sudo\s+)?"
    + _SH_FETCH
    + r"|((ba|z|da|k)?sh\s+-\w*c|source|eval)\s+[\"']?`\s?"
    + _SH_FETCH
)

_SCRIPT_URL = r"([a-z]+://|(java|vb)script:|\$|%\w+%)"
# Each part is searched after the end of the part before it, so one rule reads a line once. ~keep
RULES = [
    (
        "runs an encoded PowerShell command",
        r"(powershell|pwsh)(\.exe)?\b",
        r"\s[-/]e(c|n|nc|nco\w*)?\s+[\"']?([a-z0-9+/=]{16,}|\$)",
    ),
    ("runs a remote script with mshta", r"\bmshta(\.exe)?[\"']?\s+[\"'(]{0,3}" + _SCRIPT_URL),
    ("runs a remote script with regsvr32", r"\bregsvr32(\.exe)?\b", r"/i:\s*[\"']?https?:"),
    (
        "runs a remote library with rundll32",
        r"\brundll32(\.exe)?[\"']?\s+[\"']?((java|vb)script:|https?://|\\\\[\w.-]+[\\@])",
    ),
    ("downloads with certutil", r"\bcertutil(\.exe)?\b", r"[-/](urlcache|verifyctl)\b", r"[a-z]://|\$|%\w+%"),
    ("downloads with bitsadmin", r"\bbitsadmin(\.exe)?\b", r"[-/](transfer|addfile)\b", r"[a-z]://|\$|%\w+%"),
    ("installs a remote package with msiexec", r"\bmsiexec(\.exe)?\b", r"[-/](i|package)\s+[\"']?https?:"),
    (
        "runs a decoded payload",
        r"base64\s+(-d|--decode)\b[^\n|]{0,200}(\|[^\n|]{0,200}){0,4}\|\s*"
        + _SH_RUN
        + r"|((ba|z|da|k)?sh\s+-c|eval)\s+[\"']?\$\([^)\n]{0,2000}base64\s+(-d|--decode)\b",
    ),
    (
        "runs a command with a hidden name",
        r"(?<![\w&])[&.]\s?\(\s?[\"'][^\"'\n\\/]{0,80}[\"']\s?(-f\b|-join\b|-replace\b|\.replace\b|\+)",
    ),
]
_RULES = [(name, [re.compile(part) for part in parts]) for name, *parts in RULES]

# The whole of an honest install command: a download straight into a shell, with nothing between them and nothing
# at the end. "irm <allowed> | % { $_ -replace ... } | iex" downloads from an allowed address and runs other code. ~keep
_A = r"(?P<q>[\"']?)(?P<addr>(https://)?[a-z0-9][a-z0-9._/-]*)(?P=q)"
_FLAGS = r"( (-[fsl#q]+|-q?o ?-|--proto '?=https'?|--tlsv1\.[23]|--fail|--silent|--show-error|--location)){0,8}"
_CURL = r"(curl|wget)(\.exe)?" + _FLAGS + " " + _A + _FLAGS
_IRM = r"(irm|iwr|invoke-restmethod|invoke-webrequest)( -useb(asicparsing)?| -uri){0,2} " + _A
_IRM += r"( -useb(asicparsing)?)?"
_ENV = r"(env )?([a-z_]{1,60}=[\"']?([\w./${}-]|:(?!//)){0,200}[\"']? ){0,6}"
_DONE = r"(?![\w-])(?!\.\w)(?! ?[-+|\[])(?! ?\d?<(?!/[a-z]{1,10}>))"
SAFE = [
    re.compile(r"(?<![\w.-])" + command + _DONE)
    for command in (
        _CURL + r" ?\| ?(sudo )?" + _ENV + r"(/bin/)?(ba|z|fi)?sh( -s( --( --?[a-z][\w=.-]*)+)?| -)?",
        _CURL + r" ?\| ?(sudo )?php( --( --?[a-z][\w=.-]*)+)?",
        r"(/bin/)?(ba|z)?sh -c \"\$\(" + _CURL + r"\)\"",
        r"(/bin/)?(ba|z)?sh <\(" + _CURL + r"\)",
        _IRM + r" ?\| ?" + _IEX,
        _IEX + r" ?\(" + _IRM + r"\)",
        _IEX + r" \"& ?\{ ?\$\(" + _IRM + r"\) ?\}( -[a-z]+)*\"",
        r"& ?\(\[scriptblock\]::create\(\(" + _IRM + r"\)\)\)",
    )
]
# An environment variable that points an official installer at another server. A proxy is not one. ~keep
_REDIRECT = re.compile(
    r"(?<![\w&?.-])(?!(\$env:)?(https?|all|no)_proxy\b)"
    r"(\$env:\w{1,60}\s?=\s?|(export|set)\s\w{1,60}=|[a-z][a-z0-9]{0,30}_\w{0,60}=)[\"']?[a-z]{2,10}://"
)

# These read the whole text as one line, so each one names the command, not only its words. ~keep
_SPLIT = re.compile(
    r"(?<![\w.-])" + _FETCH_NAME + r"(?P<args>(\s[^\s|]{1,400}){1,12})\s?\|\s?(" + _IEX + r"(?![\w-])|" + _SH_RUN + r")"
    r"|(?<![\w.-])" + _IEX + r"\s?[(\"'$&{ ]{1,6}" + _FETCH_NAME + r"(?P<inner>(\s[^\s|]{1,400}){1,2})"
)
_FETCHED_VAR = re.compile(r"(?<![\w-])(\w{1,60})\s?=\s?[\"'(&$]{0,4}\s?" + _FETCH_NAME)
_RUN_VAR = re.compile(
    r"(" + _IEX + r"|eval|(ba|z|da|k)?sh -c)\s?[\"'(]{0,3}\$\{?(?P<a>\w{1,60})"
    r"|\$\{?(?P<b>\w{1,60})\}?[\"')]{0,3}\s?\|\s?(" + _IEX + r"(?![\w-])|" + _SH_RUN + r")"
)

_HIDDEN_CHARS = re.compile(r"[\u00ad\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufe00-\ufe0f\ufeff]")
# Curly quotes, long dashes and the line separator. ~keep
_TYPOGRAPHY = str.maketrans("\u2018\u2019\u201a\u201c\u201d\u201e\u2013\u2014\u2015\u2028", "'''\"\"\"---\n")
# The digit limits are those of CommonMark. Python refuses to convert a number with thousands of digits. ~keep
_ENTITY = re.compile(r"&(#\d{1,7}|#[xX][0-9a-fA-F]{1,6}|[a-zA-Z][a-zA-Z0-9]{1,31});")
_LINE_BREAK = re.compile(r"<br ?/?>", re.IGNORECASE)
_TAG = re.compile(r"</?[a-zA-Z][a-zA-Z0-9-]{0,30}(\s[^<>]{0,500})?/?>")
_JOINED = re.compile(r"[\"'] ?\+ ?[\"']|(?<=\w)[\"'\\*]{1,4}(?=\w)")
_FENCE = re.compile(r"(`{3,}|~{3,})")


def canonical(text: str) -> str:
    """The text with one form for each space, quote, dash and letter."""
    text = unicodedata.normalize("NFKC", _HIDDEN_CHARS.sub("", text).translate(_TYPOGRAPHY)).translate(_TYPOGRAPHY)
    return re.sub(r"[^\S\n]+", " ", text.replace("\\|", "|")).lower()


def without_comments(text: str) -> str:
    """The text without its HTML comments."""
    kept, start = [], 0
    while (opening := text.find("<!--", start)) >= 0:
        kept.append(text[start:opening])
        end = text.find("-->", opening + 4)
        if end < 0:
            return "".join(kept) + text[opening:]
        start = end + 3
    return "".join(kept) + text[start:]


def readings(body: str) -> Iterator[str]:
    """The text as written, as a page shows it, and with the parts of a split name joined."""
    written = canonical(body)
    yield written
    shown = _TAG.sub("", _LINE_BREAK.sub("\n", without_comments(body)))
    shown = canonical(_ENTITY.sub(lambda m: html.unescape(m.group(0)), shown))
    if shown != written:
        yield shown
    joined = _JOINED.sub("", shown)
    if joined != shown:
        yield joined


def plain(line: str) -> str:
    """Without a backtick or caret that escapes a letter, and without the prompt of the Elixir shell."""
    return re.sub(r"(?<=\w)(`(?=\w)|\^(?=[\w.]))", "", _ELIXIR.sub("", line))


def has_address(args: str) -> bool:
    return bool(_URL.search(args) or _BARE.search(args) or _DYNAMIC.search(args))


def downloads(line: str) -> bool:
    """Whether a download command in the line names something to download."""
    for m in _FETCH.finditer(line):
        end = line.find("|", m.end(), m.end() + LONGEST + 1)
        if end < 0:
            end = len(line)
        if end - m.end() > LONGEST or has_address(line[m.end() : end]):
            return True
    return False


def matches(line: str, parts: list[re.Pattern[str]]) -> bool:
    """Whether the parts of a rule follow each other in the line."""
    position = 0
    for part in parts:
        m = part.search(line, position)
        if not m:
            return False
        position = m.end()
    return True


def judge(line: str) -> str | None:
    """Why `line` downloads and runs something; None when it doesn't."""
    reason = next((name for name, parts in _RULES if matches(line, parts)), None)
    if reason:
        return reason
    if _PS_RUN.search(line) and "frombase64string" in line:
        return "decodes a hidden script and runs it with PowerShell"
    if not downloads(line):
        return None
    if _PS_RUN.search(line):
        return "downloads a script and runs it with PowerShell"
    fetch = re.search(_SH_FETCH, line)
    if fetch and _PIPED.search(line, fetch.end()):
        return "pipes a download into a shell"
    return "runs the output of a download" if _SUBSHELL.search(line) else None


def judge_split(text: str) -> str | None:
    """Why a command that goes over several lines downloads and runs something; None when it doesn't."""
    if any(has_address(m.group("args") or m.group("inner")) for m in _SPLIT.finditer(text)):
        return "downloads a script and runs it"
    fetched = {m.group(1) for m in _FETCHED_VAR.finditer(text)}
    if any((m.group("a") or m.group("b")) in fetched for m in _RUN_VAR.finditer(text)):
        return "downloads a script into a variable and runs it"
    return None


def logical_lines(text: str) -> Iterator[tuple[str, bool]]:
    """Each line, joined with the lines that continue it, and whether it is in a code block."""
    fence, carry = "", []
    for quoted in text.split("\n"):
        raw = quoted.lstrip(" >")
        m = _FENCE.match(raw)
        mark, rest = (m.group(1), raw[m.end() :]) if m else ("", "")
        edge = mark.startswith(fence) and not rest.strip() if fence else bool(mark) and "`" not in rest
        comment = raw.startswith("#")
        if edge:
            yield "".join(carry), bool(fence)
            carry, fence = [], "" if fence else mark
            yield rest, False
            continue
        goes_on = re.search(r"(\\|\||\(| `) ?$", raw)
        if goes_on and not comment and (fence or not raw.startswith("|")):
            carry.append(raw[: goes_on.start()].rstrip() + " " if goes_on.group(1) in ("\\", " `") else raw)
            continue
        yield "".join(carry) + raw, bool(fence)
        carry = []
    yield "".join(carry), bool(fence)


def judge_reading(text: str, allowed: Collection[str]) -> str | None:
    """Why one reading of a text is a download-and-run command; None when it isn't."""
    installs = False

    def blank(m: re.Match[str]) -> str:
        nonlocal installs
        address = m.group("addr").removeprefix("https://").rstrip(".,")
        if address.partition("/")[2] == "":
            address = address.rstrip("/")
        if address not in allowed:
            return m.group(0)
        installs = True
        return " "

    ran = fetched = False
    for whole, in_block in logical_lines(text):
        # As written: a shell runs the `true` in "0123`true`4567" and leaves another address. ~keep
        rest = whole
        for rx in SAFE:
            rest = rx.sub(blank, rest)
        line = plain(rest)
        reason = judge(line)
        if reason:
            return reason
        # In a code block a script can download on one line and run it on another. Comment lines run nothing. ~keep
        if not in_block:
            ran = fetched = False
        elif not line.startswith("#"):
            ran, fetched = ran or bool(_PS_RUN.search(line)), fetched or downloads(line)
            if ran and fetched:
                return "downloads a script and runs it with PowerShell"
    flat = re.sub(r"\s+", " ", text)
    for rx in SAFE:
        flat = rx.sub(blank, flat)
    if installs and _REDIRECT.search(flat):
        return "points an installer at another address"
    return judge_split(plain(flat))


def verdict(body: str, extra: Collection[str] = ()) -> str | None:
    """Why `body` has a download-and-run command; None when it hasn't. `extra` adds allowed addresses."""
    allowed = ALLOWED.union(extra)
    return next((reason for text in readings(body) if (reason := judge_reading(text, allowed))), None)


def blocks(body: str) -> list[str]:
    """The code blocks and paragraphs of a text. Joined, they are the text."""
    parts, fence, after_blank = [""], "", False
    for line in body.splitlines(keepends=True):
        text = line.lstrip(" \t>")
        m = _FENCE.match(text)
        if fence:
            parts[-1] += line
            if m and m.group(1).startswith(fence) and not text[m.end() :].strip():
                fence = ""
                parts.append("")
            continue
        if m and "`" not in text[m.end() :]:
            fence = m.group(1)
            parts.append(line)
            continue
        if after_blank and text.strip():
            parts.append("")
        parts[-1] += line
        after_blank = not text.strip()
    return [part for part in parts if part]
