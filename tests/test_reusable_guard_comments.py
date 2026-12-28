"""The shared comment guard starts a runner only for a text whose author is not known to be trusted."""

import re
from pathlib import Path

import pytest
import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/reusable-guard-comments.yml"
TOKEN = re.compile(r"\s*(?:(?P<text>'[^']*')|(?P<sign>==|&&|\|\||[!()])|(?P<name>[a-z_]+(?:\.[a-z_]+)*))")
SIGNS = {"==": "==", "&&": " and ", "||": " or ", "!": " not ", "(": "(", ")": ")"}


def workflow():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def lookup(name, github):
    value = {"github": github}
    for key in name.split("."):
        value = value.get(key) if isinstance(value, dict) else None
    return value.lower() if isinstance(value, str) else value


def starts(event_name, event):
    """Evaluate the condition of the job. GitHub compares texts without case, and a missing value is null."""
    condition = workflow()["jobs"]["guard"]["if"].strip()
    github, python, end = {"event_name": event_name, "event": event}, "", 0
    while end < len(condition):
        token = TOKEN.match(condition, end)
        assert token, f"unknown part of the condition: {condition[end:]}"
        end = token.end()
        if token["sign"]:
            python += SIGNS[token["sign"]]
        else:
            python += repr(token["text"][1:-1].lower() if token["text"] else lookup(token["name"], github))
    return eval(python, {"__builtins__": {}})


def text(association, kind="User"):
    return {"id": 2, "user": {"login": "someone", "type": kind}, "author_association": association}


def event(issue, comment=None, sender="User"):
    return {"issue": issue, "sender": {"id": 3, "type": sender}} | ({"comment": comment} if comment else {})


OUTSIDERS = [
    "NONE",
    "CONTRIBUTOR",
    "FIRST_TIME_CONTRIBUTOR",
    "FIRST_TIMER",
    "COLLABORATOR",
    "MANNEQUIN",
    "NEW",
    "",
    None,
]
TRUSTED = [("OWNER", "User"), ("MEMBER", "User"), ("NONE", "Bot"), ("CONTRIBUTOR", "Bot")]


@pytest.mark.parametrize("association", OUTSIDERS)
@pytest.mark.parametrize("issue_author", ["NONE", "MEMBER"])
def test_a_comment_by_anyone_else_starts_the_guard(association, issue_author):
    assert starts("issue_comment", event(text(issue_author), text(association)))


@pytest.mark.parametrize("association", OUTSIDERS)
def test_an_issue_by_anyone_else_starts_the_guard(association):
    assert starts("issues", event(text(association)))


@pytest.mark.parametrize(("association", "kind"), TRUSTED)
@pytest.mark.parametrize("issue_author", ["NONE", "MEMBER"])
def test_a_comment_by_a_bot_or_a_maintainer_starts_no_runner(association, kind, issue_author):
    assert not starts("issue_comment", event(text(issue_author), text(association, kind)))


@pytest.mark.parametrize(("association", "kind"), TRUSTED)
def test_an_issue_by_a_bot_or_a_maintainer_starts_no_runner(association, kind):
    assert not starts("issues", event(text(association, kind)))


@pytest.mark.parametrize("trusted", [text("MEMBER"), text("NONE", "Bot")])
def test_a_comment_on_a_pull_request_goes_by_its_own_author(trusted):
    pull = trusted | {"pull_request": {"url": "https://example.invalid"}}
    assert starts("issue_comment", event(pull, text("NONE")))
    assert not starts("issue_comment", event(pull, trusted))


def test_an_edit_by_a_bot_does_not_hide_the_text_of_an_outsider():
    assert starts("issue_comment", event(text("MEMBER"), text("NONE"), sender="Bot"))
    assert starts("issues", event(text("NONE"), sender="Bot"))


@pytest.mark.parametrize("comment", [{"id": 2}, {"id": 2, "user": None, "author_association": None}])
@pytest.mark.parametrize("issue", [text("MEMBER"), text("NONE", "Bot")])
def test_a_comment_without_an_author_does_not_count_as_one_by_the_author_of_the_issue(comment, issue):
    assert starts("issue_comment", event(issue, comment))


@pytest.mark.parametrize(
    ("name", "payload"), [("issues", {}), ("issue_comment", {}), ("discussion", event(text("MEMBER")))]
)
def test_an_event_of_another_form_starts_the_guard(name, payload):
    assert starts(name, payload)


def test_a_skipped_run_waits_for_no_other_run():
    document = workflow()
    assert "concurrency" not in document, "a group of the workflow holds a run before its job is skipped"
    concurrency = document["jobs"]["guard"]["concurrency"]
    assert concurrency["cancel-in-progress"] is False
    for part in ("github.event.comment.id || github.event.issue.id", "github.event.sender.id"):
        assert part in concurrency["group"]


def test_the_job_has_a_time_limit_no_checkout_and_only_two_permissions():
    document = workflow()
    job = document["jobs"]["guard"]
    assert document["permissions"] == {}
    assert job["permissions"] == {"issues": "write", "pull-requests": "write"}
    assert job["timeout-minutes"] == 5
    assert [step["uses"] for step in job["steps"]] == [
        "xberg-io/actions/setup-mise@v1",
        "xberg-io/actions/guard-comments@v1",
    ]
    assert job["steps"][1]["with"] == {"allowed-addresses": "${{ inputs.allowed-addresses }}"}
