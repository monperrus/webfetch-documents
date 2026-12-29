---
name: read-shared-links
description: Read a Google Docs link, or a PDF on GitHub, that WebFetch cannot read as given. Use BEFORE fetching any docs.google.com/document link (one shared with "anyone with the link" is readable without a login), any github.com or raw.githubusercontent.com link that ends in .pdf, and whenever WebFetch answers that a PDF is compressed, binary or FlateDecode.
license: MIT
---

# Read shared links

Share links open a viewer made for a browser: a fetch returns the page without the document. Rewrite the link first.

## Google Docs

```
given:  https://docs.google.com/document/d/ID/edit?usp=sharing
fetch:  https://docs.google.com/document/d/ID/export?format=txt
```

- Keep only the ID; drop `/edit`, `/view`, the query string and the fragment.
- Google answers with a redirect to a `googleusercontent.com` host. WebFetch reports it and stops: fetch the URL it gives.
- This works when anyone with the link can view the document. A sign-in page means that it is not shared that way: say so.
- Drive files (`drive.google.com/file/d/ID`) are another case, and this does not work for them.

## PDF on GitHub

```
given:  https://github.com/USER/REPO/blob/REF/path/file.pdf
fetch:  https://raw.githubusercontent.com/USER/REPO/REF/path/file.pdf
```

- WebFetch does not decode a PDF: it saves the file and gives its path. Do not fetch again: open that path with the Read tool, or
  run `pdftotext -layout PATH -`.
- For a private repository, use `gh`.

## When it does not work

- The API tool `web_fetch` refuses a URL that is not already in the conversation (`url_not_in_prior_context`). Give the user
  the rewritten link and ask them to paste it.
- If the document still cannot be read, say so and ask for the file. Never answer from the title or the preview.
