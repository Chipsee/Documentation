"""PDF manuals: which pages get one, and the download button on them.

Every page gets a PDF unless its metadata says ``:pdf-build: False``. The metadata also sets
the cover and the file name:

``:pdf-title:``, ``:pdf-subtitle:``
    the cover's title and subtitle, the page title by default.
``:pdf-type:``
    the kind of product, shown on the cover and in the footer: ``ipc``, ``displays``,
    ``hmi display``, ``rugged tablet`` or ``rugged laptop``.
``:pdf-revision:``
    a revision shown on the cover.
``:pdf-filename:``
    the PDF's name, next to the page's HTML, the page name by default.

The PDFs are rendered from the built HTML by tools/build_pdfs.py, which reads the pages
from pdf_manifest.json, written here at the end of the build.
"""

import json
import posixpath
import re
from pathlib import Path

from urllib.parse import urlsplit

from markupsafe import escape

from specs import SPECS

MANIFEST = "pdf_manifest.json"
HELPDESK_URL = "https://chipsee.com/helpdesk/"

BUTTON = (
    '<a class="md-content__button md-icon pdf-download" style="margin:0;float:right;" href="{href}" download title="Download PDF">'
    '<img src="{icon}" alt="Download PDF" width="40" height="40"></a>'
)

HERO_INSERT = re.compile(r"(</h1>(?:\s*<p\b[^>]*\brubric\b[^>]*>.*?</p>)?)", re.S)
NA_VALUE = re.compile(r"^(?:n/?a|no|none|not supported)\b", re.I)


def _platform(data: dict) -> str:
    for p in data.get("products", []):
        val = (p.get("platform") or "").strip()
        if val:
            return val
    return ""


def _short_display(sp: dict[str, str]) -> str:
    size = sp.get("Display Size", "").strip()
    res = re.sub(r"\s*\([^)]*\)", "", sp.get("Display Resolution", "")).strip()
    parts = [p for p in (size, res) if p and not NA_VALUE.match(p)]
    return " · ".join(parts)


def _short_power(sp: dict[str, str]) -> str:
    val = (sp.get("Power Input") or sp.get("Power IN") or "").strip()
    if not val or NA_VALUE.match(val):
        return ""
    v = re.sub(r"\s*\([^)]*\)", "", val).strip()
    v = re.sub(r"^from\s+", "", v, flags=re.I)
    v = re.split(r"[;,]", v)[0].strip()
    return v[:36]


def _short_interfaces(sp: dict[str, str]) -> str:
    tokens = []
    rs232 = sp.get("RS232", "")
    rs485 = sp.get("RS485", "")
    can = sp.get("CAN", "")
    uart = sp.get("UART", "")
    if (rs232 and not NA_VALUE.match(rs232)) or re.search(r"RS232", uart, re.I):
        tokens.append("RS232")
    if (rs485 and not NA_VALUE.match(rs485)) or re.search(r"RS485", uart, re.I):
        tokens.append("RS485")
    if can and not NA_VALUE.match(can):
        tokens.append("CAN FD" if re.search(r"CAN\s*FD", can, re.I) else "CAN")
    elif re.search(r"\bCAN\b", uart):
        tokens.append("CAN")
    lan = sp.get("LAN", "")
    if lan and not NA_VALUE.match(lan):
        m = re.search(r"(\d+)\s*x", lan, re.I)
        cnt = f"{m.group(1)}x " if m and int(m.group(1)) > 1 else ""
        if re.search(r"gbe|giga|1000|1\s*gbps|2\.5\s*g", lan, re.I):
            tokens.append(f"{cnt}GbE")
        elif re.search(r"100\s*m", lan, re.I):
            tokens.append(f"{cnt}100M LAN")
        else:
            tokens.append(f"{cnt}LAN")
    return " · ".join(tokens)


def _is_product_page_url(url: str) -> bool:
    """True only when shop_url points to a specific product page, not the bare homepage."""
    url = (url or "").strip()
    if not url:
        return False
    parts = urlsplit(url)
    return bool(parts.netloc and parts.path.strip("/"))


def _price_amount(data: dict) -> str:
    prices = []
    for p in data.get("products", []):
        raw = p.get("price")
        if raw in (None, ""):
            continue
        try:
            val = float(raw)
        except (TypeError, ValueError):
            continue
        if val > 0:
            prices.append((val, (p.get("currency") or "USD").strip()))
    if not prices:
        return ""
    val, currency = min(prices, key=lambda x: x[0])
    amount = f"{val:.2f}"
    return f"${amount}" if currency == "USD" else f"{amount} {currency}"


