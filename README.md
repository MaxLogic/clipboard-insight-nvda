# Clipboard Insight

Clipboard Insight is an NVDA add-on. It replaces NVDA's clipboard report on `NVDA+C`: it reads the clipboard text and tells you how long it is in characters, words, lines and tokens. If you copied files, it names them.

This repository is under active development.

## Install

Download the `.nvda-addon` file from the [latest release](https://github.com/MaxLogic/clipboard-insight-nvda/releases/latest) and open it. NVDA asks whether to install it, then restarts. Clipboard Insight needs NVDA 2026.1 or later.

## Use

- Press `NVDA+C` once to hear the clipboard text, followed by its character, word, line, and token counts.
- If the clipboard contains long text (1024 characters or more), the first press reports only the counts. Press `NVDA+C` twice to read the full text. The text is read in blocks, like NVDA's say all, so `Control` stops it at once, as with any other speech. The counts follow the text.
- If the clipboard contains short text, press `NVDA+C` twice to spell it, or three times to spell it with character descriptions.
- If you copied files or folders, `NVDA+C` reports how many there are, the folder they are in, and the names of the first three. Files from different folders are reported with their full paths.
- If the clipboard holds neither text nor files, for example after you copy a picture, Clipboard Insight says so.

NVDA stays responsive while Clipboard Insight counts tokens. The first report after NVDA starts, or the report for a very large clipboard, can take a second or two to be spoken. If you press `NVDA+C` again before an earlier report is ready, only the newest report is spoken.

The command also speaks in NVDA's on-demand speech mode.

To use another key, open the NVDA menu, then Preferences, then Input gestures, and look in the category Clipboard Insight.

## What is counted

- Characters: every character, including spaces and line breaks.
- Words: groups of characters separated by spaces or line breaks.
- Lines: a line break at the end of the text ends the last line. It does not count as another line.
- Tokens: the units in which language models measure text. Token counts use bundled `tiktoken` with the `o200k_base` encoding, which OpenAI's GPT-4o models use. Other models count a little differently. If the tokenizer cannot load, Clipboard Insight falls back to estimated token counts (one token for every four characters) and says they are estimated.

## Privacy

Clipboard Insight does not save clipboard contents and does not write them to NVDA's log. NVDA itself records everything it speaks, including a clipboard report, when its logging level is set to Input/output or Debug. Everything is counted on your computer. The add-on does not use the network.

## Build

Run:

```powershell
python -m pip install markdown
python build.py
```

The package is written to `dist`. Run the tests with `python -m pytest -q`.

## License

Clipboard Insight is released under the MIT License. See `LICENSE`. Bundled libraries are listed in `THIRD-PARTY-NOTICES.md`.
