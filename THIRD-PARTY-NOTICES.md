# Third-Party Notices

Clipboard Insight is released under the MIT License (see `LICENSE`). The add-on package bundles these libraries under `addon/lib`:

| Component | Version | License | Source | License file in the package |
| --- | --- | --- | --- | --- |
| `tiktoken`, including the `o200k_base` encoding data | 0.9.0, built for Python 3.13 | MIT | https://github.com/openai/tiktoken | `lib/tiktoken/LICENSE` |
| `regex` | 2026.6.28 | Apache-2.0 AND CNRI-Python | https://github.com/mrabarnett/mrab-regex | `lib/regex-2026.6.28.dist-info/licenses/LICENSE.txt` |

Both compiled files, `lib/tiktoken/_tiktoken.cp313-win_amd64.pyd` and `lib/regex/_regex.cp313-win_amd64.pyd`, are the unchanged files from the PyPI wheels `tiktoken-0.9.0-cp313-cp313-win_amd64.whl` and `regex-2026.6.28-cp313-cp313-win_amd64.whl`.

Two `tiktoken` Python files are changed from the original, so that the add-on never downloads anything: `lib/tiktoken_ext/openai_public.py` loads the `o200k_base` data from the package, and `lib/tiktoken/load.py` reads a local file when it is given a file path. `lib/tiktoken_ext/data/o200k_base.tiktoken` is OpenAI's published encoding file; its SHA256 is the one `tiktoken` 0.9.0 expects. The other encodings are not bundled.
