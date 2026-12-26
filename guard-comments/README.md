# guard-comments

Remove a comment or an issue that tells the reader to download a script and run it.

Such a command is a common way to spread malware: a comment claims to fix the problem in the issue and gives one line to
paste. A person can paste it, and a coding agent that reads the issue can run it.

- A comment with such a command is deleted. One note on the issue says why.
- The text of an issue with such a command is replaced with the note. The issue is then closed and locked.
- People with write access and bots are left alone.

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

The job checks out no code. Do not add a checkout step to it. The runner needs Python 3.11 or later.

## Inputs

| Name                | Required | Default | Description                                                                          |
| ------------------- | -------- | ------- | ------------------------------------------------------------------------------------ |
| `allowed-addresses` | no       | `""`    | Addresses that an install command can also use, one `https://` address on each line. |

## Add a rule or an address

The rules and the allowed addresses are data in [`rules.toml`](rules.toml). A change there reaches every repository that
uses the action.

- **A rule** is one `[[rules]]` entry: a name, a pattern, texts that it must catch and texts that it must leave alone. A
  test runs the texts of every rule, so a new rule needs no test code.
- **An address** is one line in `allowed`. If only one repository needs the address, use the input.
- **A setting** is one name in `settings`, such as `ollama_version`. An allowed install command can set it before the
  shell. Add a name only if the docs of the installer show it.

Write every dangerous address on `example.invalid`. A rules file that is empty or broken fails the job.

## Why not the guard of gentle-ai

The rules start from the comment guard of [gentle-ai](https://github.com/Gentleman-Programming/gentle-ai). That guard is
written for one repository, with the rules inside its script. This action is shared by many repositories and is designed
to be extended. See [ATTRIBUTIONS.md](../ATTRIBUTIONS.md).

## Limits

- The comment is visible until the job ends, and GitHub can send the original text by email first.
- A deleted comment cannot be restored.
- Descriptions of pull requests, review comments and discussions are not read.
- A comment that quotes a working command as a warning is also removed.
- An allowed install command is removed when it is quoted as the source of a table row, with `\|` for the pipe.
- An attacker can write a command in a form that no rule knows.