def render_product_hero(pagename: str, data: dict, pdf_href: str | None) -> str:
    sp = {s["name"]: s["value"] for s in data.get("specs", [])}
    values = [
        _platform(data),
        _short_display(sp),
        _short_power(sp),
        _short_interfaces(sp),
    ]
    values = [v for v in values if v]

    left_parts = []
    amount = _price_amount(data)
    if amount:
        left_parts.append(
            f'<div class="product-hero__price">'
            f'<span class="product-hero__price-prefix">From</span>'
            f'<span class="product-hero__price-amount">{escape(amount)}</span>'
            f"</div>"
        )
    if values:
        chips = "".join(
            f'<span class="badge rounded-pill product-hero__badge">{escape(v)}</span>'
            for v in values
        )
        left_parts.append(f'<div class="product-hero__specs">{chips}</div>')
    left_html = f'<div class="product-hero__info">{"".join(left_parts)}</div>'

    # Deduplicate live product page URLs (skip empty or bare homepage like https://chipsee.com)
    shop_links: list[tuple[str, str]] = []
    seen_urls: set[str] = set()
    for p in data.get("products", []):
        url = (p.get("shop_url") or "").strip()
        if _is_product_page_url(url) and url.lower() not in seen_urls:
            seen_urls.add(url.lower())
            shop_links.append((p.get("title") or "Order / Configure", url))

    buttons = []
    for title, url in shop_links:
        label = "Order / Configure" if len(shop_links) == 1 else f"Order {title}"
        buttons.append(
            f'<a class="product-hero__btn product-hero__btn--primary" href="{escape(url)}" target="_blank" rel="noopener">'
            f"{escape(label)}</a>"
        )
    quote_style = "product-hero__btn--secondary" if shop_links else "product-hero__btn--primary"
    buttons.append(
        f'<a class="product-hero__btn {quote_style}" href="{escape(HELPDESK_URL)}" target="_blank" rel="noopener">'
        f"Request OEM Quote</a>"
    )
    if pdf_href:
        buttons.append(
            f'<a class="product-hero__btn product-hero__btn--ghost" href="{escape(pdf_href)}" download>'
            f'<svg class="product-hero__pdf-icon" viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">'
            f'<path fill="currentColor" d="M8 1a.75.75 0 0 1 .75.75v6.69l2.22-2.22a.75.75 0 1 1 1.06 1.06l-3.5 3.5a.75.75 0 0 1-1.06 0l-3.5-3.5a.75.75 0 1 1 1.06-1.06l2.22 2.22V1.75A.75.75 0 0 1 8 1ZM2.75 12.5a.75.75 0 0 1 .75.75v.5h9v-.5a.75.75 0 0 1 1.5 0v1.25a.75.75 0 0 1-.75.75H2.75a.75.75 0 0 1-.75-.75v-1.25a.75.75 0 0 1 .75-.75Z"/>'
            f"</svg>PDF</a>"
        )

    actions_html = f'<div class="product-hero__actions">{"".join(buttons)}</div>'
    return f'<div class="product-hero html-only">{left_html}{actions_html}</div>'


def _shop_links(data: dict | None) -> list[dict[str, str]]:
    if not data:
        return []
    links: list[tuple[str, str]] = []
    seen_urls: set[str] = set()
    for p in data.get("products", []):
        url = (p.get("shop_url") or "").strip()
        if _is_product_page_url(url) and url.lower() not in seen_urls:
            seen_urls.add(url.lower())
            links.append((p.get("title") or "Order / Configure", url))
    return [
        {"label": "Order / Configure" if len(links) == 1 else f"Order {title}", "url": url}
        for title, url in links
    ]


def pdf_info(app, docname: str) -> dict | None:
    meta = app.env.metadata.get(docname, {})
    if str(meta.get("pdf-build", "")).strip().lower() == "false" or docname == app.config.root_doc:
        return None
    filename = meta.get("pdf-filename") or posixpath.basename(docname)
    # A name that's safe in a URL: "EPC/PPC-A8-050-C" is EPC_PPC-A8-050-C, "Nano&NX" is NanoNX.
    filename = re.sub(r"[^\w.-]", "", filename.replace("/", "_").replace(" ", "_")) + ".pdf"
    title = app.env.titles[docname].astext() if docname in app.env.titles else docname
    return {
        "html": app.builder.get_target_uri(docname),
        "pdf": posixpath.join(posixpath.dirname(docname), filename),
        "title": meta.get("pdf-title") or title,
        "subtitle": meta.get("pdf-subtitle", ""),
        "type": meta.get("pdf-type", "ipc"),
        "revision": meta.get("pdf-revision", ""),
        "shop_urls": _shop_links(SPECS.get(docname)),
    }


def add_button(app, pagename, templatename, context, doctree) -> None:
    if doctree is None or "body" not in context:
        return
    info = pdf_info(app, pagename)
    pdf_href = posixpath.basename(info["pdf"]) if info is not None else None
    data = SPECS.get(pagename)
    if data is not None:
        hero = render_product_hero(pagename, data, pdf_href)
        new_body, count = HERO_INSERT.subn(lambda m: m.group(1) + "\n" + hero, context["body"], count=1)
        context["body"] = new_body if count else hero + context["body"]
        return
    if pdf_href is None:
        return
    icon = context["pathto"]("_static/images/pdf_download.svg", 1)
    context["body"] = BUTTON.format(href=escape(pdf_href), icon=escape(icon)) + context["body"]


def write_manifest(app, exception) -> None:
    if exception is not None or app.builder.format != "html":
        return
    pages = {docname: info for docname in sorted(app.env.found_docs) if (info := pdf_info(app, docname))}
    Path(app.outdir, MANIFEST).write_text(json.dumps(pages, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def setup(app):
    app.connect("html-page-context", add_button)
    app.connect("build-finished", write_manifest)

    return {
        "version": "0.1",
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
