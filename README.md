# MINT docs

Source of the [MINT](https://github.com/calmchem/MINT) manual (MkDocs + Material).

```bash
pip install -r docs/requirements.txt
git clone https://github.com/calmchem/MINT.git ../MINT   # CLI reference is generated from its parser
mkdocs serve                                              # or: MINT_SRC=/path/to/MINT mkdocs serve
mkdocs build --strict
```

CI (`.github/workflows/docs.yml`) needs a `MINT_REPO_TOKEN` secret: a fine-grained token with read access to `calmchem/MINT`.
