## WORLD_HEAT Bibliography Toolkit

This folder hosts the bibliography experiences powering the WORLD_HEAT research stack. It pairs curated views (`helt.html`, `bil.html`) with the raw exports (`*.bib`, `g.txt`) and a landing page (`index.html`) so you can inspect, edit, diff, and export the references that anchor your writing.

### Files at a Glance
| Path | Purpose |
| --- | --- |
| `helt.html` | “Verified Bibliography” reader. A narrative, journal-style UI that renders each reference with tags, BibTeX, search/filter controls, and spans in-text highlights. It now loads every BibTeX source (`g.txt`, `bibliography_generated.bib`, `bibliography_final.bib`, `deepseek_bibtex_20260218_b8692d.txt`) and tracks counts dynamically. |
| `bil.html` | Mobile-first BibTeX IDE. Supports editing, status notes, tagging, duplicates detection, iframe previews of URLs, and exports with `% status/note/source` metadata. |
| `poml-ide.html`, `diff_ide.html`, `diff_viewer.html`, `epir.html` | Experimental interfaces in the project; keep them around for context/potential alignment. |
| `index.html` | New hub landing page that links to every interface and dataset, plus live counts of the exports. |
| `g.txt`, `bibliography_*`, `deepseek_bibtex_20260218_b8692d.txt`, `bibliography_sanity_report.json` | Original BibTeX dumps and sanity outputs. They feed the readers above and can be downloaded/fetched directly. |

### Running the toolkit
Because the HTML viewers fetch local data files, they require HTTP. From this directory:

```sh
# quick check (Python)
python -m http.server 8000

# or with Node.js
npx http-server -p 8000
```

Then open `http://localhost:8000/index.html` in your browser. From there:

1. Use **Index** to jump between `helt`, `bil`, the experimental editors, and raw data downloads.
2. In **helt**, search and filter across the complete merged dataset; tap “BibTeX” to copy, and the corrected/verified badges note manual updates.
3. In **bil**, edit entries, toggle source/status chips, preview URL content, and export dump files that include verification notes.

> ❗️ **Reminder**: Opening these files via `file://` will break the data imports because `fetch()` is blocked for local files. Always load the hub through `http://localhost:8000` (or similar) before using `helt`, `bil`, or the other pages.

### Data flow
1. Core references originate in `g.txt`, `bibliography_generated.bib`, `bibliography_final.bib`, and the archived DeepSeek export.
2. Both `helt.html` and `bil.html` now load these sources asynchronously (with lightweight parsing) so every interface shares the same data backbone while tracking provenance per entry.
3. `index.html` counts each source and lists it alongside the UIs for quick navigation.

### Contributions & Notes
- **Verification metadata**: `bil` stores status/note/source per entry and exports them along with the BibTeX to highlight verified vs unverified citations.
- **Duplicates awareness**: The mobile IDE highlights duplicate keys that exist across multiple sources so you can reconcile them.
- **Future work**: You can build on this README by documenting additional workflows (diffs inside `diff_ide.html`, prompt linking in `poml-ide.html`, etc.).

### Checklist before sharing
- Run the UI via HTTP so fetch calls succeed.
- Use `bil.html`’s export tool (`📁` button) if you need a single text file annotated with proofs of verification or notes for coauthors.
- Reference this README (or keep it versioned) whenever you update the data sources or interfaces so the landing page stays accurate.
