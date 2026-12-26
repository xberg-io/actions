# guard-comments

Replace a command that downloads and runs code when a stranger posts it in a comment, an issue or a pull request.

Such a command is a common way to spread malware: a comment claims to fix the problem in the issue and gives one line
to paste. A person can paste it, and a coding agent that reads the issue can run it. GitHub keeps the full text of a
hidden comment in its API, so this action also replaces the text.

The block that holds the command becomes a notice. A comment is then hidden, and the thread gets a label. The job
summary names the author, the link and the rule. The action does not delete, close, lock, block or report.

## Usage

Copy this workflow to `.github/workflows/guard-comments.yaml` on the default branch:

```yaml
name: Guard Comments

on:
  issues:
    types: [opened, edited]
  issue_comment:
    types: [created, edited]
  pull_request_target:
    types: [opened, edited]
  pull_request_review_comment:
    types: [created, edited]

permissions: {}

jobs:
  guard:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      issues: write
      pull-requests: write
    steps:
      - uses: xberg-io/actions/guard-comments@v1
        with:
          allowed-addresses: |
            https://example.com/install.sh
```

`pull_request_target` gives the job a token that can write. That is safe here because the job checks out no code. Do
not add a checkout step to this job.

## Inputs

| Name                | Required | Default               | Description                                                                                   |
| ------------------- | -------- | --------------------- | --------------------------------------------------------------------------------------------- |
| `allowed-addresses` | no       | `""`                  | Addresses that an install command can download from, one `https://` address on each line.     |
| `trusted-bots`      | no       | `""`                  | Logins to leave alone, one on each line, for example `my-app[bot]`. The whole login must match. |
| `label`             | no       | `suspicious-command`  | Label for the thread. An empty value adds no label.                                           |
| `dry-run`           | no       | `false`               | Report a command and change nothing.                                                          |
| `token`             | no       | `${{ github.token }}` | Token with `issues: write` and `pull-requests: write`.                                        |

## Outputs

| Name     | Description                                                          |
| -------- | -------------------------------------------------------------------- |
| `result` | `clean`, `trusted`, `replaced`, `dry-run` or `failed`.               |
| `rule`   | The rule that matched. Empty when nothing matched.                   |
| `author` | Login of the author of the command. Empty when nothing matched.      |
| `url`    | Link to the comment, issue or pull request. Empty when nothing matched. |

## What it finds

- PowerShell: a web request that goes into `iex` or `Invoke-Expression`, also when the address is built from pieces, and
  encoded commands.
- Shell: `curl` or `wget` into a shell or an interpreter, and a decoded payload that goes into a shell.
- Windows tools that fetch code: `mshta`, `regsvr32`, `rundll32`, `certutil`, `bitsadmin` and `msiexec`.

## Allowed addresses

The built-in list has the official installers of rustup, uv, Homebrew, mise, pnpm, Bun, Scoop, Composer, Ollama, Claude
Code and opencode. Use `allowed-addresses` to add the installer of your own project.

The whole host and path must match, and upper and lower case are equal. An allowed address does not cover a longer path,
another version or a second command in the same text.

## Who is checked

An author with the association `OWNER`, `MEMBER`, `COLLABORATOR`, `CONTRIBUTOR` or `MANNEQUIN` is left alone, and so is
an author with write access. Every other author is checked.

These bots are left alone: `chatgpt-codex-connector[bot]`, `coderabbitai[bot]`, `dependabot[bot]`,
`github-actions[bot]` and `renovate[bot]`.

A comment that quotes a working command as a warning is also replaced, because a reader or an agent can still run the
command. A warning that breaks the address, for example with `hxxps://`, stays.

## Restore a comment

1. Open the edit history of the comment and copy the original text.
2. Edit the comment and paste the text. An edit by a maintainer is not checked.
3. Select "Unhide" in the menu of the comment.
4. Remove the label from the thread.

If the author edits the text later, the action checks it again.

## Limits

- On a pull request from a fork, the token of a `pull_request_review_comment` event is read-only. The job then fails, and
  the summary names the comment. A maintainer must hide it.
- The comment is visible until the job ends, and GitHub can send the original text by email first.
- Review summaries, discussions and commit comments are not checked.
- A download to a file that a later command runs is not found.
- An attacker can write a command in a form that no rule knows.
