# Submitting Clipboard Insight to the NVDA Add-on Store

The store is fed by [nvaccess/addon-datastore](https://github.com/nvaccess/addon-datastore). You submit an issue form for each release. A bot downloads the released `.nvda-addon`, reads its manifest, records its SHA256, scans it with VirusTotal, and opens a pull request. The rules are in the datastore's [submission guide](https://github.com/nvaccess/addon-datastore/blob/master/docs/submitters/submissionGuide.md).

The add-on ID is `maxlogicClipboardInsight`. No add-on in the store uses this ID or a similar one (checked on 2026-12-05).

## 1. Test in NVDA

The development junction `%APPDATA%\nvda\addons\maxlogicClipboardInsight` points to `clipboard-insight-nvda\addon`, so a restart is enough to test the code.

1. Restart NVDA. Check `%TEMP%\nvda.log` for errors that name `clipboardInsight`.
2. Copy a short sentence and press NVDA+C. NVDA reads the sentence, then its counts.
3. Press NVDA+C twice quickly. NVDA spells the sentence. Three times: it spells with character descriptions.
4. Copy a long text (more than 1024 characters). NVDA+C reports only the counts and ends with "Press twice quickly to read it." Press twice: NVDA reads the text. Control stops it at once.
5. Copy two files in File Explorer. NVDA+C says "2 files on the clipboard from", the folder, and the two names.
6. Copy a picture, for example with Windows+Shift+S. NVDA+C says there is no text or file content.
7. Press NVDA+S until NVDA says "Speech mode on-demand", then press NVDA+C. NVDA still reads the report. Press NVDA+S until it says "Speech mode talk".
8. Open Input gestures. The category Clipboard Insight holds the command.

To also test a real install, remove the junction (this does not touch the repo) and open `dist\maxlogicClipboardInsight-0.2.0.nvda-addon`:

```powershell
Remove-Item "$env:APPDATA\nvda\addons\maxlogicClipboardInsight"
```

## 2. Release on GitHub

The release must come from `main`, and the file must never change after you submit it. The store records its SHA256.

Commit everything first. The package is built from the working tree, so the tag only matches the package when the tree is clean. `git status --short` must print nothing before you build.

```powershell
cd "F:\projects\MaxLogic\NVDA MaxLogic Plugins\clipboard-insight-nvda"
git status --short
python -m pytest -q
python build.py
git status --short
git tag v0.2.0
git push origin main v0.2.0
gh release create v0.2.0 dist\maxlogicClipboardInsight-0.2.0.nvda-addon --title "Clipboard Insight 0.2.0" --notes-file docs\release-notes-0.2.0.md
```

Check that the file downloads without signing in:

```powershell
curl.exe -sIL -o NUL -w "%{http_code}\n" https://github.com/MaxLogic/clipboard-insight-nvda/releases/download/v0.2.0/maxlogicClipboardInsight-0.2.0.nvda-addon
```

It must print `200`.

## 3. Fill in the form

The form must be submitted in the browser. It adds the label that starts the bot, and an issue created through the GitHub API by an outside account does not get that label.

Sign in as the GitHub account `MaxLogic`, which owns the source repository. The first review checks that the submitter owns it. This link opens the form with every field filled in:

https://github.com/nvaccess/addon-datastore/issues/new?template=registerAddon.yml&title=%5BSubmit+add-on%5D%3A+Clipboard+Insight&download-url=https%3A%2F%2Fgithub.com%2FMaxLogic%2Fclipboard-insight-nvda%2Freleases%2Fdownload%2Fv0.2.0%2FmaxlogicClipboardInsight-0.2.0.nvda-addon&source-url=https%3A%2F%2Fgithub.com%2FMaxLogic%2Fclipboard-insight-nvda&publisher=MaxLogic&channel=stable&license-name=MIT&license-url=https%3A%2F%2Fgithub.com%2FMaxLogic%2Fclipboard-insight-nvda%2Fblob%2Fmain%2FLICENSE

| Field | Value |
| --- | --- |
| Title | `[Submit add-on]: Clipboard Insight` |
| Download URL | `https://github.com/MaxLogic/clipboard-insight-nvda/releases/download/v0.2.0/maxlogicClipboardInsight-0.2.0.nvda-addon` |
| Source URL | `https://github.com/MaxLogic/clipboard-insight-nvda` |
| Publisher | `MaxLogic` |
| Channel | `stable` |
| License Name | `MIT` |
| License URL | `https://github.com/MaxLogic/clipboard-insight-nvda/blob/main/LICENSE` |

The form asks for nothing else. The bot reads these from `manifest.ini` in the package:

| Manifest key | Value |
| --- | --- |
| `name` (add-on ID) | `maxlogicClipboardInsight` |
| `summary` (name shown in the store) | `Clipboard Insight` |
| `version` | `0.2.0` |
| `minimumNVDAVersion` | `2026.1` |
| `lastTestedNVDAVersion` | `2026.3` (a released NVDA version, so `stable` is allowed) |
| `description` and `changelog` | shown in the store as written in the manifest |

## 4. After submitting

- The bot comments on the issue. If validation fails, it posts the errors and closes the issue. Fix the manifest or the release, then submit a new form. A published version cannot be replaced, so a fix needs a higher version number.
- This is the first submission of `maxlogicClipboardInsight`, so a reviewer must approve it. That can take up to two weeks. They add the submitter to `submitters.json` for this ID.
- The package contains two compiled libraries (`_tiktoken.cp313-win_amd64.pyd` and `_regex.cp313-win_amd64.pyd`). If VirusTotal flags one of them, the submission waits for a manual security review. Answer on the issue that both are the unchanged files from the PyPI wheels `tiktoken-0.9.0-cp313-cp313-win_amd64.whl` and `regex-2026.6.28-cp313-cp313-win_amd64.whl` (compared byte for byte on 2026-12-05).
- Once the pull request merges, the add-on shows up in NVDA's Add-on Store within a few hours.

## Later releases

1. Bump `version` and rewrite `changelog` in `addon\manifest.ini`, and update `CHANGELOG.md`.
2. Build, tag `vX.Y.Z`, and create the GitHub release with the new package.
3. Submit the same form with the new download URL. After the first approval, later versions merge automatically.

Use the `beta` or `dev` channel for test builds, or when `lastTestedNVDAVersion` is an NVDA beta.

## After it is live

- Add an "Install from the NVDA Add-on Store" line to `README.md` and the user guide.
- Announce it on the NVDA add-ons list (https://nvda-addons.groups.io/g/nvda-addons) if you want feedback.
