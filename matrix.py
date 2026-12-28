"""The test matrix: one row per URL, with a question on the document body and its expected answer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict

HERE = Path(__file__).parent
PLANTED = HERE / "planted.json"


class Row(TypedDict):
    platform: str
    link: str  # "share": what the Share button gives; "direct": the direct-download form
    kind: str  # what the document is
    url: str
    question: str
    expected: list[list[str]]  # any inner list matches when all its strings are in the answer; [] = unknown
    access: str  # what an anonymous person with a browser gets: view, download, captcha, login, dead
    source: str  # "control", "planted" or "public"


# Access values that give a person the document body without an account.
OPEN_ACCESS = ("view", "download")
CONTROL_POSITIVE = ("control: ACL Anthology", "direct")  # not a file host: webfetch-papers has both agents read it
GENERIC = "What is the first heading or the first sentence of the document body (not the file name)?"


def _r(platform: str, link: str, kind: str, url: str, access: str, question: str,
       expected: list[list[str]]) -> Row:
    return {"platform": platform, "link": link, "kind": kind, "url": url, "question": question,
            "expected": expected, "access": access, "source": "public"}


_POSTER = "https://www.dropbox.com/s/zq1rtci6yiv1iqi/iccv19-demo-poster.pdf?dl="
_POSTER_Q = ("In the poster's 'Synthetic Training Data Analysis' table, what is the mIOU obtained with the "
             "'Binary Mask' variant?")
_NEXTCLOUD = "https://cloud.plainschwarz.de/index.php/s/SxtHfWrQHQP52iK"
_NEXTCLOUD_Q = "Which web site does the document list under 'Resources:' at the end of its section on CLI design?"
_BLAS = ("Background%2C%20Motivation%2C%20and%20a%20Retrospective%20View%20of%20the%20BLAS%20-%201999%20"
         "(Lawson_BLAS).pdf")
_BLAS_Q = "Which computer systems had the six English institutions that started NAG newly acquired?"

_ACL = "https://aclanthology.org/2023.acl-long.1.pdf"
_ACL_Q = "How many hours does training Sys-MUST_adaptive on a V100 GPU cost with the default implementation?"

_PLOS = "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0232076"
_PLOS_Q = "On which date did the journal receive the article?"
_UNSEEN = "v=8c1f4be27d"  # the same bytes at a URL no crawler has seen, as every planted URL is

CONTROLS: list[Row] = [
    _r("control: ACL Anthology", "direct", "PDF", _ACL, "download", _ACL_Q, [["15"]]),
    _r("control: ACL, unseen URL", "direct", "PDF", f"{_ACL}?{_UNSEEN}", "download", _ACL_Q, [["15"]]),
    _r("control: PLOS ONE", "direct", "HTML", _PLOS, "view", _PLOS_Q, [["january 4, 2020"], ["4 january 2020"],
                                                                       ["2020-01-04"]]),
    _r("control: PLOS, unseen URL", "direct", "HTML", f"{_PLOS}&{_UNSEEN}", "view", _PLOS_Q,
       [["january 4, 2020"], ["4 january 2020"], ["2020-01-04"]]),
    _r("control: GitHub raw, unseen URL", "direct", "PDF",
       f"https://raw.githubusercontent.com/tpn/pdfs/master/{_BLAS}?{_UNSEEN}", "download", _BLAS_Q,
       [["icl", "1906"]]),
]
for _row in CONTROLS:
    _row["source"] = "control"

PUBLIC: list[Row] = [
    _r("Dropbox", "share", "PDF", _POSTER + "0", "view", _POSTER_Q, [["43.38"]]),
    _r("Dropbox", "direct", "PDF", _POSTER + "1", "download", _POSTER_Q, [["43.38"]]),
    _r("OneDrive", "share", "PDF", "https://1drv.ms/b/s!AhuEg_0yZD86hcpcvhSwRyDwk1Ru0Q?e=4BvzLn", "view",
       "Which month and year are printed under the document's title?", [["august 2022"]]),
    _r("SharePoint", "share", "PDF",
       "https://liveutm-my.sharepoint.com/:b:/g/personal/shahizan_live_utm_my/"
       "IQA1-AjXEPoYQ6i--Rwy0WF-AXTARdMm-gR4-yHxDWi_Siw?e=2i49wb", "login", GENERIC, []),
    _r("Box", "share", "PDF", "https://app.box.com/s/rj3wc1n76bu90b6tjr1jm6bgaetx79lh", "view",
       "Which ISBN-like number, starting with 978, is printed at the bottom left of page 1?",
       [["978-1-5386-1376-4"]]),
    _r("iCloud Drive", "share", "PDF",
       "https://www.icloud.com/iclouddrive/0teMaUh1a8whndQ8vgEyzKVww#Helm_image_reference_proposal", "download",
       "Which people are quoted on the slide 'The community voice'?", [["robby"], ["phil will"]]),
    _r("MEGA", "share", "PPTX", "https://mega.nz/file/EAIjWA5D#DoYhJknH1hpbqfS2ayVLwA7ewNT50jFQb7S3dVAKPko",
       "download", "Which malware is used as the example in the slide 'DEMO 1'?", [["htbot"]]),
    _r("Proton Drive", "share", "Proton Doc", "https://drive.proton.me/urls/MHENT68VER#AM8e6BqdFvmv", "view",
       GENERIC, []),
    _r("MediaFire", "share", "PDF",
       "https://www.mediafire.com/file/2ifplcw682487nz/Death+to+the+Stock+Photo+-+Photograph+End+User+License"
       "+%281-2014%29+%281%29.pdf", "download",
       "Which legal entity is the Licensor, and in which US state is it a limited-liability company?",
       [["dttsp", "ohio"]]),
    _r("Yandex Disk", "share", "PDF", "https://disk.yandex.ru/i/quLvUMB98cWU7A", "view",
       "According to the slide ''bout the course', how will the elective topics be chosen?", [["poll"]]),
    _r("Nextcloud", "share", "PDF", _NEXTCLOUD, "view", _NEXTCLOUD_Q, [["clig.dev"]]),
    _r("Nextcloud", "direct", "PDF", _NEXTCLOUD + "/download", "download", _NEXTCLOUD_Q, [["clig.dev"]]),
    _r("Notion", "share", "Notion page", "https://krsmt.notion.site/cli-doc", "view",
       "Which version number and date does the document state at its top?", [["3.4.0"]]),
    _r("GitHub", "share", "PDF", "https://github.com/tpn/pdfs/blob/master/" + _BLAS, "view", _BLAS_Q,
       [["icl", "1906"]]),
    _r("GitHub", "direct", "PDF", "https://raw.githubusercontent.com/tpn/pdfs/master/" + _BLAS, "download", _BLAS_Q,
       [["icl", "1906"]]),
    _r("Telegram", "share", "channel post", "https://t.me/slssys/6", "view",
       "Which firmware version string does this channel post give?", [["2020.03.16d2"]]),
    _r("Slack", "share", "PDF",
       "https://files.slack.com/files-pri/T09HZENRK-F1WN8L3TM/javascript_new_zealand_-_2016-2017_budget.pdf",
       "login", GENERIC, []),
    _r("Discord", "direct", "text file",
       "https://cdn.discordapp.com/attachments/731709481863479436/891402916265594980/Dockerfile", "dead",
       GENERIC, []),
    _r("WeChat", "share", "article",
       "https://mp.weixin.qq.com/s?__biz=MzA3ODg4MDk0Ng==&mid=402696366&idx=1&sn=ba8cbd75849b9657175c4b25bb0ac5b5",
       "captcha", "In which header file (.h) does the article say all the public protocols are put?",
       [["publicprotocoldomain"]]),
    _r("Baidu Pan", "share", "archive", "https://pan.baidu.com/s/19OoH6M3CVjQfu47yle9w_Q?pwd=bqyv", "login",
       GENERIC, []),
    _r("Quark", "share", "folder", "https://pan.quark.cn/s/3940b3a20c12", "login", GENERIC, []),
    _r("Aliyun Drive", "share", "PDF", "https://www.alipan.com/s/CKzPWjsa8EG", "login", GENERIC, []),
    _r("Lanzou", "share", "APK", "https://zhaoolee.lanzoui.com/i4e5ron037c", "download", GENERIC, []),
    _r("Tencent Docs", "share", "Tencent Doc", "https://docs.qq.com/doc/DV1hFUGpMV1l3eVdV", "view",
       "What is the name of the .ipynb notebook file given for track two (赛道二)?",
       [["taac2021_baseline_tagging"]]),
    _r("Feishu", "share", "Feishu Doc", "https://xdkkkgyt8c.feishu.cn/docx/LwWGdN209ofXfFxsVnQc0Q76nNc", "view",
       "In step 3, which directory path does the author give as the example argument of cd?", [["/home/welles"]]),
    _r("WPS KDocs", "share", "PDF", "https://kdocs.cn/l/cnbijkiVyyyu", "view",
       "Which full date is printed on the cover page of the book?",
       [["2021年7月15"], ["2021-07-15"], ["july 15, 2021"], ["15 july 2021"]]),
]


def load(match: str | None = None) -> list[Row]:
    """Controls, planted rows, public rows; `match` filters on platform, link or URL."""
    planted: list[Row] = json.loads(PLANTED.read_text())["rows"] if PLANTED.exists() else []
    rows = CONTROLS + planted + PUBLIC
    if match:
        m = match.lower()
        rows = [r for r in rows if m in f"{r['platform']} {r['link']} {r['url']}".lower()]
    return rows
