# A73: Post-freeze case discovery

This workstream screens claims first published from the 2026-11-30 v2 freeze through the sweep date. See [A73](../../../PROTOCOL.md) and [the v2 collection protocol](../../../v2/PROTOCOL_v2.md).

The sweep will run the shipped weekly intake, work through the page-read queue, and check public court dockets, CFTC and Kalshi notices, Polymarket posts, and on-chain analyst threads. Independent case groups with published wallet addresses take priority. Query results and failures will be logged here; case, claim, wallet, screening, and page-read outputs will go only to `dataset/v2/staging/v2_1/`.

This is a setup commit. The sweep and screening are not yet complete. Nothing here changes labels, hard negatives, or release tables.
