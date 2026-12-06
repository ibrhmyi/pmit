# Proposed A73 clarifications

**2026-12-05 — page-read queue and post-freeze dates.** Treat the original queue as a retry ledger, not as automatic nominations for staging. Log every original row even if it predates A73, repeats a URL, or has no direct URL. Record a qualifying fresh claim only when its own first publication falls in the A73 window; a recent update, crawl date, or docket modification by itself does not qualify. Keep the freeze day inclusive for the direct sweep while leaving the shipped intake's strictly-after-freeze filter unchanged. A queued older page gets a read disposition, not a new screening decision.

**2026-12-05 — bounded public search.** Use the predeclared core and reserve queries in this folder as the A73 sweep matrix. The historical v2 query matrix applies to the old collection window, not to this new sweep. Keep the v2 stopping rule and report incomplete channels separately; no search result or blocked document is treated as fully read.
