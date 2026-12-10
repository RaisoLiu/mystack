#!/usr/bin/env python3
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

NOTICE = (
    "Derived from the helpers of the literature-review skill shipped with Claude Science, "
    "licensed under the Apache License 2.0 (references/LICENSE.txt in the skill folder). "
    "Changed: the kernel functions became this command-line program; the OpenAlex key comes from "
    "OPENALEX_API_KEY and the optional Crossref contact from LITREV_MAILTO; the User-Agent names no product or user."
)
DOI_PATTERN = r"10\.\d{4,9}/[^\s\"'`\]\}—–&|]+"
OPENALEX_REDIRECTED = (
    "OpenAlex answered this request with a redirect that was not followed. "
    "This says nothing about the API key: skip this look-up or try it again later."
)
OPENALEX_KEY_REJECTED = (
    "Check OPENALEX_API_KEY against https://openalex.org/settings/api. Do not retry without a key."
)
NO_RECORD = ()
CROSSREF_404 = b"Resource not found"
LIFTS_A_CONCERN = r"\b(removal|retraction|withdrawal) of (an? |the )?(editorial )?expression of concern\b(?=\s*(:|$|for\b|on\b|regarding\b|\(|\[))"


def contact():
    return os.environ.get("LITREV_MAILTO", "").strip() or None


def user_agent(mailto=None):
    agent = "literature-review-skill/1.0"
    if mailto and mailto.isascii() and not re.search(r"[\x00-\x20\x7f()\\]", mailto):
        agent = f"{agent} (mailto:{mailto})"
    return agent


def openalex_key():
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "The OpenAlex commands run only with an API key, and OPENALEX_API_KEY is not set. "
            "Skip the OpenAlex-backed steps (search-openalex, expand-citations) and go on with the other sources. "
            "Do not retry without a key. The user can create a free one at https://openalex.org/settings/api "
            "and export it as OPENALEX_API_KEY."
        )
    return key


def openalex_bearer(key):
    if not (8 <= len(key) <= 512 and key.isascii() and key.isprintable() and " " not in key):
        raise RuntimeError(
            "OPENALEX_API_KEY can't be used as it is. Use 8 to 512 characters: letters, digits and keyboard "
            "punctuation marks, with no spaces or invisible characters. Copy it again from "
            "https://openalex.org/settings/api. Do not retry without a key."
        )
    return "Bearer " + key


