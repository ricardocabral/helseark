# Helseark website

GitHub Pages serves [helseark.com](https://helseark.com/) from the `docs/`
directory of this branch. The site is static. Fonts, images, diagrams and
scripts are local. Only the invented checkup appears in the demo.

## Update the handbook

1. Review the [public skill and examples](https://github.com/ricardocabral/helseark/tree/main/skills/helseark)
   and [scope](https://github.com/ricardocabral/helseark/blob/main/SCOPE.md)
   before updating the corresponding English and Brazilian Portuguese guides
   in `publisher/handbook/`. Keep the two editions in sync. The navigation
   and diagrams come from the handbook builder.
2. Use Python 3.11 or later from this branch's root. No dependencies are needed.

   ```sh
   python3 -B publisher/site.py
   python3 -B publisher/site.py --check
   python3 -B publisher/handbook/check.py --source-repo . --source-ref origin/main
   python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
   ```

   The last check of repository links needs a local ref for `origin/main`.
   A single-branch clone can point `--source-repo` at another clone.

3. Preview [Portuguese](http://127.0.0.1:8000/), [English](http://127.0.0.1:8000/en.html)
   and both handbooks. Try a result, check its source and change language
   within an article on mobile and desktop. If a route changes, review
   redirects and obsolete output before publishing. The checker reports
   missing and unexpected HTML files.
4. Review the generated diff and sitemap. Save content changes together
   with generated pages. Verify the public URLs after the Pages build.

## Homepage and assets

Edit `docs/index.html` and `docs/en.html` directly. Keep the domain in
`docs/CNAME`, the empty `docs/.nojekyll` and [font notices](docs/assets/FONT-LICENSES.txt).
The type and page layout follow [Klenodi](https://klenodi.com/), formerly Rikdom.
The Helseark logo and icons come from the
[project's brand assets](https://github.com/ricardocabral/helseark/tree/main/docs/brand).

## Source map

Paths in this table refer to [the skill repository](https://github.com/ricardocabral/helseark).

| Handbook topic | Public sources |
| --- | --- |
| First draft and local validation | `skills/helseark/references/tutorial.md`, `examples/README.md`, `skills/helseark/references/schemas.md`, and the sample CSV, profile, Bundle, citations, and review note |
| Installation, drafting, review, queries, corrections | `README.md`, `skills/helseark/SKILL.md`, `instructions.md`, `prompts/`, `references/how-to.md`, and `references/portable-query.md` |
| File contracts and checks | `skills/helseark/references/schemas.md`, `references/portable-files.md`, `schemas/`, and `definitions/` |
| FHIR, terminology, and mapping | `skills/helseark/references/modeling.md`, `references/terminology.md`, `vocabulary/README.md`, `examples/checkup/`, and `examples/terminology/` |
| Evidence and privacy | `skills/helseark/instructions.md`, `docs/explanation/evidence-and-review.md`, and the skill section of `docs/explanation/privacy-and-agent-boundaries.md` |
| Experimental CLI | `SCOPE.md`, `docs/optional-cli.md`, `docs/tutorials/`, `docs/how-to/`, `docs/reference/README.md`, and `agent-kit/README.md` |

Unqualified skill-relative paths in the table are inside `skills/helseark/`.
