# Building these docs

The site is built with [MkDocs](https://www.mkdocs.org/) and the Material theme from
the Markdown files in `docs/`.

```bash
pip install -r docs/requirements.txt
mkdocs serve             # live preview at http://127.0.0.1:8000
mkdocs build --strict    # what CI runs; fails on broken links
```

- The page list is `nav` in `mkdocs.yml`.
- The [command reference](../reference/cli.md) is generated from the argument parser in the
  MINT repository by `docs/_hooks/cli_reference.py`. It looks for MINT in `../MINT`, or in
  `$MINT_SRC`. To change the text, edit the help in `mint/cli/parser.py` there.
- Indent nested lists by four spaces, and leave a blank line before a list.

`.github/workflows/docs.yml` builds the site on pull requests and deploys it from
`master`.
