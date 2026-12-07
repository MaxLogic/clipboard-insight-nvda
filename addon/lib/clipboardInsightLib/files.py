from __future__ import annotations

from pathlib import PureWindowsPath

from ._i18n import _, ngettext
from .reporting import no_content_message


# How many copied files are named before the rest are only counted.
MAX_NAMED_FILES = 3

KIND_BY_EXTENSION = {
	# Translators: The kind of a copied file.
	".doc": _("Word document"),
	".docx": _("Word document"),
	# Translators: The kind of a copied file.
	".pdf": _("PDF file"),
	# Translators: The kind of a copied file.
	".png": _("PNG image"),
	# Translators: The kind of a copied file.
	".txt": _("text file"),
	# Translators: The kind of a copied file.
	".zip": _("ZIP archive"),
}


def _kind(path: PureWindowsPath) -> str:
	# Translators: The kind of a copied file whose type is not known by name. It can also be a folder.
	return KIND_BY_EXTENSION.get(path.suffix.lower(), _("file"))


def _name(path: PureWindowsPath) -> str:
	# A drive such as C:\ has no name.
	return path.name or str(path)


def summarize_files(paths: list[str]) -> str:
	"""Describe the copied files: how many, their folder, and the names of the first few.

	The folder is said once, before the names, when all files are in the same one. That is the usual case,
	and a screen reader user then hears the names without waiting through a full path for each.
	"""
	if not paths:
		return no_content_message()
	parsed = [PureWindowsPath(path) for path in paths]
	count = len(parsed)
	# Translators: Starts the report of copied files. {count} is the number of files and folders.
	heading = ngettext("{count} file on the clipboard", "{count} files on the clipboard", count).format(count=count)
	folders = {str(path.parent) for path in parsed}
	same_folder = len(folders) == 1
	shown = parsed[:MAX_NAMED_FILES]
	if count == 1:
		names = f"{_name(shown[0])}, {_kind(shown[0])}"
	else:
		names = ", ".join(_name(path) if same_folder else str(path) for path in shown)
	remaining = count - len(shown)
	if remaining > 0:
		# Translators: Ends a list of copied files when there are more files than are named.
		# {names} is the list of names and {count} is the number of files that are not named.
		names = ngettext("{names}, and {count} more", "{names}, and {count} more", remaining).format(
			names=names,
			count=remaining,
		)
	if same_folder:
		# Translators: The report of copied files that are all in one folder.
		# {heading} is for example "3 files on the clipboard", {folder} is the folder's path,
		# and {names} lists the file names.
		return _("{heading} from {folder}: {names}").format(heading=heading, folder=folders.pop(), names=names)
	# Translators: The report of copied files from different folders. {names} lists their full paths.
	return _("{heading}: {names}").format(heading=heading, names=names)
