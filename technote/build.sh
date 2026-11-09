#!/bin/sh
# Tech note PDF from README.md; needs pandoc and typst (brew install pandoc typst).
set -eu
cd "$(dirname "$0")"
sed 's/ PDF version: .*$/ Code: [github.com\/themilan1337\/spherex-flag-checker](https:\/\/github.com\/themilan1337\/spherex-flag-checker)./' README.md |
  pandoc -f markdown-implicit_figures -t typst --shift-heading-level-by=-1 --template template.typ \
    -V footer="SPHEREx flags in QR2 and DR1 · 22 December 2026" |
  # an image stays on the page of its caption
  sed 's/^#box(image(\(.*\)))$/#block(sticky: true, image(\1))/' |
  typst compile --root . - spherex_flags_qr2_dr1.pdf
