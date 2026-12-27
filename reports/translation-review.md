# Vietnamese translation review

## Coverage rule

Every English Markdown file has one row in `translation-review.jsonl`. A row is
`approved` only after its Vietnamese page has been read against the English
source and corrected where needed. The ledger stores hashes of both files;
`review_ledger.py` resets approval to `pending` whenever either file changes.
Missing translations and translations tied to an older source revision are
also `pending`.

Automated checks are leads for review, not semantic approval. Each page review
must cover the prose, HTML text, captions, infobox values, names and Tolkien
terms, numbers, links, citations, and quotations. A correction is followed by
the corpus audit and translation QA. Pages with QA findings are reviewed first;
the remaining pages still require a full read.

## Baseline, 2026-12-27

The repository's existing English and Vietnamese trees contain 46,869 page
pairs. All pairs have matching source revision IDs and content hashes, and the
hard corpus audit reports zero failures. The paragraph checker examined
156,844 paragraphs and flagged 1,683 distinct pages (details in
`translation-qa.jsonl`): 1,541 unchanged English
paragraphs, 756 terminology findings, 78 word joins, 69 spacing findings,
18 number findings, 5 emphasis findings, and 3 stray-tag findings. Some
findings may be false positives, and an unflagged page may still have poor
Vietnamese.

Semantic review approvals: **9 of 46,869**. The live English refresh is in
progress; regenerate the QA findings and the ledger after it finishes. No new
machine translations should be published as reviewed merely because they pass
the automated checks.

The live inventory at this checkpoint contains 47,197 reader pages. Compared
with the committed corpus, 406 page IDs are new, 78 have gone, and 2,402 have
newer revisions. These counts describe the incoming English work, not
completed Vietnamese translations or review approvals.

## Repeatable review cycle

1. Refresh English pages and remove translations for changed source revisions.
2. Translate missing pages with the configured model route and compare every
   translated passage with its English source.
3. Run `tgw audit --lang vi` and `tgw qa`; inspect and correct every finding.
4. Review every remaining page, record the approval in the ledger, and rebuild
   it to confirm that the source and translation hashes still match.
5. Repeat when a source revision or a translation changes. The ledger then
   reopens that page automatically.

The full audit queue is the set of `pending` ledger rows, including pages with
no automated finding. Work through `source_changed_or_missing`, then
`structural_error`, then `qa_finding`, then `routine`; within each group use
path order so no page is silently skipped. A review records the reviewer,
date, and a short note. The approval count and the remaining count are reported
after each batch. The cycle is complete only when every current page is
approved and the corpus audit passes.

After comparing and correcting a page, record it with:

```sh
python3 .github/scripts/review_ledger.py --corpus . \
  --qa reports/translation-qa.jsonl \
  --approve main/V/Vi.md --reviewer Codex \
  --note 'Compared all text and links with the English revision.'
```

Regenerate the QA report before approvals. Rebuilding the ledger without
`--approve` retains valid approvals and reopens pages whose hashes or QA
findings changed.
