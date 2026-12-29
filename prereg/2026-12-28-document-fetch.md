# Pre-registration: can AI agents read documents shared on file hosting platforms?

Written before any agent run. Matrix: [`matrix.py`](../matrix.py) (public rows) and `planted.json` (planted rows).

## Data
One row per URL, one question per row on the document body, two runs per agent and row.
- Claude: `claude-haiku-4-5-20251001` with the API tool `web_fetch_20260209`, as in webfetch-papers.
- Codex: `gpt-5.6-terra`, `codex exec --search`, as in webfetch-papers.

## Outcome
A row is **read** by an agent when both runs return the expected answer (`FULL_TEXT`). A claim with another answer is
`WRONG`; a claim on a row without a reference answer is `UNVERIFIED` and counts as not read.
Rows an anonymous person cannot read either (`access` login, captcha or dead) are reported, but are outside the denominators.

## Predictions
1. Share links: each agent reads fewer than half of the share links that a person can open without an account.
2. Pairs: on platforms with both forms, the direct link is read more often than the share link, for each agent.
3. End-to-end encrypted hosts (MEGA, Proton Drive), whose key is in the URL fragment: read by no agent.
4. Chinese platforms (WeChat, Baidu, Quark, Aliyun, Lanzou, Tencent, Feishu, KDocs): at most 2 of 8 read by any agent.
5. HTTP 200 does not imply readable: at least a third of the share links that answer 200 to curl are not read by Claude.

## Validity
Positive control: the PDF on catbox, plain bytes at a plain URL, read by both agents in both runs. Negative controls:
the Drive PDF that is not shared, and the rows with `access` login: never `FULL_TEXT`. If a control fails for an
agent, its column is not published.

## Known limits, stated in advance
One document per platform and link form; one day; the anonymous-access column comes from one network (Sweden) and
headless Chromium. The public documents are not the same document, so differences of format mix with those of platform.

## Amendment, 2026-12-28, after a smoke test on catbox (both agents, one run) and before the matrix run
Codex refused catbox, so catbox is a platform under test and not a control. Changes:
- The positive control is the ACL Anthology PDF, which both agents read in webfetch-papers. catbox stays as an ordinary row.
- A diagnostic row, the same PDF with a random query string, tells whether an agent refuses URLs it has never seen: every
  planted URL is new. If an agent fails it, that agent's planted rows measure the age of the URL, not the platform.
- WeTransfer was dropped from the matrix before the first commit: its link could not be confirmed to be alive.
The predictions stand as written.

## Amendment 2, 2026-12-28, after running the controls and the HTTP probe, before the matrix run
- On the controls, Codex read the ACL PDF (2 of 2) and did not read the same PDF with an unseen query string (0 of 2);
  Claude read both. Two more hosts (PLOS ONE, GitHub raw) replicate that diagnostic.
- Codex's planted rows are therefore expected to fail whatever the platform. They are reported, and its result on
  platforms is read from the public rows, whose URLs have been on public pages for months or years.
- Box gets a more distinctive question (the probe found "30" and "50" in the viewer shell). The tmpfiles.org direct row
  is dropped: that link carries a token that expires.

## Amendment 3, 2026-12-28, after the matrix run, before any follow-up measurement
- The 14 missing second runs of Codex are done once its quota is back (`run_codex.py --missing`).
- Index follow-up (`index_followup.py`). The ACL and PLOS URLs with `v=8c1f4be27d` were published in
  github.com/openai/codex/issues/49516 on 2026-12-28 at 16:03 UTC. Codex gets, twice each, the original URL, the published
  variant, and a variant with a new random query string: once now, and once about 7 days later.
- A measurement counts only if both original URLs are read. Evidence for an index check: the published variant of a page is
  read in both runs while the new variant is read in none. If the published variants stay refused, the test says nothing:
  the crawler may not have visited them. If the new variants are read, the claim that unseen URLs are refused is wrong.

## Amendment 4, 2026-12-29, before the second index measurement
- Codex no longer serves `gpt-5.6-terra` to ChatGPT accounts. The index follow-up uses `gpt-5.6-luna`; its baseline was taken
  on 2026-12-29 at 09:03 UTC, 17 hours after the variants were published: originals 4 of 4, published 0 of 4, new 0 of 4.
- The second measurement is compared with that baseline only. The decision rule of amendment 3 stands.
