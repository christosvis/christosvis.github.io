# Practical Marketing Science: book source

Bookdown source for <https://visvardis.com/practical-marketing-science-book/>.

The original source files were lost. These were rebuilt in December 2026 from
the published pages and the Markdown copy in the knowledge library. Prose, code,
headings, links and figure captions match the published book. The chunk labels,
the plot style, the hidden setup code and the small functions that print numbers
inside sentences (`f2`, `r`, `g` in `index.Rmd`) are reconstructions.

## Build

Needs R with `bookdown` and `reticulate`, pandoc, and Python 3.12 or later.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python fit_models.py        # once: fits the Part III models into _cache/
RETICULATE_PYTHON=.venv/bin/python Rscript -e 'bookdown::render_book("index.Rmd")'
```

The result is in `_book/`. To publish everything, copy it over
`../practical-marketing-science-book/` and run `python3 seo_build.py` from the
repo root, which adds the analytics, icons, SEO tags, author bar and clean links.

## Things to know

- Refitting the Bayesian models changes some numbers slightly in Chapters 10 to
  12 (for example a search ROI of 6.52 instead of 6.54), because sampling
  depends on library versions. A few interval ends in Chapter 6 move too, and those in
  Chapter 7 change on every build because that simulation is not seeded.
  Numbers inside sentences in Chapters 10 and 12 update themselves; numbers
  typed into the text do not, so reread those chapters after a full republish.
- `92-checklists.Rmd` repeats each chapter's checklist. Change both.
