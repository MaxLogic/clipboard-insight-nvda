from contextlib import contextmanager
from pathlib import Path
import sys
import threading

import addonHandler
import api
import globalPluginHandler
from logHandler import log
import queueHandler
import scriptHandler
import speech
from speech.commands import CallbackCommand
import ui


# Not resolved: behind a link, the library would lie outside NVDA's add-on folder and get no translations.
_LIB = Path(__file__).absolute().parents[1] / "lib"
if str(_LIB) not in sys.path:
	sys.path.insert(0, str(_LIB))

from clipboardInsightLib.reporting import LONG_TEXT_THRESHOLD, report_text, split_for_reading
from clipboardInsightLib.files import summarize_files
from clipboardInsightLib.windows_clipboard import ClipboardBusyError, clipboard_has_text, get_clipboard_files


addonHandler.initTranslation()

# Longer reports are read one block at a time, like NVDA's say-all: NVDA prepares
# each block quickly, and Control stops the reading at once.
READ_BLOCK_CHARS = 2000


@contextmanager
def _speakingAfterScript():
	"""Let a report be spoken in NVDA's on-demand speech mode.

	That mode only lets a running script speak, and a report is spoken after its script has returned.
	"""
	onDemand = speech.getState().speechMode == speech.SpeechMode.onDemand
	if onDemand:
		speech.setSpeechMode(speech.SpeechMode.talk)
	try:
		yield
	finally:
		if onDemand:
			speech.setSpeechMode(speech.SpeechMode.onDemand)


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	# Translators: The name of the add-on's category in NVDA's Input Gestures dialog.
	scriptCategory = _("Clipboard Insight")
	# Counts presses, so a slow report for an earlier press is never spoken after a newer one.
	_latestRequest = 0
	_terminated = False

	def terminate(self):
		self._terminated = True
		self._latestRequest += 1
		super().terminate()

	@scriptHandler.script(
		description=_(
			# Translators: Describes the add-on's command in input help and in the Input Gestures dialog.
			"Reports the clipboard text with its character, word, line and token counts, or the copied files. "
			"Long text is reported by its counts only, and pressing twice reads it. "
			"For short text, pressing twice spells it, and pressing three times spells it with character descriptions.",
		),
		gesture="kb:NVDA+c",
		speakOnDemand=True,
	)
	def script_reportClipboardText(self, gesture):
		self._latestRequest += 1
		try:
			text = self._clipboardText()
			if not text or text.isspace():
				# Without files, this says that the clipboard has no text and no files.
				ui.message(summarize_files(self._clipboardFiles()))
				return
		except ClipboardBusyError:
			log.debugWarning("Clipboard Insight could not open the clipboard", exc_info=True)
			# Translators: Reported when the clipboard holds data but another program keeps it open.
			ui.message(_("The clipboard could not be read. Another program may be using it. Try again."))
			return
		repeatCount = scriptHandler.getLastScriptRepeatCount()
		if repeatCount and len(text) < LONG_TEXT_THRESHOLD:
			speech.speakSpelling(text, useCharacterDescriptions=repeatCount > 1)
			return
		self._reportInBackground(text, repeatCount)

	def _clipboardText(self):
		"""The clipboard text, or "" if there is none. Raises ClipboardBusyError if text is there but unreadable."""
		try:
			text = api.getClipData()
		except Exception:
			# NVDA raises the same error when the clipboard holds no text and when it cannot be opened.
			if self._clipboardHasText():
				raise ClipboardBusyError("NVDA could not read the clipboard text")
			return ""
		return text if isinstance(text, str) else ""

	def _clipboardHasText(self):
		try:
			return clipboard_has_text()
		except Exception:
			log.debugWarning("Clipboard Insight could not check the clipboard for text", exc_info=True)
			return False

	def _clipboardFiles(self):
		try:
			return get_clipboard_files()
		except ClipboardBusyError:
			raise
		except Exception:
			log.debugWarning("Clipboard Insight could not read the copied files", exc_info=True)
			return []

	def _reportInBackground(self, text, repeatCount):
		# Loading the tokenizer takes over a second, and a large clipboard takes seconds to count.
		# Doing that on NVDA's main thread would freeze NVDA.
		request = self._latestRequest

		def work():
			try:
				message = report_text(text, repeatCount)
			except Exception:
				log.error("Clipboard Insight could not analyze the clipboard text", exc_info=True)
				# Translators: Reported when counting the clipboard text failed.
				message = _("Could not analyze the clipboard text. Try again.")
			queueHandler.queueFunction(queueHandler.eventQueue, self._speakIfLatest, request, message)

		threading.Thread(target=work, name="ClipboardInsightReport", daemon=True).start()

	def _speakIfLatest(self, request, message):
		if self._terminated or request != self._latestRequest:
			return
		if len(message) <= READ_BLOCK_CHARS:
			with _speakingAfterScript():
				ui.message(message)
			return
		self._readBlocks(request, split_for_reading(message, READ_BLOCK_CHARS), 0)

	def _readBlocks(self, request, blocks, index):
		# NVDA drops the callbacks of cancelled speech, so Control ends the chain. A newer press ends it too.
		if self._terminated or request != self._latestRequest:
			return
		sequence = [blocks[index]]
		if index + 1 < len(blocks):
			# Runs when speech starts this block, so the next one is always queued behind it.
			sequence.insert(0, CallbackCommand(
				lambda: self._readBlocks(request, blocks, index + 1), name="clipboardInsight.nextBlock"))
		with _speakingAfterScript():
			speech.speak(sequence)
