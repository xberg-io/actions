"""The governance steps act on their own comments and print commit subjects as text."""

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

_WORKFLOWS = Path(__file__).resolve().parents[1] / ".github/workflows"
_MARKER = "<!-- xberg-title-convention -->"


def _script(workflow: str, job: str, step: str) -> str:
    steps = yaml.safe_load((_WORKFLOWS / workflow).read_text())["jobs"][job]["steps"]
    return next(item["run"] for item in steps if item.get("name") == step)


def _run(script: str, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        cwd=cwd,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        check=False,
    )


def _stub_gh(folder: Path, body: str) -> dict[str, str]:
    """Put a gh on PATH that logs each call and then runs ``body``."""
    gh = folder / "gh"
    gh.write_text(f'#!/usr/bin/env bash\nprintf "%s\\0" "$*" >> "$GH_CALLS"\n{body}\n')
    gh.chmod(0o755)
    return {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}", "GH_CALLS": str(folder / "gh-calls")}


def _calls(folder: Path) -> list[str]:
    return (folder / "gh-calls").read_text().split("\0")[:-1]


def _comment(comment_id: int, login: str) -> dict:
    return {"id": comment_id, "user": {"login": login}, "body": f"{_MARKER}\ntext"}


_TITLE_STEPS = [
    ("reusable-validate-pr.yml", "validate-pr-title", "Check conventional commit format", "PR", "pr"),
    ("reusable-validate-issues.yml", "validate-issue-title", "Check title format", "ISSUE", "issue"),
]


@pytest.mark.parametrize("workflow,job,step,prefix,noun", _TITLE_STEPS)
@pytest.mark.parametrize(
    "pages,patched",
    [
        pytest.param([[_comment(7, "someone")]], None, id="other-only"),
        pytest.param([[_comment(7, "someone"), _comment(42, "github-actions[bot]")]], 42, id="own-on-page-1"),
        pytest.param([[_comment(7, "someone")], [_comment(42, "github-actions[bot]")]], 42, id="own-on-page-2"),
        pytest.param([[_comment(n, "github-actions[bot]")] for n in (42, 43)], 42, id="own-on-both-pages"),
    ],
)
def test_title_check_updates_only_a_comment_of_the_actions_bot(
    tmp_path, workflow, job, step, prefix, noun, pages, patched
):
    for number, comments in enumerate(pages, start=1):
        (tmp_path / f"page-{number}.json").write_text(json.dumps(comments))
    # ~keep As gh does: the filter runs once for each page, and without --paginate only the first page is read.
    env = _stub_gh(
        tmp_path,
        "pages=1 filter=\n"
        'for argument in "$@"; do if [ "$argument" = --paginate ]; then pages="*"; fi; done\n'
        'while [ $# -gt 0 ]; do if [ "$1" = --jq ]; then filter=$2; fi; shift; done\n'
        f'if [ -n "$filter" ]; then for page in "{tmp_path}"/page-$pages.json; do jq -r "$filter" "$page"; done; fi',
    )
    env |= {
        f"{prefix}_TITLE": "add feature",
        f"{prefix}_URL": "https://github.com/example/project/1",
        f"{prefix}_NUMBER": "1",
        "AUTHOR_ASSOCIATION": "NONE",
        "REPO": "example/project",
        "GITHUB_OUTPUT": str(tmp_path / "output"),
    }

    result = _run(_script(workflow, job, step), tmp_path, env)

    assert result.returncode == 0, result.stdout + result.stderr
    writes = [call for call in _calls(tmp_path) if "-X PATCH" in call or call.startswith(f"{noun} comment ")]
    assert len(writes) == 1
    update = f"api repos/example/project/issues/comments/{patched} -X PATCH"
    assert writes[0].startswith(f"{noun} comment " if patched is None else update)


@pytest.mark.parametrize("workflow,job,step,prefix,noun", _TITLE_STEPS)
@pytest.mark.parametrize(
    "title,printed",
    [
        ("add ##[add-mask]feature", "Got: add ## [add-mask]feature"),
        ("add\r::add-mask::feature", "Got: add ::add-mask::feature"),
    ],
)
def test_title_check_prints_a_refused_title_as_text_on_one_line(
    tmp_path, workflow, job, step, prefix, noun, title, printed
):
    env = {
        f"{prefix}_TITLE": title,
        f"{prefix}_URL": f"https://github.com/example/project/{noun}/1",
        "AUTHOR_ASSOCIATION": "MEMBER",
        "GITHUB_OUTPUT": str(tmp_path / "output"),
    }

    result = _run(_script(workflow, job, step), tmp_path, env)

    assert result.returncode == 1, result.stdout + result.stderr
    assert result.stdout.splitlines()[-2:] == ["", printed]


