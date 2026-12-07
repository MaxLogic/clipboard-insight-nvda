from __future__ import annotations

from ._i18n import _, ngettext
from .metrics import measure_text


LONG_TEXT_THRESHOLD = 1024

# Text that ends with one of these already ends its sentence.
_SENTENCE_ENDS = (".", "!", "?", ":", ";", "…")


def no_content_message() -> str:
	# Translators: Reported when the clipboard holds neither text nor copied files.
	return _("There is no text or file content on the clipboard")


def _metrics_text(text: str) -> str:
	metrics = measure_text(text)
	if metrics.tokens_estimated:
		# Translators: A token count that is an estimate, because the tokenizer could not be loaded.
		tokens = ngettext("{count} estimated token", "{count} estimated tokens", metrics.tokens)
	else:
		# Translators: Part of a clipboard report. Tokens are the units that language models count text in.
		tokens = ngettext("{count} token", "{count} tokens", metrics.tokens)
	return ", ".join(
		(
			# Translators: Part of a clipboard report.
			ngettext("{count} character", "{count} characters", metrics.characters).format(count=metrics.characters),
			# Translators: Part of a clipboard report.
			ngettext("{count} word", "{count} words", metrics.words).format(count=metrics.words),
			# Translators: Part of a clipboard report.
			ngettext("{count} line", "{count} lines", metrics.lines).format(count=metrics.lines),
			tokens.format(count=metrics.tokens),
		),
	)


def _text_then_counts(text: str, counts: str) -> str:
	"""The text, then its counts as a sentence of their own.

	A full stop is added only when the text does not end its sentence itself. NVDA speaks an extra one as "dot".
	"""
	body = text.rstrip()
	separator = " " if body.endswith(_SENTENCE_ENDS) else ". "
	return f"{body}{separator}{counts}"


def report_text(text: str, repeat_count: int) -> str:
	"""The report for one press of the command (repeat_count 0) or for a repeated press."""
	if not text or text.isspace():
		return no_content_message()
	counts = _metrics_text(text)
	if len(text) >= LONG_TEXT_THRESHOLD and repeat_count == 0:
		# Translators: Reported for long clipboard text.
		# {counts} is a list such as "1500 characters, 300 words, 12 lines, 310 tokens".
		return _("The clipboard contains a large amount of text. {counts}. Press twice quickly to read it.").format(
			counts=counts,
		)
	return _text_then_counts(text, counts)


def split_for_reading(text: str, max_chars: int) -> list[str]:
	"""Split text into blocks of at most max_chars that join back into the text.

	Blocks end at a line break if one is in the second half of the block, else at a
	sentence end, else at a space. Text without any of those is cut at max_chars.
	"""
	blocks = []
	start = 0
	while len(text) - start > max_chars:
		window = text[start:start + max_chars]
		half = max_chars // 2
		cut = window.rfind("\n") + 1
		if cut <= half:
			cut = max(window.rfind(end) for end in (". ", "! ", "? ")) + 2
		if cut <= half:
			cut = window.rfind(" ") + 1
		if cut <= 0:
			cut = max_chars
		blocks.append(text[start:start + cut])
		start += cut
	if start < len(text):
		blocks.append(text[start:])
	return blocks
