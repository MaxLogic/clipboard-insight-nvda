import importlib.util
import logging
import subprocess
import sys
import types
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ScaffoldTests(unittest.TestCase):
	def test_manifest_metadata(self):
		manifest_path = ROOT / "addon" / "manifest.ini"
		self.assertTrue(manifest_path.exists())
		manifest = manifest_path.read_text(encoding="utf-8")
		self.assertIn("name = maxlogicClipboardInsight", manifest)
		self.assertIn('summary = "Clipboard Insight"', manifest)
		self.assertIn("docFileName = readme.html", manifest)

	def test_expected_files_exist(self):
		for relative in (
			"README.md",
			"CHANGELOG.md",
			"build.py",
			"addon/doc/en/readme.md",
			"addon/globalPlugins/clipboardInsight.py",
			"addon/lib/clipboardInsightLib/__init__.py",
		):
			self.assertTrue((ROOT / relative).exists(), relative)

	def test_docs_include_long_text_behavior(self):
		for relative in ("README.md", "addon/doc/en/readme.md"):
			text = (ROOT / relative).read_text(encoding="utf-8")
			self.assertIn("Press `NVDA+C` twice to read the full text", text)
			self.assertIn("tiktoken", text)
			self.assertIn("o200k_base", text)
			self.assertIn("estimated", text)
			self.assertIn("does not save clipboard contents", text)
			# NVDA's own log records spoken text at these levels, so the privacy note must say so.
			self.assertIn("Input/output or Debug", text)

	def test_build_creates_addon_package(self):
		result = subprocess.run(
			[sys.executable, "build.py"],
			cwd=ROOT,
			text=True,
			capture_output=True,
		)
		self.assertEqual(result.returncode, 0, result.stderr)
		self.assertIn(".nvda-addon", result.stdout)
		self.assertTrue(any((ROOT / "dist").glob("maxlogicClipboardInsight-*.nvda-addon")))

	def test_package_contains_addon_files(self):
		result = subprocess.run([sys.executable, "build.py"], cwd=ROOT, check=True, capture_output=True, text=True)
		package = Path(result.stdout.strip().splitlines()[-1])
		with zipfile.ZipFile(package) as archive:
			names = set(archive.namelist())
		self.assertIn("manifest.ini", names)
		self.assertIn("globalPlugins/clipboardInsight.py", names)
		self.assertIn("lib/tiktoken/_tiktoken.cp313-win_amd64.pyd", names)
		self.assertIn("lib/tiktoken/LICENSE", names)
		self.assertIn("LICENSE", names)
		self.assertIn("THIRD-PARTY-NOTICES.md", names)
		self.assertIn("lib/clipboardInsightLib/_i18n.py", names)
		self.assertFalse([name for name in names if "__pycache__" in name or name.endswith(".pyc")])
		self.assertIn("lib/tiktoken_ext/data/o200k_base.tiktoken", names)
		self.assertIn("lib/tiktoken_ext/openai_public.py", names)
		self.assertTrue(any(name.startswith("lib/regex/") for name in names))
		self.assertIn("doc/en/readme.html", names)
		self.assertNotIn("doc/en/readme.md", names)

	def test_global_plugins_does_not_contain_dependency_packages(self):
		global_plugins = ROOT / "addon" / "globalPlugins"
		dependency_packages = {"clipboardInsightLib", "tiktoken", "tiktoken_ext"}
		self.assertFalse(dependency_packages.intersection(path.name for path in global_plugins.iterdir()))

	def test_global_plugin_imports_with_nvda_stubs(self):
		addon_handler = types.SimpleNamespace(initTranslation=lambda: None)
		api = types.SimpleNamespace(getClipData=lambda: "")
		ctypes_stub = types.ModuleType("ctypes")
		ctypes_stub.windll = types.SimpleNamespace()
		ctypes_stub.create_unicode_buffer = lambda size: [""] * size
		wintypes_stub = types.ModuleType("wintypes")
		ctypes_stub.wintypes = wintypes_stub
		global_plugin_handler = types.ModuleType("globalPluginHandler")
		global_plugin_handler.GlobalPlugin = type("GlobalPlugin", (), {})
		script_handler = types.SimpleNamespace(
			getLastScriptRepeatCount=lambda: 0,
			script=lambda **kwargs: lambda func: func,
		)
		speech = types.SimpleNamespace(speakSpelling=lambda *args, **kwargs: None)
		speech_commands = types.SimpleNamespace(CallbackCommand=object)
		log_handler = types.SimpleNamespace(log=logging.getLogger("clipboardInsightTests"))
		ui = types.SimpleNamespace(message=lambda text: None)
		queue_handler = types.SimpleNamespace(eventQueue=None, queueFunction=lambda queue, func, *args: func(*args))
		original = {
			name: sys.modules.get(name)
			for name in (
				"addonHandler", "api", "ctypes", "ctypes.wintypes", "globalPluginHandler", "logHandler",
				"scriptHandler", "speech", "speech.commands", "ui", "queueHandler",
			)
		}
		sys.modules["logHandler"] = log_handler
		sys.modules["speech.commands"] = speech_commands
		sys.modules["addonHandler"] = addon_handler
		sys.modules["api"] = api
		sys.modules["ctypes"] = ctypes_stub
		sys.modules["ctypes.wintypes"] = wintypes_stub
		sys.modules["globalPluginHandler"] = global_plugin_handler
		sys.modules["scriptHandler"] = script_handler
		sys.modules["speech"] = speech
		sys.modules["ui"] = ui
		sys.modules["queueHandler"] = queue_handler
		try:
			path = ROOT / "addon" / "globalPlugins" / "clipboardInsight.py"
			sys.path.insert(0, str(ROOT / "addon"))
			spec = importlib.util.spec_from_file_location("globalPlugins.clipboardInsight", path)
			module = importlib.util.module_from_spec(spec)
			module.__dict__["_"] = lambda text: text
			spec.loader.exec_module(module)
			self.assertTrue(hasattr(module, "GlobalPlugin"))
			source = path.read_text(encoding="utf-8")
			self.assertNotIn("kb:NVDA+alt+upArrow", source)
			self.assertNotIn("kb:NVDA+alt+downArrow", source)
		finally:
			for name, value in original.items():
				if value is None:
					sys.modules.pop(name, None)
				else:
					sys.modules[name] = value
			try:
				sys.path.remove(str(ROOT / "addon"))
			except ValueError:
				pass


if __name__ == "__main__":
	unittest.main()