def test_commit_check_prints_each_subject_as_text_on_one_line(tmp_path):
    env = {
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
    }

    def git(*args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=tmp_path, env={**os.environ, **env}, capture_output=True, text=True, check=True
        )
        return result.stdout.strip()

    def commit(subject: str, sign: str) -> str:
        (tmp_path / "message").write_bytes(f"{subject}\n\n{sign}\n".encode())
        git("commit", "-q", "--allow-empty", "-F", "message")
        return git("rev-parse", "HEAD")

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "base")
    base = git("rev-parse", "HEAD")
    trailer, footer = "Co-Authored-By: Claude <c@example.invalid>", "Generated with Claude"
    subjects = [
        (r"feat: a\n::add-mask::b", trailer, r"feat: a\n::add-mask::b"),
        ("feat: c\r::add-mask::d", trailer, "feat: c ::add-mask::d"),
        ("feat: e ##[add-mask]f", trailer, "feat: e ## [add-mask]f"),
        (r"feat: g\n::add-mask::h", footer, r"feat: g\n::add-mask::h"),
        ("feat: i ##[add-mask]j", footer, "feat: i ## [add-mask]j"),
    ]
    printed = [f"  {commit(subject, sign)}: {text}" for subject, sign, text in subjects]
    env |= {"BASE_SHA": base, "HEAD_SHA": git("rev-parse", "HEAD")}
    script = _script("reusable-validate-pr.yml", "validate-commits", "Check for AI attribution")

    result = _run(script, tmp_path, env)

    assert result.returncode == 1, result.stdout + result.stderr
    listed = result.stdout.split("Offending commits:\n")[1]
    assert listed.splitlines() == ["", *reversed(printed)]


def _pull(number: int, owner: str, base: str) -> dict:
    return {"number": number, "head": f"{owner}:ci/actions-bump", "base": base}


@pytest.mark.parametrize("base", ["main", "release/1.x+a&b#c"])
@pytest.mark.parametrize(
    "owners,opens",
    [
        pytest.param(["someone"], True, id="fork-only"),
        pytest.param(["someone", "example"], False, id="fork-and-own"),
        pytest.param(["someone"] * 1000 + ["example"], False, id="own-after-1000-forks"),
    ],
)
def test_bump_takes_no_pull_request_of_a_fork_for_its_own(tmp_path, base, owners, opens):
    pulls = [_pull(number, owner, base) for number, owner in enumerate(owners, start=1)]
    (tmp_path / "pulls.json").write_text(json.dumps(pulls))
    # ~keep As GitHub does: the server filters by the fields of the query and then gives one page of 30.
    env = _stub_gh(
        tmp_path,
        'if [ "$1" = api ] && [ "$2 $3" = "--method GET" ]; then\n'
        "  while [ $# -gt 0 ]; do\n"
        '    case "$1" in\n'
        '      -f) case "$2" in head=*) head=${2#head=} ;; base=*) base=${2#base=} ;; esac ;;\n'
        "      --jq) filter=$2 ;;\n"
        "    esac\n"
        "    shift\n"
        "  done\n"
        '  jq --arg head "$head" --arg base "$base" \'[.[] | select(.head == $head and .base == $base)][:30]\' '
        f'"{tmp_path}/pulls.json" | jq -r "$filter"\n'
        "fi",
    )
    git = tmp_path / "git"
    git.write_text("#!/usr/bin/env bash\n")
    git.chmod(0o755)
    env |= {"BRANCH": "ci/actions-bump", "DEFAULT_BRANCH": base, "COMMIT_MESSAGE": "ci: bump"}
    env |= {"GITHUB_REPOSITORY": "example/project", "GITHUB_REPOSITORY_OWNER": "example"}
    script = _script("reusable-actions-bump.yml", "bump", "Open or refresh the pull request")

    result = _run(script, tmp_path, env)

    assert result.returncode == 0, result.stdout + result.stderr
    assert any(call.startswith("pr create ") for call in _calls(tmp_path)) is opens
    if not opens:
        assert f"Refreshed pull request #{len(owners)}." in result.stdout
