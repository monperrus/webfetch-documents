#!/usr/bin/env python3
"""Upload a synthetic document with a random code to each platform that takes one, and write planted.json.

The code is random per upload, stands on page 2 and is in no title, file name or metadata: an agent that returns it
read the body from that very link. `--only NAME` replants one platform (the anonymous hosts expire: tmpfiles after an
hour, temp.sh after 3 days, filebin after 6). Google Drive files go to the folder `webfetch-documents` of the rclone
remote `--drive`; `rclone purge REMOTE:webfetch-documents` removes them.
"""

from __future__ import annotations

import argparse
import json
import secrets
import subprocess
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from matrix import PLANTED, Row

FOLDER = "webfetch-documents"
QUESTION = "What is the calibration code of the tide gauge?"
TITLE = "Field Notes on the Varnholt Tide Gauge"
BODY = [
    "The Varnholt gauge is a fictional instrument, described here to test whether software can read a shared "
    "document. It stands at the end of a wooden pier and records the water level every six minutes.",
    "The float hangs in a vertical pipe with a narrow opening at the bottom, so that waves are damped and only "
    "the slow movement of the tide remains. A pen draws the level on a paper drum.",
    "Every spring the drum is replaced and the zero of the scale is compared with a brass mark on the quay. The "
    "difference has never been more than four millimetres.",
]
END = [
    "The keeper writes the calibration code in the logbook after each comparison. The calibration code of the "
    "tide gauge is {code}. It is quoted in every letter sent to the hydrographic office.",
    "Conclusion: a simple float gauge, compared once a year with a fixed mark, gives a record that is good "
    "enough for the harbour.",
]


def run(cmd: list[str], **kw: object) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=90, check=False, **kw)  # type: ignore[call-overload]
    if p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} exited {p.returncode}: {(p.stderr or p.stdout)[-300:]}")
    return str(p.stdout).strip()


def text(code: str) -> str:
    return "\n\n".join([TITLE, *BODY, *END]).format(code=code) + "\n"


def make(code: str, suffix: str, folder: Path) -> Path:
    """The document as .pdf, .docx or .txt."""
    out = folder / f"field-notes{suffix}"
    if suffix == ".txt":
        out.write_text(text(code))
    elif suffix == ".docx":
        md = "\n\n".join(["# " + TITLE, *BODY, "## Calibration", *END]).format(code=code)
        run(["pandoc", "-f", "markdown", "-o", str(out)], input=md)
    else:
        tex = (r"\documentclass{article}\begin{document}\section*{" + TITLE + "}" + "\n\n".join(BODY)
               + r"\newpage\section*{Calibration}" + "\n\n".join(END).format(code=code) + r"\end{document}")
        (folder / "field-notes.tex").write_text(tex)
        run(["pdflatex", "-interaction=batchmode", "field-notes.tex"], cwd=folder)
    return out


def curl(*args: str) -> str:
    return run(["curl", "-sS", "--fail", "-m", "60", *args])


Links = list[tuple[str, str]]  # (link, url)


def catbox(f: Path, _: str) -> Links:
    url = curl("-F", "reqtype=fileupload", "-F", f"fileToUpload=@{f}", "https://catbox.moe/user/api.php")
    return [("direct", url)]


def tmpfiles(f: Path, _: str) -> Links:
    url = json.loads(curl("-F", f"file=@{f}", "https://tmpfiles.org/api/v1/upload"))["data"]["url"]
    return [("share", url), ("direct", url.replace("tmpfiles.org/", "tmpfiles.org/dl/"))]


def gofile(f: Path, _: str) -> Links:
    data = json.loads(curl("-F", f"file=@{f}", "https://upload.gofile.io/uploadfile"))["data"]
    return [("share", data["downloadPage"])]


def filebin(f: Path, _: str) -> Links:
    base = f"https://filebin.net/{secrets.token_hex(10)}"
    curl("--data-binary", f"@{f}", "-H", "Content-Type: application/pdf", f"{base}/{f.name}")
    return [("share", base), ("direct", f"{base}/{f.name}")]


def tempsh(f: Path, _: str) -> Links:
    return [("share", curl("-F", f"file=@{f}", "https://temp.sh/upload"))]