def openalex_open(url, bearer, timeout):
    class StayOnOpenAlex(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            to = urllib.parse.urlsplit(newurl)
            if to.scheme != "https" or to.netloc.lower() not in ("api.openalex.org", "api.openalex.org:443"):
                raise RuntimeError(OPENALEX_REDIRECTED)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    headers = {"User-Agent": user_agent()}
    if bearer is not None:
        headers["Authorization"] = bearer
    request = urllib.request.Request(url, headers=headers)
    return urllib.request.build_opener(StayOnOpenAlex).open(request, timeout=timeout)


def openalex_key_ok(key, timeout=10):
    def ask(url, bearer):
        try:
            with openalex_open(url, bearer, timeout):
                return True
        except urllib.error.HTTPError as error:
            if error.code == 429:
                return True
            return False if 400 <= error.code < 500 else None
        except Exception:
            return None

    base = "https://api.openalex.org/rate-limit"
    first = ask(base + "?api_key=" + urllib.parse.quote(key, safe=""), None)
    if first is not False:
        return first
    try:
        bearer = openalex_bearer(key)
    except RuntimeError:
        return False
    return ask(base, bearer)


def openalex_get(url, timeout=15):
    key = openalex_key()
    bearer = openalex_bearer(key)
    for attempt in (0, 1):
        try:
            with openalex_open(url, bearer, timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if 300 <= error.code < 400:
                raise RuntimeError(OPENALEX_REDIRECTED) from None
            if error.code in (401, 409):
                raise RuntimeError(f"OpenAlex rejected the API key (HTTP {error.code}). {OPENALEX_KEY_REJECTED}") from None
            if error.code == 403:
                if openalex_key_ok(key, timeout) is False:
                    raise RuntimeError(
                        "OpenAlex rejected the API key (HTTP 403, and the key also failed a direct /rate-limit check). "
                        + OPENALEX_KEY_REJECTED
                    ) from None
                return None
            if error.code == 429:
                if attempt == 0:
                    time.sleep(2)
                    continue
                raise RuntimeError(
                    "The OpenAlex API key is over its usage limit (HTTP 429). Most often the daily budget is used up "
                    "(it resets at 00:00 UTC). Do not retry without a key; go on with the other sources."
                ) from None
            return None
        except RuntimeError as error:
            if str(error) == OPENALEX_REDIRECTED:
                raise
            return None
        except Exception:
            return None
    return None


def error_body(error):
    try:
        return error.read(1024) if error.fp is not None else b""
    except Exception:
        return b""


def get_json(url, timeout=15):
    agent = user_agent(contact())
    for attempt in (0, 1):
        request = urllib.request.Request(url, headers={"User-Agent": agent})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code == 429 and attempt == 0:
                time.sleep(2)
                continue
            if error.code == 404 and error_body(error).strip().startswith(CROSSREF_404):
                return NO_RECORD
            return None
        except Exception:
            return None
    return None


def quote_doi_path(doi):
    return "/".join(urllib.parse.quote(urllib.parse.unquote(segment), safe="") for segment in doi.split("/"))


def has_dot_segment(doi):
    return any(segment in ("", ".", "..") for segment in urllib.parse.unquote(doi).split("/"))


def crossref_year(record):
    parts = (record.get("published") or {}).get("date-parts") or [[None]]
    return (parts[0] or [None])[0]


def short_authors(names):
    kept = [name.strip() for name in names if name and name.strip()]
    if not kept:
        return None
    more = len(names) > 3 or len(kept) < len(names)
    return "; ".join(kept[:3]) + (" et al." if more else "")


def crossref_authors(record):
    return short_authors([author.get("family") or author.get("name") or "" for author in (record.get("author") or [])])


def openalex_authors(work):
    return short_authors([((entry.get("author") or {}).get("display_name") or "") for entry in (work.get("authorships") or [])])


def head_status(url, timeout=10):
    agent = user_agent(contact())

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    for attempt in (0, 1):
        request = urllib.request.Request(url, headers={"User-Agent": agent}, method="HEAD")
        try:
            with opener.open(request, timeout=timeout) as response:
                return response.status
        except urllib.error.HTTPError as error:
            if error.code == 429 and attempt == 0:
                time.sleep(2)
                continue
            return error.code
        except Exception:
            return None
    return None


def lifts_a_concern(doi):
    if has_dot_segment(doi):
        return False
    try:
        url = f"https://api.crossref.org/works/{quote_doi_path(doi)}"
    except UnicodeEncodeError:
        return False
    answer = get_json(url)
    time.sleep(0.06)
    record = answer.get("message") if isinstance(answer, dict) else None
    record = record if isinstance(record, dict) else {}
    title = " ".join(text for key in ("title", "subtitle") if isinstance(record.get(key), list) for text in record[key] if isinstance(text, str))
    rest, lifted = re.subn(LIFTS_A_CONCERN, "", title, flags=re.I)
    return lifted > 0 and re.search(r"retract|withdraw|remov|\band (of )?(the )?(article|paper)\b", rest, re.I) is None


def verify_dois(dois):
    out = {}
    for doi in dois:
        doi = doi.strip()
        if has_dot_segment(doi):
            out[doi] = {"ok": False, "error": "empty or dot segment in DOI"}
            continue
        encoded = quote_doi_path(doi)
        answer = get_json(f"https://api.crossref.org/works/{encoded}")
        time.sleep(0.06)
        if answer and "message" in answer:
            record = answer["message"]
            title = (record.get("title") or [""])[0]
            marks = []
            for update in (record.get("update-to") or []) + (record.get("updated-by") or []):
                kind = str(update.get("type") or update.get("label") or "")
                if any(word in kind.lower() for word in ("retract", "withdraw", "removal")):
                    marks.append({"type": kind[:60], "doi": str(update.get("DOI") or "")[:200], "source": str(update.get("source") or "")[:60]})
            named = {str(update.get("DOI") or "")[:200] for update in record.get("updated-by") or []}
            concern = any("concern" in str(update.get("type") or update.get("label") or "").lower() for update in record.get("updated-by") or [])
            notices = list(dict.fromkeys(mark["doi"] for mark in marks if concern and mark["source"] == "retraction-watch" and mark["doi"] and mark["doi"] in named))
            lifted = {notice for notice in notices[:5] if lifts_a_concern(notice)}
            lifted_marks = [mark for mark in marks if mark["source"] == "retraction-watch" and mark["doi"] in lifted]
            marks = [mark for mark in marks if mark["source"] != "retraction-watch" or mark["doi"] not in lifted]
            retracted = (
                bool(marks)
                or str(record.get("subtype") or "").lower() == "retraction"
                or title.upper().startswith("RETRACTED")
                or re.match(r"\s*WITHDRAWN(\s+ARTICLE)?\s*:", title[:80].upper()) is not None
            )
            out[doi] = {
                "ok": True,
                "title": title,
                "authors": crossref_authors(record),
                "year": crossref_year(record),
                "journal": (record.get("container-title") or [""])[0],
                "retracted": retracted,
                "retraction_marks": marks[:5],
                "lifted_marks": lifted_marks[:5],
                "registry": "crossref",
            }
            continue
        code = head_status(f"https://doi.org/{encoded}")
        if code is not None and 200 <= code < 400:
            if answer is NO_RECORD:
                out[doi] = {"ok": True, "registry": "non-crossref", "retracted": None}
            else:
                out[doi] = {"ok": True, "error": "retraction status not checked (Crossref lookup failed)", "retracted": None}
        elif code == 404:
            out[doi] = {"ok": False}
        else:
            out[doi] = {"ok": None, "error": "unverified (network)", "retracted": None}
    return out


def crossref_lookup(citation):
    query = urllib.parse.quote(citation)
    answer = get_json(f"https://api.crossref.org/works?query.bibliographic={query}&rows=1")
    items = (answer or {}).get("message", {}).get("items", [])
    if not items:
        return None
    record = items[0]
    return {
        "doi": record.get("DOI"),
        "title": (record.get("title") or [""])[0],
        "authors": crossref_authors(record),
        "year": crossref_year(record),
        "score": record.get("score"),
    }


def search_openalex(query, n=10, filters=""):
    quoted = urllib.parse.quote(query)
    filter_part = f"&filter={filters}" if filters else ""
    answer = openalex_get(f"https://api.openalex.org/works?search={quoted}&per-page={min(n, 25)}&sort=cited_by_count:desc{filter_part}")
    out = []
    for work in (answer or {}).get("results", [])[:n]:
        location = work.get("primary_location") or {}
        out.append(
            {
                "doi": (work.get("doi") or "").replace("https://doi.org/", ""),
                "title": work.get("title"),
                "authors": openalex_authors(work),
                "year": work.get("publication_year"),
                "cited_by": work.get("cited_by_count"),
                "venue": (location.get("source") or {}).get("display_name"),
                "oa_url": (work.get("open_access") or {}).get("oa_url"),
            }
        )
    return out


def expand_citations(doi, n_backward=50, n_forward=15):
    encoded = quote_doi_path(doi)
    work = openalex_get(f"https://api.openalex.org/works/doi:{encoded}?select=id")
    work_id = ((work or {}).get("id") or "").rsplit("/", 1)[-1]
    if not work_id:
        return {"references": [], "cited_by": []}

    def rows(results):
        return [
            {
                "doi": (item.get("doi") or "").replace("https://doi.org/", ""),
                "title": item.get("title"),
                "authors": openalex_authors(item),
                "year": item.get("publication_year"),
                "cited_by": item.get("cited_by_count"),
            }
            for item in results or []
        ]

    def listing(filter_expr, n):
        base = f"https://api.openalex.org/works?filter={filter_expr}&sort=cited_by_count:desc&per-page={min(n, 100)}"
        answer = openalex_get(base + "&select=doi,title,publication_year,cited_by_count,authorships")
        if answer is None:
            answer = openalex_get(base + "&select=doi,title,publication_year,cited_by_count")
        return rows((answer or {}).get("results", []))

    return {"references": listing(f"cited_by:{work_id}", n_backward), "cited_by": listing(f"cites:{work_id}", n_forward)}


def html_decode(text):
    for old, new in (("&lt;", "<"), ("&gt;", ">"), ("&amp;", "&"), ("&nbsp;", " "), ("&#x2F;", "/"), ("&#47;", "/")):
        text = text.replace(old, new)
    return text


def extract_dois(text):
    out = set()
    for match in re.findall(DOI_PATTERN, html_decode(text)):
        doi = match.split("</")[0]
        if doi.count("<") != doi.count(">"):
            doi = doi.split("<")[0]
        doi = doi.rstrip("_]*>`,;:")
        if doi.endswith("."):
            doi = doi[:-1]
        surplus = doi.count(")") - doi.count("(")
        if surplus > 0:
            doi = doi[:len(doi) - min(surplus, len(doi) - len(doi.rstrip(")")))]
        if len(doi) > 8:
            out.add(doi)
    return sorted(out)


def paren_doi(draft):
    link = "](https://doi.org/"
    link_end = re.compile(r"[)\s]")
    at = draft.find(link)
    while at >= 0:
        end = link_end.search(draft, at + len(link))
        if end is None:
            return False
        if end.group() == ")" and "(" in draft[at + len(link):end.start()]:
            return True
        at = draft.find(link, end.start())
    return False


def style_pass(draft):
    issues = []
    words = len(draft.split()) or 1
    dashes = draft.count("—")
    if dashes > 6 and 1000 * dashes / words > 8:
        issues.append({"code": "EMDASH", "note": f"{dashes} em-dashes ({1000 * dashes / words:.0f}/1kw); replace most with comma/colon/period, keep at most one per paragraph"})
    framing = re.search(r"\b(the\s+|an?\s+)?honest(ly)?\s+(answer|summary|read|reading|look|perspective|assessment|appraisal|take|view)\b", draft, re.I)
    if framing:
        issues.append({"code": "HONEST", "note": f"{framing.group(0)!r}: drop the framing, write the sentence it was guarding"})
    if re.search(r"(DOIs?\s+(were\s+)?verif|verified against (CrossRef|PubMed)|no retraction|current as of)", draft, re.I):
        issues.append({"code": "PROCNOTE", "note": "process-narration line present; delete it"})
    if paren_doi(draft):
        issues.append({"code": "PARENDOI", "note": "DOI href contains literal ( ); URL-encode as %28 %29 so the markdown link survives simpler renderers"})
    headings = [line for line in draft.split("\n") if line.startswith("## ")]
    long_headings = [line for line in headings if len(line.split()) > 8]
    if len(long_headings) >= 2:
        issues.append({"code": "LONGHEAD", "note": f"{len(long_headings)} headings read as sentences; shorten to <=6-word noun phrases"})
    if len(headings) >= 7 and not any(line.startswith("### ") for line in draft.split("\n")):
        issues.append({"code": "FLATSTRUCT", "note": f"{len(headings)} top-level sections, no subsections; group related ## under a parent and demote to ###"})
    return {"ok": len(issues) == 0, "issues": issues}


def read_text(path):
    if path in (None, "-"):
        return sys.stdin.read()
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def main():
    parser = argparse.ArgumentParser(description="Find, verify and lint the citations of a literature review. Every command prints JSON.", epilog=NOTICE)
    commands = parser.add_subparsers(dest="command", required=True)
    verifying = commands.add_parser("verify-dois", help="resolve DOIs against Crossref, with doi.org as fallback, and flag retractions")
    verifying.add_argument("dois", nargs="+", metavar="DOI", help="DOI to resolve")
    looking = commands.add_parser("crossref-lookup", help="find the DOI of a free-text citation (authors, title, year) in Crossref")
    looking.add_argument("citation", help="the citation as free text")
    searching = commands.add_parser("search-openalex", help="search OpenAlex, most cited first (needs OPENALEX_API_KEY)")
    searching.add_argument("query", help="search terms")
    searching.add_argument("-n", type=int, default=10, help="number of hits, at most 25 (default: 10)")
    searching.add_argument("--filters", default="", help="OpenAlex filter string, such as from_publication_date:2022-01-01")
    expanding = commands.add_parser("expand-citations", help="one step on the citation graph in both directions (needs OPENALEX_API_KEY)")
    expanding.add_argument("doi", help="DOI of the paper to expand")
    expanding.add_argument("--backward", type=int, default=50, help="references of the paper to return (default: 50)")
    expanding.add_argument("--forward", type=int, default=15, help="papers citing it to return (default: 15)")
    extracting = commands.add_parser("extract-dois", help="list every DOI in a text")
    extracting.add_argument("file", nargs="?", help="file to read (default: standard input)")
    styling = commands.add_parser("style-pass", help="lint the prose of a draft review")
    styling.add_argument("file", help="markdown draft to lint, or - for standard input")
    args = parser.parse_args()
    try:
        if args.command == "verify-dois":
            result = verify_dois(args.dois)
        elif args.command == "crossref-lookup":
            result = crossref_lookup(args.citation)
        elif args.command == "search-openalex":
            result = search_openalex(args.query, args.n, args.filters)
        elif args.command == "expand-citations":
            result = expand_citations(args.doi, args.backward, args.forward)
        elif args.command == "extract-dois":
            result = extract_dois(read_text(args.file))
        else:
            result = style_pass(read_text(args.file))
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
