from __future__ import annotations

import ctypes
from ctypes import wintypes
import time


CF_UNICODETEXT = 13
CF_HDROP = 15

# Another program, often a clipboard manager, may hold the clipboard for a moment right after a copy.
OPEN_ATTEMPTS = 5
OPEN_RETRY_SECONDS = 0.01


class ClipboardBusyError(OSError):
	"""The clipboard holds data, but another program kept it open, so it could not be read."""


def _configure_clipboard_api(user32, shell32) -> None:
	user32.OpenClipboard.argtypes = [wintypes.HWND]
	user32.OpenClipboard.restype = wintypes.BOOL
	user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
	user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
	user32.GetClipboardData.argtypes = [wintypes.UINT]
	user32.GetClipboardData.restype = wintypes.HANDLE
	user32.CloseClipboard.argtypes = []
	user32.CloseClipboard.restype = wintypes.BOOL
	shell32.DragQueryFileW.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
	shell32.DragQueryFileW.restype = wintypes.UINT


_api = None


def _clipboard_api():
	# Own DLL handles: ctypes.windll is shared with NVDA and every add-on, and these prototypes would change theirs.
	global _api
	if _api is None:
		user32 = ctypes.WinDLL("user32")
		shell32 = ctypes.WinDLL("shell32")
		_configure_clipboard_api(user32, shell32)
		_api = user32, shell32
	return _api


def clipboard_has_text() -> bool:
	"""Whether the clipboard holds text. This works even while another program has the clipboard open."""
	user32, _shell32 = _clipboard_api()
	return bool(user32.IsClipboardFormatAvailable(CF_UNICODETEXT))


def _open_clipboard(user32) -> bool:
	for attempt in range(OPEN_ATTEMPTS):
		if attempt:
			time.sleep(OPEN_RETRY_SECONDS)
		if user32.OpenClipboard(None):
			return True
	return False


def get_clipboard_files() -> list[str]:
	"""The paths of the copied files and folders, or an empty list if none were copied.

	Raises ClipboardBusyError if files were copied but the clipboard could not be opened.
	"""
	user32, shell32 = _clipboard_api()
	if not user32.IsClipboardFormatAvailable(CF_HDROP):
		return []
	if not _open_clipboard(user32):
		raise ClipboardBusyError("OpenClipboard failed")
	try:
		handle = user32.GetClipboardData(CF_HDROP)
		if not handle:
			return []
		count = shell32.DragQueryFileW(handle, 0xFFFFFFFF, None, 0)
		paths = []
		for index in range(count):
			length = shell32.DragQueryFileW(handle, index, None, 0)
			buffer = ctypes.create_unicode_buffer(length + 1)
			shell32.DragQueryFileW(handle, index, buffer, length + 1)
			paths.append(buffer.value)
		return paths
	finally:
		user32.CloseClipboard()