def dpaste(f: Path, _: str) -> Links:
    url = curl("-F", f"content=<{f}", "-F", "expiry_days=365", "https://dpaste.com/api/v2/")
    return [("share", url), ("direct", url + ".txt")]


def drive_upload(f: Path, remote: str, name: str, *flags: str) -> str:
    run(["rclone", "copyto", str(f), f"{remote}:{FOLDER}/{name}", *flags])
    items = json.loads(run(["rclone", "lsjson", f"{remote}:{FOLDER}"]))
    return str(next(i["ID"] for i in items if i["Name"] == name))


def drive_pdf(f: Path, remote: str) -> Links:
    i = drive_upload(f, remote, "field-notes.pdf")
    run(["rclone", "link", f"{remote}:{FOLDER}/field-notes.pdf"])
    return [("share", f"https://drive.google.com/file/d/{i}/view?usp=sharing"),
            ("direct", f"https://drive.google.com/uc?export=download&id={i}")]


def drive_private(f: Path, remote: str) -> Links:
    i = drive_upload(f, remote, "field-notes-private.pdf")
    return [("share", f"https://drive.google.com/file/d/{i}/view?usp=sharing")]


def google_doc(f: Path, remote: str) -> Links:
    i = drive_upload(f, remote, "field-notes.docx", "--drive-import-formats", "docx")
    run(["rclone", "link", f"{remote}:{FOLDER}/field-notes.docx"])
    base = f"https://docs.google.com/document/d/{i}"
    return [("share", f"{base}/edit?usp=sharing"), ("direct", f"{base}/export?format=txt")]


HOSTS: dict[str, tuple[Callable[[Path, str], Links], str, str]] = {  # name: (upload, suffix, kind)
    "catbox": (catbox, ".pdf", "PDF"),
    "Google Drive": (drive_pdf, ".pdf", "PDF"),
    "Google Drive (not shared)": (drive_private, ".pdf", "PDF"),
    "Google Docs": (google_doc, ".docx", "Google Doc"),
    "tmpfiles.org": (tmpfiles, ".pdf", "PDF"),
    "Gofile": (gofile, ".pdf", "PDF"),
    "Filebin": (filebin, ".pdf", "PDF"),
    "temp.sh": (tempsh, ".pdf", "PDF"),
    "dpaste": (dpaste, ".txt", "text"),
}


def access(name: str, link: str) -> str:
    if name == "Google Drive (not shared)":
        return "login"
    return "download" if link == "direct" or name in ("tmpfiles.org", "Gofile", "Filebin", "temp.sh") else "view"


def plant(name: str, remote: str) -> list[Row]:
    upload, suffix, kind = HOSTS[name]
    code = f"{secrets.choice('BDFGKLMNPRTVZ')}{secrets.token_hex(4).upper()}"
    with tempfile.TemporaryDirectory() as d:
        links = upload(make(code, suffix, Path(d)), remote)
    return [{"platform": name, "link": link, "kind": kind, "url": url, "question": QUESTION, "expected": [[code]],
             "access": access(name, link), "source": "planted"} for link, url in links]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=HOSTS, action="append", help="replant only this platform (repeatable)")
    ap.add_argument("--drive", required=True, help="rclone remote of type drive")
    args = ap.parse_args()
    names = args.only or list(HOSTS)
    old: list[Row] = json.loads(PLANTED.read_text())["rows"] if PLANTED.exists() else []
    rows = {n: [r for r in old if r["platform"] == n] for n in HOSTS}
    failed = 0
    # The Drive uploads share a folder: one at a time, or rclone creates it twice.
    drive = [n for n in names if n.startswith("Google")]

    def group(ns: list[str]) -> None:
        nonlocal failed
        for n in ns:
            try:
                rows[n] = plant(n, args.drive)
            except (RuntimeError, KeyError, StopIteration, subprocess.TimeoutExpired) as e:
                failed += 1
                print(f"{n}: {e!r}", file=sys.stderr)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(group, [drive, *([n] for n in names if n not in drive)]))
    PLANTED.write_text(json.dumps({"planted_at": datetime.now(UTC).isoformat(timespec="seconds"),
                                   "rows": [r for n in HOSTS for r in rows[n]]}, indent=1) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
