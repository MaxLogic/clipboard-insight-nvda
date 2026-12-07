Clipboard Insight is an NVDA add-on that replaces NVDA's clipboard report on NVDA+C. This is its first public release.

What it does:

- NVDA+C reads the clipboard text, followed by its character, word, line and token counts.
- For long text (1024 characters or more), the first press reports only the counts. Press NVDA+C twice to read the text. It is read in blocks, like NVDA's say all, so Control stops it at once.
- For short text, press NVDA+C twice to spell it, or three times to spell it with character descriptions.
- If you copied files or folders, NVDA+C reports how many there are, the folder they are in, and the names of the first three.
- NVDA stays responsive while tokens are counted. Tokens are counted with the bundled `tiktoken` library and its `o200k_base` encoding, which OpenAI's GPT-4o models use.
- The command also speaks in NVDA's on-demand speech mode.
- The add-on does not save clipboard contents and does not write them to NVDA's log. Everything is counted on your computer, and the add-on does not use the network.

To install, download `maxlogicClipboardInsight-0.2.0.nvda-addon` below and open it.

Requires NVDA 2026.1 or later. Tested with NVDA 2026.3.2.

The package contains two compiled libraries for 64-bit Python 3.13: `tiktoken` (MIT) and `regex` (Apache-2.0 and CNRI-Python). Their licenses are in the package and in `THIRD-PARTY-NOTICES.md`.
