import sys
import types
import unittest
from ctypes import wintypes
from unittest import mock
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "addon" / "lib"))

from clipboardInsightLib import windows_clipboard
from clipboardInsightLib.files import summarize_files
from clipboardInsightLib.windows_clipboard import CF_HDROP, _configure_clipboard_api


class DummyFunction:
	def __call__(self, *args):
		return 0


class DummyLibrary:
	def __init__(self, *names):
		for name in names:
			setattr(self, name, DummyFunction())


class FileSummaryTests(unittest.TestCase):
	def test_single_file_summary_includes_path_and_kind(self):
		summary = summarize_files([r"C:\Temp\report.pdf"])
		self.assertEqual(summary, r"1 file on the clipboard from C:\Temp: report.pdf, PDF file")

	def test_unknown_extension_is_a_file(self):
		self.assertEqual(summarize_files([r"C:\Temp\notes"]), r"1 file on the clipboard from C:\Temp: notes, file")

	def test_no_files_is_reported_as_no_content(self):
		self.assertEqual(summarize_files([]), "There is no text or file content on the clipboard")

	def test_files_in_one_folder_name_the_folder_once(self):
		summary = summarize_files([r"C:\Temp\one.txt", r"C:\Temp\two.docx"])
		self.assertEqual(summary, r"2 files on the clipboard from C:\Temp: one.txt, two.docx")

	def test_files_in_different_folders_keep_their_paths(self):
		summary = summarize_files([r"C:\Temp\one.txt", r"D:\Work\two.docx"])
		self.assertEqual(summary, r"2 files on the clipboard: C:\Temp\one.txt, D:\Work\two.docx")

	def test_a_drive_is_named_by_its_path(self):
		self.assertEqual(summarize_files(["D:\\"]), "1 file on the clipboard from D:\\: D:\\, file")

	def test_multiple_file_summary_limits_paths(self):
		summary = summarize_files(
			[
				r"C:\Temp\one.txt",
				r"C:\Temp\two.docx",
				r"C:\Temp\three.png",
				r"C:\Temp\four.zip",
			],
		)
		self.assertEqual(summary, r"4 files on the clipboard from C:\Temp: one.txt, two.docx, three.png, and 1 more")

	def clipboard(self, has_files, open_results):
		"""A clipboard that reports copied files or not, and answers OpenClipboard with the given results in turn."""
		calls = []
		results = list(open_results)

		def open_clipboard(owner):
			calls.append("open")
			return results.pop(0)

		user32 = types.SimpleNamespace(
			IsClipboardFormatAvailable=lambda clipboard_format: has_files,
			OpenClipboard=open_clipboard,
			GetClipboardData=lambda clipboard_format: 0,
			CloseClipboard=lambda: calls.append("close"),
		)
		patcher = mock.patch.multiple(windows_clipboard, _api=(user32, None), OPEN_RETRY_SECONDS=0)
		patcher.start()
		self.addCleanup(patcher.stop)
		return calls

	def test_no_copied_files_does_not_open_the_clipboard(self):
		calls = self.clipboard(has_files=False, open_results=[])
		self.assertEqual(windows_clipboard.get_clipboard_files(), [])
		self.assertEqual(calls, [])

	def test_a_clipboard_that_is_busy_for_a_moment_is_read_on_a_later_attempt(self):
		calls = self.clipboard(has_files=True, open_results=[0, 0, 1])
		self.assertEqual(windows_clipboard.get_clipboard_files(), [])
		self.assertEqual(calls, ["open", "open", "open", "close"])

	def test_a_clipboard_that_stays_busy_is_an_error_not_an_empty_list(self):
		calls = self.clipboard(has_files=True, open_results=[0] * windows_clipboard.OPEN_ATTEMPTS)
		with self.assertRaises(windows_clipboard.ClipboardBusyError):
			windows_clipboard.get_clipboard_files()
		self.assertEqual(calls, ["open"] * windows_clipboard.OPEN_ATTEMPTS, "the clipboard was closed without being opened")

	def test_cf_hdrop_constant(self):
		self.assertEqual(CF_HDROP, 15)

	def test_clipboard_api_uses_pointer_safe_signatures(self):
		user32 = DummyLibrary("OpenClipboard", "IsClipboardFormatAvailable", "GetClipboardData", "CloseClipboard")
		shell32 = DummyLibrary("DragQueryFileW")
		_configure_clipboard_api(user32, shell32)
		self.assertIs(user32.GetClipboardData.restype, wintypes.HANDLE)
		self.assertIs(shell32.DragQueryFileW.argtypes[0], wintypes.HANDLE)


if __name__ == "__main__":
	unittest.main()
