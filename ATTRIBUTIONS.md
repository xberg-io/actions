# Attributions

This file lists the code in this repository that comes from other projects.

## gentle-ai

- Source: <https://github.com/Gentleman-Programming/gentle-ai> at commit `e4f678e082939535201fb804903bb304eebfbebd`

| File here                                  | Part that comes from `.github/scripts/comment_guard.py` there               |
| ------------------------------------------ | --------------------------------------------------------------------------- |
| `guard-comments/rules.toml`                | The rules and the allowed addresses                                         |
| `guard-comments/scripts/guard_comments.py` | The reading of lines and code blocks, the install commands, and the actions |
| `tests/test_guard_comments.py`             | The samples                                                                 |

Changes:

- The rules are data. Some patterns are wider, and their time on a long text is bounded.
- Three rules are new: a PowerShell script block made from a download, `rundll32` with a network share, and a changed
  download address of an install command.
- An install command can have only the settings that the rules file lists.
- The text is also judged as it is rendered, without markup and entities.
- A failed permission check fails the job.
- The install addresses of lilbee and beehest are new.
- The samples use harmless addresses.

```text
MIT License

Copyright (c) 2025 Gentleman Programming

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
