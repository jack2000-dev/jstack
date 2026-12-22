// Draws data.json. All content arrives as data, so report text can never run as Typst code.
#let doc = json("data.json")
#let meta = doc.meta
#let accent = rgb(meta.accent)
#let tint = accent.lighten(92%)
#let ink = rgb("#1f2937")
#let muted = rgb("#6b7280")
#let hair = rgb("#e5e7eb")
#let tones = (good: rgb("#1a7f4b"), warn: rgb("#b45309"), bad: rgb("#b42318"), info: rgb("#475569"))
#let tone(name, other: accent) = tones.at(name, default: other)
#let hue(c) = if c == "accent" { accent } else if c == "tint" { tint } else { rgb(c) }

#set document(title: meta.title, author: meta.at("author", default: ""))
#set page(
  paper: if meta.page == "letter" { "us-letter" } else { "a4" },
  margin: (x: 52pt, top: 50pt, bottom: 54pt),
  footer: context {
    set text(size: 7.5pt, fill: muted)
    let mark = if meta.audience == "external" { "Confidential" } else { "Internal only" }
    if meta.at("client", default: "") != "" { mark += " · " + meta.client }
    grid(columns: (1fr, auto), mark, [#counter(page).display() / #counter(page).final().first()])
  },
)
#set text(
  font: ("Inter", "Helvetica Neue", "Arial", "Liberation Sans", "Noto Sans", "DejaVu Sans", "Libertinus Serif"),
  size: 10pt, fill: ink, lang: meta.at("lang", default: "en"),
)
#set par(leading: 0.68em, spacing: 0.95em)
#show heading: set text(fill: ink)
#show heading.where(level: 1): set text(size: 14pt)
#show heading.where(level: 2): set text(size: 13pt)
#show heading.where(level: 3): set text(size: 10.5pt, fill: accent)
#show heading: set block(above: 1.5em, below: 0.75em)

#let mono(body) = text(font: ("Menlo", "Consolas", "Liberation Mono", "DejaVu Sans Mono"), size: 0.86em, body)

#let runs(items) = for r in items {
  let body = if r.t == "\n" { linebreak() } else [#r.t]
  if r.at("c", default: false) { body = box(fill: rgb("#f3f4f6"), inset: (x: 2.5pt), outset: (y: 2.5pt), radius: 2pt, mono(body)) }
  if r.at("b", default: false) { body = strong(body) }
  if r.at("i", default: false) { body = emph(body) }
  if "l" in r { body = link(r.l, text(fill: accent, body)) }
  body
}

#let draw(it) = {
  let pt2(p) = (p.at(0) * 1pt, p.at(1) * 1pt)
  if it.k == "line" {
    let stroke = (paint: hue(it.color), thickness: it.width * 1pt, dash: if it.dash { "dashed" }, join: "round")
    place(top + left, curve(stroke: stroke, curve.move(pt2(it.pts.first())), ..it.pts.slice(1).map(p => curve.line(pt2(p)))))
  } else if it.k == "fill" {
    place(top + left, polygon(fill: hue(it.color), ..it.pts.map(pt2)))
  } else if it.k == "rect" {
    place(top + left, dx: it.x * 1pt, dy: it.y * 1pt, rect(
      width: it.w * 1pt, height: it.h * 1pt, fill: hue(it.fill), radius: it.at("radius", default: 0) * 1pt,
      stroke: if "stroke" in it { 0.8pt + hue(it.stroke) }))
  } else {
    let body = text(size: it.size * 1pt, fill: hue(it.color), it.text)
    if it.at("halo", default: false) { body = box(fill: white, inset: (x: 2pt, y: 1pt), body) }
    let side = (left: left, right: right, center: center).at(it.align)
    set par(leading: 0.35em)
    place(top + left, dx: it.x * 1pt, dy: it.y * 1pt, box(width: it.w * 1pt, height: it.h * 1pt, align(side + horizon, body)))
  }
}

#let canvas(b) = figure(alt: b.alt, block(breakable: false, above: 1.2em, below: 1.4em, width: 100%, {
  set align(left)
  if b.title != "" { block(below: 8pt, strong(text(size: 9.5pt, b.title))) }
  if b.legend.len() > 0 {
    block(below: 6pt, b.legend.map(l => box({
      box(width: 8pt, height: 8pt, fill: hue(l.color), radius: 1.5pt, baseline: 1pt)
      h(4pt)
      text(size: 8pt, fill: muted, l.name)
    })).join(h(14pt)))
  }
  align(center, block(width: b.w * 1pt, height: b.h * 1pt, { set align(left); b.items.map(draw).join() }))
}))

#let kpis(items) = {
  let n = calc.min(items.len(), if items.len() in (5, 6) { 3 } else { 4 })
  block(above: 1.1em, below: 1.3em, breakable: false, grid(
    columns: (1fr,) * n, gutter: 8pt, inset: 9pt, stroke: 0.6pt + hair,
    ..items.map(k => {
      set par(spacing: 5pt, leading: 0.5em)
      text(size: 8pt, fill: muted, k.label)
      parbreak()
      text(size: 15pt, weight: "bold", fill: tone(k.tone, other: ink), k.value)
      if k.note != "" { parbreak(); text(size: 8pt, fill: muted, k.note) }
    })))
}

