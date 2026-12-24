# Asset credits

## Hero photograph

- File: `dashboard/static/hero.jpg`
- Title: *Southern Zamalek at Night*
- Photographer: Derek Gulbranson
- Source: https://commons.wikimedia.org/wiki/File:Southern_Zamalek_at_Night.jpg
- Original: https://upload.wikimedia.org/wikipedia/commons/e/e4/Southern_Zamalek_at_Night.jpg
- Licence: Creative Commons Attribution 2.0 Generic (CC BY 2.0) -
  https://creativecommons.org/licenses/by/2.0/
- Changes: cropped from the 12,620 x 1,666 panorama to a 5,331 x 1,666 window
  (16:5), scaled to 2,400 x 750 and re-encoded as JPEG for the dashboard banner.
  No content was added, removed or recomposited.
- Depicts: the Nile at Zamalek, Cairo, at night, with the river, the lit towers
  on the east bank and the 6th October bridge lights.

## Typeface

- Family: Cairo (variable, weights 200-1000)
- Files: `dashboard/static/cairo-arabic.woff2`, `cairo-latin.woff2`,
  `cairo-latin-ext.woff2`
- Source: Google Fonts, https://fonts.google.com/specimen/Cairo
- Licence: SIL Open Font License 1.1 - full text in `dashboard/assets/OFL-Cairo.txt`
- The three subset files are served from `dashboard/static/` so the dashboard
  loads no font from the network at runtime.

## Everything else

Icons are inline SVG masks defined in `dashboard/assets/styles.css`; charts are
drawn by Plotly from the published tables. No other third-party assets are used.
