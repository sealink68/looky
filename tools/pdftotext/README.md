# pdftotext (portable)

`tools/scan.ps1` extracts table-of-contents text with **pdftotext** from the [Xpdf command-line tools](https://www.xpdfreader.com/download.html) (Glyph & Cog, GPL). No installer.

The script looks for `pdftotext.exe` in a `pdftotext` folder **next to `scan.ps1`** (in this repo that is `tools/pdftotext/`). A copy of the script in another folder, with only `toc_rules.json` beside it, uses `.\pdftotext\pdftotext.exe` there. If that file is missing it downloads the official Windows zip

`https://dl.xpdfreader.com/xpdf-tools-win-4.06.zip`

and copies `xpdf-tools-win-4.06/bin64/pdftotext.exe` here. That exe is standalone (no extra DLLs). The download needs internet once. If it fails, copy `bin64\pdftotext.exe` from that zip into this folder yourself.

The Windows build writes text as Latin1 (its built-in encoding). Dutch, French, German and English headings are covered. The script does not pass `-enc UTF-8`: that map is not in the official zip, and a missing map makes pdftotext fail.

The exe is not stored in git. Do not commit it.
