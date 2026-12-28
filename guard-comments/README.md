# guard-comments

Check new and edited issues and issue comments, and take out a command that downloads a script and runs it.

- The command in a comment is replaced with a short note. The rest of the comment stays, without a line that sets the
  address of the command.
- The text of an issue with such a command is replaced with the note. The issue is then closed and locked.
- The issue gets the label `needs-check` when a person must look at a comment. The comment stays as it is.
- Text that is hidden in invisible characters is removed.
- People with write access and bots are left alone. If a person with write access edits the text of someone else, the job
  can start, but the action writes nothing.

## Usage

Copy this workflow to `.github/workflows/guard-comments.yaml` on the default branch:

```yaml
name: Guard Comments

on:
  issues:
    types: [opened, edited]
  issue_comment:
    types: [created, edited]

permissions: {}

concurrency:
  group: guard-comments-${{ github.event_name }}-${{ github.event.comment.id || github.event.issue.id }}-${{ github.event.sender.id }}
  cancel-in-progress: false

jobs:
  guard:
    name: Guard Comments
    if: >-
      (github.event.comment || github.event.issue).user.type != 'Bot' &&
      !contains(fromJSON('["OWNER", "MEMBER"]'), (github.event.comment || github.event.issue).author_association)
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

GitHub skips the job for a text by a bot, an owner or a member of the organization; a text by anyone else starts it, one
run at a time for each text and each person who changes it.

The job checks out no code. Do not add a checkout step to it. The runner needs Python 3.11 or later.

If the project has its own install command, add its address to `allowed-addresses` first. Without it, the action takes
that command out of comments and closes issues that hold it.

## Inputs

| Name                | Required | Default | Description                                                                          |
| ------------------- | -------- | ------- | ------------------------------------------------------------------------------------ |
| `allowed-addresses` | no       | `""`    | Addresses that an install command can also use, one `https://` address on each line. |

## Add a rule or an address

The rules and the allowed addresses are data in [`rules.toml`](rules.toml). A change there reaches every repository that
uses the action.

- **A rule** is one `[[rules]]` entry: a name, an action, a pattern, texts that it must catch and texts that it must
  leave alone. A test runs the texts of every rule, so a new rule needs no test code.
- **An action** is `replace`, `label` or `strip`. An unknown action fails the job.
- **An address** is one line in `allowed`. If only one repository needs the address, use the input.
- **A setting** is one name in `settings`, such as `ollama_version`. An allowed install command can set it before the
  shell. Add a name only if the docs of the installer show it.

Write every dangerous address on `example.invalid`. A rules file that is empty or broken fails the job.

## Why not the guard of gentle-ai

The rules start from the comment guard of [gentle-ai](https://github.com/Gentleman-Programming/gentle-ai). That guard is
written for one repository, with the rules inside its script. This action is shared by many repositories and is designed
to be extended. See [ATTRIBUTIONS.md](../ATTRIBUTIONS.md).
