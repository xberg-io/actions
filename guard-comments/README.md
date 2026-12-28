# guard-comments

Check new and edited issues and issue comments, and take out a command that downloads a script and runs it.

- The command in a comment is replaced with a short note. The rest of the comment stays, without a line that sets the
  address of the command.
- The text of an issue with such a command is replaced with the note. The issue is then closed and locked.
- The issue gets the label `needs-check` when a person must look at a comment. The comment stays as it is.
- Text that is hidden in invisible characters is removed.
- People with write access and bots are left alone. An edit by a person with write access starts nothing.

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

jobs:
  guard:
    permissions:
      issues: write
      pull-requests: write
    uses: xberg-io/actions/.github/workflows/reusable-guard-comments.yml@v1
    with:
      allowed-addresses: |
        https://example.com/install.sh
```

The job starts no runner for a text by a bot, an owner or a member. The workflow skips organization members, whatever
their permission in the repository. The author of the text decides, not the person who edits it. Every other author
starts the job, and the action then checks the permission of that author.

Do not add a `concurrency` group to the calling workflow. The shared job has one, and a group on the workflow also holds
the runs that are skipped.

If the project has its own install command, add its address to `allowed-addresses` first. Without it, the action takes
that command out of comments and closes issues that hold it.

## Inputs

| Name                | Required | Default         | Description                                                                          |
| ------------------- | -------- | --------------- | ------------------------------------------------------------------------------------ |
| `allowed-addresses` | no       | `""`            | Addresses that an install command can also use, one `https://` address on each line. |
| `python-version`    | no       | `""`            | Python to install first, for a runner without Python 3.11 or later.                  |
| `runner`            | no       | `ubuntu-latest` | Runner label.                                                                        |

The action itself has only `allowed-addresses`.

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
