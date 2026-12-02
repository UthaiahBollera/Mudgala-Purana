# Derived reading editions

Each edition stores one UTF-8 JSON file at `<edition>/<khanda>/<chapter>.json`.
Each chapter contains a `sourceSha256` digest over the ordered Kannada source
verse IDs, shlokas, meanings and uncertainty markers, and a `meanings` object
keyed by canonical verse ID. Put prose meanings here, not transliterations of
Kannada. Keep source uncertainties, gaps, and omitted text explicit.

The export derives Devanagari shlokas from the existing Kannada-script Sanskrit,
not from the prose. Chapter links and availability reflect only complete
translation files. No source files, Kannada URLs, or full-book downloads change.
