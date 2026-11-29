# Line color processing and client storage

Raw GTFS, HRDF, NeTEx, PDFs and comparison images must be processed by GitHub Actions, never by the mobile client. Keep raw downloads temporary and evidence in Actions artifacts. Do not publish raw archives to GitHub Pages.

Publish only a compact versioned JSON catalog of validated colors, keyed by year, operator, mode and line (SLNID where available). Preserve provenance in a separate evidence index. Do not replace validated entries with candidates. The client should cache the last successful catalog and use neutral styling for unknown lines. Use HTTP compression where supported and conditional requests where available. Measure actual serialized and compressed sizes before deployment. Target <= 2 MB uncompressed for 10,000 records; this is a design target, not a measured result.

No deployment or merge is authorized by this design note. HRDF parsing and SBB extraction still require implementation and tests.
