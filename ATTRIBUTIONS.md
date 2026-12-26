# Attributions

This file lists the code in this repository that comes from other projects.

## gentle-ai

- Source: <https://github.com/Gentleman-Programming/gentle-ai> at commit `e4f678e082939535201fb804903bb304eebfbebd`

| File here                                      | File there                            |
| ---------------------------------------------- | ------------------------------------- |
| `.github/scripts/comment_guard.py`             | the same path                         |
| `.github/workflows/reusable-comment-guard.yml` | `.github/workflows/comment-guard.yml` |

Changes in the script:

- `ALLOWED` also has the addresses of the lilbee and beehest install scripts.
- The samples and the self-test that reads them are left out, because the samples hold live addresses. They are in
  `tests/test_reusable_comment_guard.py` with harmless addresses.

Changes in the workflow:

- The trigger is `workflow_call`, so other repositories can call it.
- The script comes from the repository and the commit of the shared workflow, not from the default branch of the caller.

Everything else is as upstream wrote it. Do not edit or format the two files for another reason.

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
