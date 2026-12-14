# Lane: sync the generator literals to the runtime files

Repo: `C:/Users/minht/OneDrive/Desktop/snapandtrack` (branch `fix/category-style`).
Only file to edit: `tools/make_assets.py`.

## The defect

The end of `tools/make_assets.py` writes five files from embedded Python string literals:

```
write(app/shared/templates/base.html, BASE)
write(app/shared/templates/home.html, HOME)
write(app/login/templates/login.html, LOGIN)
write(app/login/templates/register.html, REGISTER)
write(app/static/base.css, CSS_BASE)
```

`BASE`, `LOGIN`, `REGISTER` and `CSS_BASE` have drifted from the real files. Running the generator today would silently undo shipped work:

- no `{% if user %}` guard around the header, so the signed-out title bar returns
- no `/account` links and no sidebar collapse button in the sidebar
- `<h2 class="auth-form-title">` instead of `<h1 class="hdr-title auth-form-title">` on both auth pages
- no `.auth-page .hdr-title{...}` line in `base.css`

## Do

Rebuild the `BASE`, `LOGIN`, `REGISTER` and `CSS_BASE` literals so each produces a string **byte-identical** to its current runtime file. Keep the file's existing style: `"\n".join([...])`, one list entry per line, double-quoted unless the line contains a `"`, in which case the file uses single quotes. Change nothing else. No comments. No new libraries.

## Hard rules

- NEVER run `tools/make_assets.py` and never import it. It writes files at import time. `python -m compileall` is allowed, importing is not.
- Do not edit the four runtime template/CSS files. They are the source of truth.
- No comments in code.

## Verify (acceptance check, quote the output)

Write a throwaway script `tools/_check_assets_sync.py` that, WITHOUT importing make_assets:

1. `ast.parse` the text of `tools/make_assets.py`;
2. find the module-level assignments to `BASE`, `HOME`, `LOGIN`, `REGISTER`, `CSS_BASE` and evaluate the right-hand side (literal-eval the list argument, then join with `"\n"`);
3. compare each with `open(<runtime path>, encoding="utf-8", newline="").read()` and print `NAME <first 16 hex of sha256> MATCH|DIFFERS`, one line each;
4. print nothing else.

Run it and paste all five lines. All must read `MATCH`. Then delete `tools/_check_assets_sync.py` and confirm with `git status --short tools/`.

## Answer shape

Two short lines back: what changed, and that the five lines are in this document. If `HOME` cannot be made to MATCH, leave `HOME` untouched and say so in one line.
