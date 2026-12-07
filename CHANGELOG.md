# Changelog

## 0.2.0

- Pressing NVDA+C twice on a long clipboard reads the text in blocks of about 2000 characters, as NVDA's say all does. NVDA stays responsive, and Control stops the reading at once. Before, NVDA prepared the whole text at once and could not be interrupted until it was done.
- NVDA no longer freezes while tokens are counted. The first NVDA+C used to freeze NVDA for about 1.3 s while the tokenizer loaded, and a 5 MB clipboard for about 2 s.
- Reading copied files no longer changes Windows API definitions that NVDA and other add-ons share.
- NVDA+C now speaks in NVDA's on-demand speech mode, as NVDA's own clipboard command does. Before, it said nothing in that mode.
- Copied files are reported by name. The folder is said once, before the names, when all files are in the same folder. Before, the full path of each file was read.
- A line break at the end of the text no longer counts as an extra line. Copying three whole lines now reports 3 lines, not 4.
- NVDA no longer says "dot" between the text and its counts when the text ends with a full stop or a line break.
- The hint for long text says "Press twice quickly to read it" and no longer names NVDA+C, because you can assign another key.
- If the tokenizer fails while counting, the report falls back to an estimated token count. Before, the whole report failed. The cause is written to NVDA's log.
- If another program keeps the clipboard open, NVDA+C says that the clipboard could not be read. Before, it said that the clipboard was empty.
- All spoken messages can now be translated. No translations are included yet.

## 0.1.1

- Update compatibility metadata for NVDA 2026.2 and the bundled Python 3.13 libraries.

## 0.1.0

### Added
- Initial Clipboard Insight add-on scaffold.
- Clipboard text reporting with character, word, line, and bundled `tiktoken` `o200k_base` token counts.
- Long clipboard text now reports counts first and reads the full text on repeated `NVDA+C`.
- File clipboard reporting for copied files, including first paths and remaining count.

### Fixed
- Load bundled helper libraries from the add-on private `lib` directory so NVDA can import the global plugin on startup.

### Removed
- In-memory clipboard history navigation and its default gestures.
