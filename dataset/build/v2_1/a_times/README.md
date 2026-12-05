# PMIT v2.1 exact news times (A71)

This folder stages evidence for the Polymarket day-fallback cases fixed in
`scope.csv`. The A71 outputs will be a market-question mapping and a
verification log in the format of `dataset/logs/event_time_verification.csv`.
Only times supported by both the cited source and an independent publisher
can replace a day fallback.

This setup does not change any cuts or verify any times. The workstream lead
will apply the verified outputs and rebuild the release tables.
