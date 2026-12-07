"""NVDA+C must not freeze NVDA, and the add-on must not change shared Windows API prototypes."""
import builtins
import ctypes
import importlib.util
import os
import queue
from pathlib import Path
import sys
import threading
import time
import types
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_PATH = ROOT / "addon/globalPlugins/clipboardInsight.py"
sys.path.insert(0, str(ROOT / "addon/lib"))


class _Callback(object):
	def __init__(self, callback, name=None):
		self.callback = callback


class PluginTests(unittest.TestCase):
	def speak(self, sequence):
		# NVDA's speech: the text, then a callback it runs when speech reaches it.
		self.modesWhenSpeaking.append(self.speechMode)
		self.sequences.append(sequence)
		self.spoke.set()

	def setSpeechMode(self, mode):
		self.speechMode = mode

	def runQueued(self, timeout=3):
		"""NVDA's main thread runs the next queued function. The tests are that thread."""
		try:
			function, args = self.queued.get(timeout=timeout)
		except queue.Empty:
			self.fail("nothing was queued for NVDA's main thread")
		function(*args)

	def reached(self):
		"""Speech got to the end of the last block, so NVDA runs its callback."""
		callbacks = [item for item in self.sequences[-1] if isinstance(item, _Callback)]
		self.assertEqual(len(callbacks), 1, "the block asks for no next block")
		callbacks[0].callback()

	def setUp(self):
		self.sequences = []
		self.spoken = []
		self.spoke = threading.Event()
		self.queued = queue.Queue()
		self.clipboard = ""
		self.clipboardHasText = False

		def message(text):
			self.modesWhenSpeaking.append(self.speechMode)
			self.spoken.append(text)
			self.spoke.set()

		self.spelled = []
		self.files = []
		self.repeatCount = 0

		class _Base(object):
			def terminate(self):
				pass

		self.errors = []
		self.speechMode = "talk"
		# The mode NVDA was in each time the add-on spoke.
		self.modesWhenSpeaking = []

		boundary = {
			"addonHandler": types.SimpleNamespace(initTranslation=lambda: None),
			"api": types.SimpleNamespace(getClipData=lambda: self.clipboard),
			"globalPluginHandler": types.SimpleNamespace(GlobalPlugin=_Base),
			"logHandler": types.SimpleNamespace(log=types.SimpleNamespace(
				error=lambda *args, **kwargs: self.errors.append(args[0]),
				debugWarning=lambda *args, **kwargs: None,
				warning=lambda *args, **kwargs: None,
			)),
			"scriptHandler": types.SimpleNamespace(
				script=self.script,
				getLastScriptRepeatCount=lambda: self.repeatCount,
			),
			"speech": types.SimpleNamespace(
				speakSpelling=lambda text, **kwargs: self.spelled.append((text, kwargs)),
				speak=self.speak,
				getState=lambda: types.SimpleNamespace(speechMode=self.speechMode),
				setSpeechMode=self.setSpeechMode,
				SpeechMode=types.SimpleNamespace(talk="talk", onDemand="onDemand"),
			),
			"speech.commands": types.SimpleNamespace(CallbackCommand=_Callback),
			"ui": types.SimpleNamespace(message=message),
			# NVDA's main thread runs queued functions later, in order. See runQueued.
			"queueHandler": types.SimpleNamespace(
				eventQueue="events",
				queueFunction=lambda eventQueue, fn, *args: self.queued.put((fn, args)),
			),
		}
		for patcher in (patch.dict(sys.modules, boundary), patch.object(builtins, "_", lambda text: text, create=True)):
			patcher.start()
			self.addCleanup(patcher.stop)
		spec = importlib.util.spec_from_file_location("clipboard_insight_under_test", PLUGIN_PATH)
		self.module = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(self.module)
		for name, stub in (
			("get_clipboard_files", lambda: self.files),
			("clipboard_has_text", lambda: self.clipboardHasText),
		):
			patcher = patch.object(self.module, name, stub)
			patcher.start()
			self.addCleanup(patcher.stop)
		self.plugin = self.module.GlobalPlugin()

	def script(self, **kwargs):
		self.scriptOptions = kwargs
		return lambda fn: fn

	def test_counting_a_large_clipboard_does_not_freeze_nvda(self):
		self.clipboard = "word " * 400

		def slow_report(text, repeat_count):
			time.sleep(0.5)  # Loading the tokenizer takes about 1.3 s on first use.
			return "counted"

		with patch.object(self.module, "report_text", slow_report):
			started = time.perf_counter()
			self.plugin.script_reportClipboardText(None)
			self.assertLess(time.perf_counter() - started, 0.2, "NVDA waited for the token count")
			self.assertEqual(self.spoken, [], "the report was spoken before it was counted")
			self.runQueued()
		self.assertEqual(self.spoken, ["counted"])

	def test_only_the_latest_press_is_reported(self):
		self.clipboard = "first text"
		release = threading.Event()

		def report(text, repeat_count):
			if text == "first text":
				release.wait(3)
			return text

		with patch.object(self.module, "report_text", report):
			self.plugin.script_reportClipboardText(None)
			self.clipboard = "second text"
			self.plugin.script_reportClipboardText(None)
			self.runQueued()
			release.set()
			# The first report arrives late and must be dropped.
			self.runQueued()
		self.assertEqual(self.spoken, ["second text"])

	def test_a_long_text_is_read_in_blocks_one_after_another(self):
		message = "".join("Line %d of a long clipboard text.\n" % n for n in range(2000))
		self.plugin._speakIfLatest(self.plugin._latestRequest, message)
		self.assertEqual(self.spoken, [], "the long text went to NVDA as one message")
		while any(isinstance(item, _Callback) for item in self.sequences[-1]):
			self.reached()
		texts = [item for sequence in self.sequences for item in sequence if isinstance(item, str)]
		self.assertEqual("".join(texts), message)
		self.assertGreater(len(texts), 10)
		self.assertTrue(all(len(text) <= self.module.READ_BLOCK_CHARS for text in texts))

	def test_cancelled_reading_stops_and_a_newer_press_does_not_resume_it(self):
		message = "word " * 5000
		self.plugin._speakIfLatest(self.plugin._latestRequest, message)
		self.reached()
		self.assertEqual(len(self.sequences), 2)
		# NVDA drops the callbacks of cancelled speech, so nothing more is read after Control.
		# A late callback from an older reading must not continue it either.
		self.plugin._latestRequest += 1
		self.reached()
		self.assertEqual(len(self.sequences), 2, "an old reading continued after a newer press")

	def test_a_short_report_is_one_message(self):
		self.plugin._speakIfLatest(self.plugin._latestRequest, "Hello. 1 word")
		self.assertEqual(self.spoken, ["Hello. 1 word"])
		self.assertEqual(self.sequences, [])

	def test_report_failure_is_announced_and_the_next_request_can_succeed(self):
		with patch.object(self.module, "report_text", side_effect=RuntimeError("analysis failed")):
			self.plugin._reportInBackground("text", 0)
			self.runQueued()
		self.assertEqual(self.spoken, ["Could not analyze the clipboard text. Try again."])
		self.assertEqual(len(self.errors), 1, "the failure is not in NVDA's log")
		with patch.object(self.module, "report_text", return_value="recovered"):
			self.plugin._reportInBackground("text", 0)
			self.runQueued()
		self.assertEqual(self.spoken[-1], "recovered")

	def test_the_command_speaks_in_on_demand_speech_mode(self):
		# NVDA's own NVDA+C speaks in that mode, so the command that replaces it must too.
		self.assertIs(self.scriptOptions.get("speakOnDemand"), True)

	def test_a_report_is_spoken_in_on_demand_speech_mode_and_the_mode_is_kept(self):
		# In that mode NVDA only lets a running script speak. The report comes after the script returned.
		self.speechMode = "onDemand"
		self.clipboard = "Hello world"
		self.plugin.script_reportClipboardText(None)
		self.runQueued()
		self.assertEqual(self.modesWhenSpeaking, ["talk"], "NVDA would have dropped the report")
		self.assertEqual(self.speechMode, "onDemand", "the add-on changed the user's speech mode")

	def test_long_text_is_read_in_on_demand_speech_mode(self):
		self.speechMode = "onDemand"
		self.plugin._speakIfLatest(self.plugin._latestRequest, "word " * 1000)
		self.reached()
		self.assertEqual(self.modesWhenSpeaking, ["talk", "talk"])
		self.assertEqual(self.speechMode, "onDemand")

	def test_other_speech_modes_are_left_alone(self):
		self.speechMode = "off"
		self.plugin._speakIfLatest(self.plugin._latestRequest, "Hello. 1 word")
		self.assertEqual(self.modesWhenSpeaking, ["off"])
		self.assertEqual(self.speechMode, "off")

	def test_an_empty_clipboard_is_reported_at_once(self):
		self.clipboard = "  \r\n"
		self.plugin.script_reportClipboardText(None)
		self.assertEqual(self.spoken, ["There is no text or file content on the clipboard"])

	def test_copied_files_are_reported_when_there_is_no_text(self):
		self.files = [r"C:\Temp\report.pdf"]
		self.plugin.script_reportClipboardText(None)
		self.assertEqual(self.spoken, [r"1 file on the clipboard from C:\Temp: report.pdf, PDF file"])

	def test_unreadable_files_are_reported_as_no_content(self):
		with patch.object(self.module, "get_clipboard_files", side_effect=OSError("clipboard is busy")):
			self.plugin.script_reportClipboardText(None)
		self.assertEqual(self.spoken, ["There is no text or file content on the clipboard"])

	def test_a_busy_clipboard_is_not_reported_as_empty(self):
		# Another program holds the clipboard open. NVDA then raises the same error as for "no text".
		self.clipboardHasText = True
		with patch.object(self.module.api, "getClipData", side_effect=OSError("access denied")):
			self.plugin.script_reportClipboardText(None)
		self.assertEqual(self.spoken, ["The clipboard could not be read. Another program may be using it. Try again."])

	def test_busy_clipboard_with_copied_files_is_not_reported_as_empty(self):
		busy = self.module.ClipboardBusyError("OpenClipboard failed")
		with patch.object(self.module, "get_clipboard_files", side_effect=busy):
			self.plugin.script_reportClipboardText(None)
		self.assertEqual(self.spoken, ["The clipboard could not be read. Another program may be using it. Try again."])

	def test_no_text_on_the_clipboard_is_not_reported_as_busy(self):
		with patch.object(self.module.api, "getClipData", side_effect=OSError("no text")):
			self.plugin.script_reportClipboardText(None)
		self.assertEqual(self.spoken, ["There is no text or file content on the clipboard"])

	def test_clipboard_data_that_is_not_text_is_treated_as_no_text(self):
		self.clipboard = None
		self.plugin.script_reportClipboardText(None)
		self.assertEqual(self.spoken, ["There is no text or file content on the clipboard"])

	def test_pressing_twice_spells_short_text_and_three_times_describes_characters(self):
		self.clipboard = "Hi"
		self.repeatCount = 1
		self.plugin.script_reportClipboardText(None)
		self.repeatCount = 2
		self.plugin.script_reportClipboardText(None)
		self.assertEqual(self.spelled, [("Hi", {"useCharacterDescriptions": False}), ("Hi", {"useCharacterDescriptions": True})])
		self.assertEqual(self.spoken, [])

	def test_pressing_twice_reads_long_text(self):
		self.clipboard = "word " * 1000
		self.repeatCount = 1
		self.plugin.script_reportClipboardText(None)
		self.runQueued(timeout=10)
		self.assertEqual(self.spelled, [])
		self.assertTrue(self.sequences, "the long text was not read in blocks")

	def test_unloading_the_plugin_suppresses_queued_reports_and_reading(self):
		request = self.plugin._latestRequest
		self.plugin.terminate()
		self.plugin._speakIfLatest(request, "old report")
		self.plugin._readBlocks(request, ["old block"], 0)
		self.assertEqual(self.spoken, [])
		self.assertEqual(self.sequences, [])


@unittest.skipUnless(os.name == "nt", "Windows clipboard")
class SharedPrototypeTests(unittest.TestCase):
	def test_reading_clipboard_files_leaves_shared_prototypes_alone(self):
		from clipboardInsightLib.windows_clipboard import get_clipboard_files
		functions = (ctypes.windll.user32.GetClipboardData, ctypes.windll.user32.OpenClipboard, ctypes.windll.shell32.DragQueryFileW)
		before = [(function.argtypes, function.restype) for function in functions]
		get_clipboard_files()
		after = [(function.argtypes, function.restype) for function in functions]
		self.assertEqual(after, before, "the add-on changed ctypes.windll functions that NVDA and other add-ons share")


if __name__ == "__main__":
	unittest.main()
