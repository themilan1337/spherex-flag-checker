#set document(title: "$title$", author: ("Milan Gorislavets", "Kamilya Mukhametkaliyeva"))
#set page(
  paper: "us-letter",
  margin: (top: 0.6in, bottom: 0.62in, x: 0.9in),
  footer: context [
    #set text(font: "Helvetica Neue", size: 7.5pt, fill: rgb("#5c6470"))
    #grid(columns: (1fr, auto),
      [$footer$],
      counter(page).display("1 / 1", both: true))
  ],
)
#set text(font: "STIX Two Text", size: 9.5pt, fill: rgb("#191919"), lang: "en")
#set par(justify: true, leading: 0.55em, spacing: 0.8em)
#set list(spacing: 0.55em, indent: 0.2em)
#show heading: set text(font: "Helvetica Neue", weight: "bold")
#show heading.where(level: 1): it => block(above: 1.35em, below: 0.65em, text(size: 11pt, it.body))
#show heading.where(level: 2): it => block(above: 1.35em, below: 0.65em, text(size: 11pt, it.body))
#show link: set text(fill: rgb("#1f5fae"))
#show raw: set text(font: "Menlo", size: 1.02em)
#show raw.where(block: true): it => block(sticky: false, width: 100%, fill: rgb("#f4f6f8"), inset: (x: 9pt, y: 7pt), radius: 3pt, it)
#set table(stroke: (x, y) => (
  top: if y == 0 { 0.9pt + rgb("#191919") } else if y == 1 { 0.5pt + rgb("#191919") } else { 0.3pt + rgb("#e4e7ec") },
  bottom: 0.3pt + rgb("#e4e7ec")), inset: (x: 4.5pt, y: 3.6pt))
#show table: set text(font: "Helvetica Neue", size: 7.6pt)
#show table: set par(justify: false, leading: 0.45em)
#show table.cell.where(y: 0): set text(weight: "bold")
#show figure: set block(breakable: false, above: 1em, below: 1em)
#show figure.caption: it => block(width: 100%, align(left, text(size: 8.6pt, fill: rgb("#3a424d"), it.body)))
// a table caption stands above its table and must not be left alone at the foot of a page
#show par: it => if it.body.has("children") and it.body.children.first() in (strong[Table 1.], strong[Table 2.]) {
  block(sticky: true, it)
} else { it }
#show quote: it => block(inset: (left: 10pt, y: 2pt), stroke: (left: 1.6pt + rgb("#1f5fae")), it.body)

#let horizontalrule = v(0.3em)

#text(font: "Helvetica Neue", size: 7.8pt, weight: "bold", fill: rgb("#1f5fae"))[TECH NOTE]
#v(-0.1em)
#block(below: 0.8em, par(justify: false, leading: 0.45em, text(font: "Helvetica Neue", size: 16pt, weight: "bold")[$title$]))
#line(length: 100%, stroke: 0.9pt + rgb("#191919"))

$body$
