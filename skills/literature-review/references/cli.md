# litrev.py commands

Run `python3 scripts/litrev.py <command>` from the skill's folder.
Every command prints JSON on standard output. A command that cannot
run (no OpenAlex key, a rejected key, a used-up budget, a redirect)
prints the reason on standard error and exits with status 2.

## verify-dois DOI...

Resolves each DOI against Crossref, with a doi.org HEAD request as
fallback for DataCite, mEDRA and arXiv DOIs. Returns one object per DOI.

| field | meaning |
|---|---|
| `ok` | `true`: the DOI resolves. `false`: it does not resolve (likely a fabrication or a typo), or it has an empty or dot segment and was not looked up. `null`: it could not be checked (network, 5xx); do not call it fabricated. |
| `title`, `authors`, `year`, `journal` | From the Crossref record. `authors` is the first three family names, then `et al.` |
| `registry` | `crossref` on a Crossref hit. `non-crossref` only when Crossref answered that it has no such record and doi.org resolves the DOI. |
| `retracted` | `true` or `false` only on a Crossref hit. `null` when the registry is not Crossref, the Crossref look-up failed, or the DOI could not be checked. |
| `retraction_marks` | Up to five of the entries that made `retracted` true, each `{type, doi, source}`. `doi` is the record at the other end: the notice when the DOI you checked is the paper. Empty when the mark is the subtype or the title alone. |
| `lifted_marks` | Up to five entries left out because their notice only lifts an expression of concern. |
| `error` | Why the answer is partial, such as `retraction status not checked (Crossref lookup failed)`. With that error the DOI may still be Crossref's, and retracted. |

`retracted` is true when the record has an entry of type retraction
(a partial one too), withdrawal or removal under `updated-by` or
`update-to`, a `subtype` of retraction, or a title that starts
RETRACTED, WITHDRAWN: or WITHDRAWN ARTICLE:. Corrections, errata and
expressions of concern do not count. Crossref can leave an old
retraction entry beside a later correction, so read the record before
you rely on the flag.

## crossref-lookup "CITATION"

Finds the DOI of a free-text citation (authors, title, year). Returns
the top Crossref match as `{doi, title, authors, year, score}`, or
`null`. Use it when you have a citation's details but not its DOI.
It is the alternative to guessing.

## search-openalex QUERY [-n N] [--filters F]

Searches OpenAlex, most cited first. Returns up to `N` hits (25 at
most) as `{doi, title, authors, year, cited_by, venue, oa_url}`.
`--filters` is an OpenAlex filter string, such as
`from_publication_date:2022-01-01`. Needs `OPENALEX_API_KEY`.

## expand-citations DOI [--backward N] [--forward N]

One step on the citation graph in both directions, from OpenAlex.
`references` is the paper's own bibliography, most cited first.
`cited_by` is the papers that cite it. Each entry is
`{doi, title, authors, year, cited_by}`. Both lists are empty when
OpenAlex does not know the DOI. Needs `OPENALEX_API_KEY`.

## extract-dois [FILE]

Lists every DOI in a text, from a file or standard input. Feed the
list to `verify-dois`.

## style-pass FILE

A deterministic lint of a draft. Returns `{ok, issues}`, each issue a
`{code, note}`. It always exits with status 0: it is a lint, not a gate.

| code | the draft has |
|---|---|
| `EMDASH` | many em-dashes |
| `HONEST` | "the honest answer" framing |
| `PROCNOTE` | a process-narration line, such as "DOIs verified" |
| `PARENDOI` | a DOI link with literal parentheses in the href |
| `LONGHEAD` | headings that read as sentences |
| `FLATSTRUCT` | seven or more `##` sections and no `###` |