#let steps(items) = for (i, s) in items.enumerate() {
  block(breakable: false, above: 8pt, below: 8pt, grid(columns: (20pt, 1fr), column-gutter: 8pt,
    circle(radius: 9pt, fill: accent, align(center + horizon, text(size: 8.5pt, weight: "bold", fill: white, str(i + 1)))),
    {
      set par(spacing: 5pt)
      v(3pt)
      strong(runs(s.title))
      if s.who != "" { h(6pt); text(size: 8pt, fill: muted, s.who) }
      if s.runs.len() > 0 { parbreak(); runs(s.runs) }
    }))
}

#let timeline(items) = block(above: 1em, below: 1.2em, for (i, e) in items.enumerate() {
  let last = i == items.len() - 1
  block(breakable: false, spacing: 0pt, stroke: none, grid(columns: (if items.all(e => e.at.len() <= 6) { 30pt } else { 78pt }, 14pt, 1fr), column-gutter: 4pt,
    text(size: 8.5pt, fill: muted, e.at),
    grid.cell(stroke: if not last { (left: 1pt + hair) }, inset: (bottom: if last { 0pt } else { 11pt }),
      place(top + left, dx: -3.5pt, dy: 1pt, circle(radius: 3.5pt, fill: tone(e.tone), stroke: 1.5pt + white))),
    pad(bottom: if last { 0pt } else { 11pt }, runs(e.runs))))
})

#let note(tone-name, body) = block(
  width: 100%, breakable: false, above: 1.1em, below: 1.2em, inset: (x: 11pt, y: 9pt), radius: (right: 4pt),
  fill: tone(tone-name).lighten(92%), stroke: (left: 2.5pt + tone(tone-name)), body)

#let render(b) = {
  if b.k == "h" { heading(level: b.lvl, runs(b.runs)) }
  else if b.k == "p" { par(runs(b.runs)) }
  else if b.k == "list" {
    let items = b.items.map(blocks => blocks.map(render).join())
    if b.ordered { enum(start: b.start, ..items) } else { list(marker: text(fill: accent, "•"), ..items) }
  } else if b.k == "table" {
    let cols = b.align.map(a => (left: left, right: right, center: center).at(a))
    set text(size: 9pt)
    set par(leading: 0.55em)
    block(above: 1em, below: 1.3em, breakable: b.rows.len() > 10, table(
      columns: b.widths.map(w => if w == 0 { auto } else { w * 1fr }),
      align: (x, _) => cols.at(x), inset: (x: 7pt, y: 6pt),
      stroke: (_, y) => (bottom: if y == 0 { 0.9pt + accent } else { 0.5pt + hair }),
      table.header(..b.head.map(c => strong(runs(c)))), ..b.rows.map(row => row.map(c => runs(c))).flatten()))
  }
  else if b.k == "code" { block(width: 100%, fill: rgb("#f6f7f9"), inset: 9pt, radius: 4pt, mono(raw(b.text, block: true))) }
  else if b.k == "note" { note(b.tone, b.body.map(render).join()) }
  else if b.k == "hr" { line(length: 100%, stroke: 0.5pt + hair) }
  else if b.k == "image" { figure(image(b.path, alt: b.alt, width: 100%), caption: if b.alt != "" { b.alt }, numbering: none) }
  else if b.k == "kpis" { kpis(b.items) }
  else if b.k == "steps" { steps(b.items) }
  else if b.k == "timeline" { timeline(b.items) }
  else if b.k == "canvas" { canvas(b) }
}

#grid(columns: (1fr, auto), align: (left + top, right + top), column-gutter: 16pt,
  {
    if meta.at("type", default: "") != "" { text(size: 8.5pt, weight: "bold", fill: accent, tracking: 0.6pt, upper(meta.type)); v(-2pt) }
    par(leading: 0.45em, text(size: 21pt, weight: "bold", meta.title))
  },
  if meta.at("logo", default: "") != "" { image(meta.logo, height: 30pt) })
#{
  let facts = (("Prepared for", "client"), ("Date", "date"), ("Prepared by", "author")).filter(f => meta.at(f.at(1), default: "") != "")
  set text(size: 8.5pt)
  grid(columns: (1fr, auto), align: horizon,
    facts.map(f => [#text(fill: muted, f.at(0)) #h(2pt) #strong(meta.at(f.at(1)))]).join(h(16pt)),
    if meta.at("status", default: "") != "" {
      box(fill: tone(meta.status), radius: 9pt, inset: (x: 9pt, y: 4pt),
        text(size: 8pt, weight: "bold", fill: white, meta.at("status_text", default: (good: "Healthy", warn: "Needs attention", bad: "Critical", info: "Information").at(meta.status))))
    })
  line(length: 100%, stroke: 1.2pt + accent)
}
#if doc.summary.len() > 0 {
  block(width: 100%, fill: tint, radius: 4pt, inset: 12pt, above: 1.2em, below: 1.4em, breakable: false, doc.summary.map(render).join())
}
#doc.blocks.map(render).join()
