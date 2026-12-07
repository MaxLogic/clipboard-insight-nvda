from __future__ import annotations

from dataclasses import dataclass
import re

try:
	from logHandler import log
except ImportError:  # Outside NVDA, in the tests.
	import logging

	log = logging.getLogger(__name__)


@dataclass(frozen=True)
class TextMetrics:
	characters: int
	words: int
	lines: int
	tokens: int
	tokens_estimated: bool = False


_tokenizer_failure_logged = False


def _load_o200k_encoding():
	import tiktoken

	return tiktoken.get_encoding("o200k_base")


def _count_tokens(text: str) -> tuple[int, bool]:
	global _tokenizer_failure_logged
	try:
		encoding = _load_o200k_encoding()
		return len(encoding.encode(text, disallowed_special=())), False
	except Exception:
		if not _tokenizer_failure_logged:
			# Once per NVDA session: the cause does not change, and every report would repeat it.
			_tokenizer_failure_logged = True
			log.warning("Clipboard Insight: the tokenizer failed, so token counts are estimated", exc_info=True)
		return max(1, round(len(text) / 4)), True


def measure_text(text: str) -> TextMetrics:
	tokens, estimated = _count_tokens(text)
	return TextMetrics(
		characters=len(text),
		words=len(re.findall(r"\S+", text)),
		# A line break at the end of the text ends the last line. It does not start another one.
		lines=len(text.splitlines()),
		tokens=tokens,
		tokens_estimated=estimated,
	)
