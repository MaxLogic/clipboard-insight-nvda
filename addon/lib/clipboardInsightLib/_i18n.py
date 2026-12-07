"""Translation functions for the library.

Inside NVDA they are replaced with the add-on's translations. Outside NVDA, in the tests, they return English.
"""
from __future__ import annotations


def _(message: str) -> str:
	return message


def ngettext(singular: str, plural: str, count: int) -> str:
	return singular if count == 1 else plural


try:
	import addonHandler

	# Replaces the two functions above with the add-on's translations.
	addonHandler.initTranslation()
except Exception:
	# Outside NVDA, or NVDA cannot tell which add-on this file belongs to. Reports stay in English:
	# a missing translation must not stop the add-on from loading.
	pass
