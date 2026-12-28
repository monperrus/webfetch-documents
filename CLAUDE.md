# webfetch-documents

- The tables of README.md are generated: after changing a `*_status.json`, run `python3 render_readme.py`. The numbers in its
  prose are not: check them against the tables.
- A row's expected answer never appears in its question or URL (`tests/test_grading.py` checks it), and is specific enough not
  to occur in a viewer page by chance.
- No URL may name the operator (own GitHub account, KTH OneDrive): it is sent to third parties.
- `too_many_requests` from Claude's tool can be our own pace: rerun the row alone before reading it as the site's limit.
- A harness failure (login, credits, CLI error) is never recorded as a result.
