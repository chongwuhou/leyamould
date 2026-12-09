"""Retire exact, unsourced legacy marketing cards, not editor-authored numbers."""
from html.parser import HTMLParser

_COUNTRY = ("Countries Served", "Países atendidos")
_DELIVERED = ("Moulds Delivered", "Molds Delivered", "Moldes entregados")
OLD_STATS = {("60+", title) for title in _COUNTRY} | {("500+", title) for title in _DELIVERED}
SHIPPING = {
    ("🌍 Do you ship internationally?", "Yes, we serve 60+ countries worldwide."):
        "Share the destination and delivery requirements with your mould enquiry.",
    ("🌍 ¿Realizan envíos internacionales?", "Sí, atendemos a más de 60 países."):
        "Indique el destino y los requisitos de entrega en su consulta sobre el molde.",
}


def company_stats(rows):
    # Extra fields (e.g. evidence or a review note) distinguish an owner row.
    return [row for row in rows if not (isinstance(row, dict) and set(row) == {"label", "title"}
            and isinstance(row["label"], str) and isinstance(row["title"], str)
            and (row["label"], row["title"]) in OLD_STATS)]


def shipping_answer(question, answer):
    return SHIPPING.get((question, answer), answer)


def _known_cards(route):
    if route == "/products/":
        labels = (("40+", ("COUNTRIES SERVED", "PAÍSES ATENDIDOS", "Países atendidos")),
                  ("2000+", ("MOULDS DELIVERED", "MOLDES ENTREGADOS", "Moldes entregados")))
        return {'<div class="catalog-stats">': {
            f"<div><strong>{n}</strong><span>{title}</span></div>": "" for n, titles in labels for title in titles}}
    if route == "/about/":
        return {'<div class="mould-about-stats">': {
            f'<div class="mould-about-stat"><span class="number">{n}</span><span class="label">{title}</span></div>': ""
            for n, title in OLD_STATS}}
    if route in ("/contact/", "/request-sample/"):
        badges = {f'<div class="trust-badge"><span class="badge-number">{n}</span><span class="badge-label">{title}</span></div>': ""
                  for n, title in OLD_STATS}
        answers = {}
        for (q, old), new in SHIPPING.items():
            prefix = f'<div class="faq-item"><p class="faq-q">{q}</p><p class="faq-a">'
            answers[prefix + old + "</p></div>"] = prefix + new + "</p></div>"
        return {'<div class="trust-row" aria-label="LEYA MOULD at a glance">': badges,
                '<div class="faq-list">': answers}
    return {}


class _LegacyCards(HTMLParser):
    """Record byte-preserving splice offsets; match actual children, never script/comments/attributes."""
    void = set("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self, source, known):
        super().__init__(convert_charrefs=False)
        self.source, self.known, self.stack, self.edits = source, known, [], []
        self.lines = [0] + [i+1 for i, char in enumerate(source) if char == "\n"]

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1] if self.stack else None
        hidden = (parent and parent[2]) or tag in {"template", "script", "style", "noscript"} or any(
            name == "hidden" or (name == "aria-hidden" and value == "true") for name, value in attrs)
        if not hidden and parent and tag == "div":
            line, col = self.getpos()
            offset = self.lines[line-1] + col
            for old, new in self.known.get(parent[1], {}).items():
                if self.source.startswith(old, offset):
                    self.edits.append((offset, offset + len(old), new))
                    break
        if tag not in self.void:
            self.stack.append((tag, self.get_starttag_text(), hidden))

    def handle_startendtag(self, tag, attrs):
        pass  # Candidate cards and their wrappers always have explicit closing tags.

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break


def retire_legacy_company_cards(route, markup):
    known = _known_cards(route)
    if not known or not any(opener in markup for opener in known):
        return markup
    parser = _LegacyCards(markup, known)
    parser.feed(markup)
    parser.close()
    for start, end, replacement in reversed(parser.edits):
        markup = markup[:start] + replacement + markup[end:]
    return markup

