# Configuration file for the Sphinx documentation builder.
#
# This file only contains a selection of the most common options. For a full
# list see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html
from pathlib import Path
import hashlib
import html as html_lib
import re
import shutil
import subprocess
import sys
from urllib.parse import urljoin
import xml.etree.ElementTree as ET

from docutils import nodes as docutils_nodes
from docutils.parsers.rst.directives.images import Image
from markupsafe import escape as html_escape
from sphinx.environment import BuildEnvironment
from sphinx.util.osutil import relpath

# -- Path setup --------------------------------------------------------------

# If extensions (or modules to document with autodoc) are in another directory,
# add these directories to sys.path here. If the directory is relative to the
# documentation root, use os.path.abspath to make it absolute, like shown here.
sys.path.insert(0, str(Path(__file__).parent.joinpath("_ext")))

# -- Project information -----------------------------------------------------

project = "Chipsee Documentation Sample"
copyright = "2026, Chipsee"
author = "Chipsee"
version = "1.1"

# The full version, including alpha/beta/rc tags
release = "1.1"

# -- General configuration ---------------------------------------------------
# Add any Sphinx extension module names here, as strings. They can be
# extensions coming with Sphinx (named 'sphinx.ext.*') or your custom
# ones.
# sphinx-prompt must be the first of these two.
extensions = [
    "sphinx-prompt",
    "sphinx_substitution_extensions",
    "sphinx_material",
    "sphinx_design",
    "sphinx_copybutton",
    # sphinx-material's search page still calls jQuery, which Sphinx no longer ships.
    "sphinxcontrib.jquery",
    "pagebreak",
    "specs",
    "pdf",
]

# sphinx-material injects functions into html_context, which Sphinx can't pickle.
suppress_warnings = ["config.cache"]


# Add any paths that contain templates here, relative to this directory.
templates_path = ["_templates"]

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
# This pattern also affects html_static_path and html_extra_path.
exclude_patterns = ["build", "Thumbs.db", ".DS_Store"]

# -- Options for HTML output -------------------------------------------------

# The theme to use for HTML and HTML Help pages.  See the documentation for
# a list of builtin themes.

# Required theme setup
html_theme = "sphinx_material"
# Set the logo and favicon
html_logo = "_static/images/logo-chipsee-white.png"
html_favicon = "_static/images/favicon.webp"
# Set link name generated in the top bar.
html_title = "Chipsee"
# Public URL used for canonical links and Open Graph page URLs.
html_baseurl = "https://chipsee.com/docs/"
# Material theme options (see theme.conf for more information)
html_theme_options = {
    # Set the name of the project to appear in the navigation.
    "nav_title": "Home",
    # Specify a base_url used to generate sitemap.xml. If not
    # specified, then no sitemap will be built.
    "base_url": "https://chipsee.com/docs/",
    # Set the color and the accent color
    "color_primary": "deep-orange",
    "color_accent": "deep-orange",
    # Visible levels of the global TOC; -1 means unlimited
    "globaltoc_depth": 4,
    # If False, expand all TOC entries
    "globaltoc_collapse": True,
    # If True, show hidden TOC entries
    "globaltoc_includehidden": True,
    # 'html_minify': True,
    "css_minify": True,
    # Sphinx 7.3+ keeps the quotes around these defaults in sphinx-material's theme.conf.
    "localtoc_label_text": "Contents",
    "nav_previous_text": "Previous",
    "nav_next_text": "Next",
    "search_placeholder_text": "Search",
    "version_json": "versions.json",
}
html_sidebars = {
    "**": ["localtoc.html", "searchbox.html"],
}

html_css_files = ["css/material_custom.css"]
# html_js_files = [('js/material_custom.js', {'async': 'async'},)]
file_insertion_enabled = True

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ["_static"]
html_extra_path = ["./robots.txt", "./index.php"]

numfig = True
numfig_secnum_depth = 1

numfig_format = {"figure": "Figure %s: "}
html_show_sphinx = False  # shows sphinx footer link
html_show_sourcelink = False  # shows link to rst file that generates page

rst_epilog = r"""

.. |Chipsee| replace:: Chipsee\ :sup:`®`

.. |Intel| replace:: Intel\ :sup:`®`

.. |Celeron| replace:: Celeron\ :sup:`®`

.. |Arm| replace:: Arm\ :sup:`®`

.. |Cortex| replace:: Cortex\ :sup:`®`

.. |Pi| replace:: Pi\ :sup:`®`

.. |Core| replace:: Core™

.. |br| raw:: html 

   <br>

.. _cstore: https://chipsee.com/

.. |cstore| replace:: Chipsee Store

.. |mguide| replace:: :ref:`Mount IPC Guide <MIPCG>`

.. _email: support@chipsee.com

.. |email| replace:: **support@chipsee.com**

.. |cd| replace:: cd/m\ :sup:`2`

.. |r| replace:: :sup:`®`

.. _contact: https://chipsee.com/contact/

.. |contact| replace:: **Contact us**

.. _custom_order: https://chipsee.com/custom/

.. |custom_order| replace:: customized version

"""

html_last_updated_fmt = "%b %d, %Y"
pygments_style = "perldoc"


class CustomImageDirective(Image):
    def run(self):
        # Get the Sphinx Build environment
        build_env: BuildEnvironment = self.state.document.settings.env
        directives_options = self.options

        if 'target' in directives_options:
            # Correct the :target: option's URI by resolving the URI
            # based on the document in which the `..image` directive was used.
            target_opt: str = directives_options['target']
            if target_opt.startswith("/") and target_opt.endswith(".html"):
                src_dir = Path(build_env.srcdir)
                base = src_dir.joinpath(build_env.docname).parent
                target_to = src_dir.joinpath(f"{target_opt.lstrip('/').removesuffix('.html')}.rst")
                resolve_relpath = relpath(
                    path=str(target_to),
                    start=str(base)
                )
                new_target = f"{resolve_relpath.removesuffix('.rst')}.html"
                directives_options["target"] = new_target

        # Call the run method of the parent (default Sphinx Image Directive) class
        image_nodes = super().run()
        return image_nodes


def _fingerprinted_name(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
    return f"{path.stem}.{digest}{path.suffix}"


def _fingerprinted_name_for_content(path: Path, content: str) -> str:
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()[:8]
    return f"{path.stem}.{digest}{path.suffix}"


def _replace_static_references(file_path: Path, replacements: dict[str, str]) -> None:
    text = file_path.read_text(encoding="utf-8")
    original_text = text

    for old_rel, new_rel in replacements.items():
        text = text.replace(old_rel, new_rel)

    if text != original_text:
        file_path.write_text(text, encoding="utf-8")


def fingerprint_static_assets(app, exception) -> None:
    if exception is not None or app.builder.name != "html":
        return

    static_dir = Path(app.outdir).joinpath("_static")
    if not static_dir.is_dir():
        return

    independent_assets = [
        Path("3d_models/aliases.json"),
        Path("vendor/google-fonts/fonts.css"),
        Path("images/icons/carousel-control-next.svg"),
        Path("images/icons/carousel-control-prev.svg"),
        Path("images/icons/navbar-toggler.svg"),
    ]

    replacements: dict[str, str] = {}

    for rel_path in independent_assets:
        asset_path = static_dir.joinpath(rel_path)
        if not asset_path.is_file():
            continue

        fingerprinted_name = _fingerprinted_name(asset_path)
        fingerprinted_path = asset_path.with_name(fingerprinted_name)
        shutil.copy2(asset_path, fingerprinted_path)

        replacements[rel_path.as_posix()] = rel_path.with_name(fingerprinted_name).as_posix()

    dependent_assets = [
        Path("css/material_custom.css"),
        Path("js/material_custom.js"),
        Path("js/three_d.js"),
    ]

    for rel_path in dependent_assets:
        asset_path = static_dir.joinpath(rel_path)
        if not asset_path.is_file():
            continue

        text = asset_path.read_text(encoding="utf-8")
        for old_rel, new_rel in replacements.items():
            text = text.replace(old_rel, new_rel)

        fingerprinted_name = _fingerprinted_name_for_content(asset_path, text)
        fingerprinted_path = asset_path.with_name(fingerprinted_name)
        fingerprinted_path.write_text(text, encoding="utf-8")

        replacements[rel_path.as_posix()] = rel_path.with_name(fingerprinted_name).as_posix()

    for path in Path(app.outdir).rglob("*.html"):
        _replace_static_references(path, replacements)

    for rel_path in dependent_assets:
        asset_path = static_dir.joinpath(rel_path)
        if asset_path.is_file():
            _replace_static_references(asset_path, replacements)


def render_home_page(app, pagename, templatename, context, doctree):
    # index.rst only holds the root toctree; its page is the home page in _templates/home.html.
    if pagename != app.config.root_doc:
        return None
    context["title"] = "Home"
    context["pageurl"] = html_baseurl
    return "home.html"


# Flat 3-level breadcrumb categories matching the homepage cards: Doc / <Category> / <Manual>.
BREADCRUMB_CATEGORIES: list[tuple[str, str, str]] = [
    ("PCs/Pi/", "Industrial PCs Powered by Raspberry Pi", "PCs/Pi/index"),
    ("PCs/ARM/RK3399/", "Industrial PCs Powered by Rockchip", "PCs/ARM/index-rockchip"),
    ("PCs/ARM/RK3568/", "Industrial PCs Powered by Rockchip", "PCs/ARM/index-rockchip"),
    ("PCs/ARM/RK3576/", "Industrial PCs Powered by Rockchip", "PCs/ARM/index-rockchip"),
    ("PCs/ARM/RK3588/", "Industrial PCs Powered by Rockchip", "PCs/ARM/index-rockchip"),
    ("PCs/ARM/PX30/", "Industrial PCs Powered by Rockchip", "PCs/ARM/index-rockchip"),
    ("PCs/NVIDIA/", "Industrial PCs Powered by NVIDIA", "PCs/NVIDIA/index"),
    ("PCs/ARM/iMX6Q/", "Industrial PCs Powered by NXP", "PCs/ARM/index-nxp"),
    ("PCs/ARM/iMX6UL/", "Industrial PCs Powered by NXP", "PCs/ARM/index-nxp"),
    ("PCs/ARM/iMX8MP/", "Industrial PCs Powered by NXP", "PCs/ARM/index-nxp"),
    ("PCs/ARM/STM32MP257F/", "Industrial PCs Powered by STMicroelectronics", "PCs/ARM/index-stm"),
    ("PCs/ARM/AM335X/", "Industrial PCs Powered by TI", "PCs/ARM/AM335X/index"),
    ("PCs/Intel/", "Industrial PCs Powered by Intel", "PCs/Intel/index"),
    ("PCs/ESP32/", "Industrial HMI Displays Powered by Espressif", "PCs/ESP32/index"),
    ("PCs/MTK/MT8788/", "Portable Touchscreens Powered by MediaTek", "PCs/MTK/index-ptv"),
    ("PCs/MTK/", "Handhelds Powered by MediaTek", "PCs/MTK/index"),
    ("Displays/", "Industrial Displays", "Displays/index"),
    ("TutorialGuide/", "Tutorial Guides", "TutorialGuide/index"),
]


def _breadcrumb_category(pagename: str) -> tuple[str, str] | None:
    for prefix, label, target in BREADCRUMB_CATEGORIES:
        if pagename.startswith(prefix) or pagename == target:
            return label, target
    return None


def add_breadcrumb_context(app, pagename, templatename, context, doctree) -> None:
    context["breadcrumb_items"] = []
    pageurl = context.get("pageurl")
    if app.builder.name != "html" or doctree is None or pagename == "index" or not pageurl:
        return

    pathto = context.get("pathto")
    home_href = pathto("index") if pathto else "index.html"
    items: list[dict[str, str | None]] = [
        {"name": "Doc", "url": html_baseurl, "href": home_href},
    ]

    cat = _breadcrumb_category(pagename)
    current_title = html_lib.unescape(re.sub(r"<[^>]+>", "", context.get("title") or "")).strip()
    if cat is not None:
        cat_label, cat_doc = cat
        if pagename == cat_doc:
            items.append({"name": cat_label, "url": None, "href": None})
        else:
            cat_href = pathto(cat_doc) if pathto else f"{cat_doc}.html"
            items.append({
                "name": cat_label,
                "url": urljoin(html_baseurl, f"{cat_doc}.html"),
                "href": cat_href,
            })
            if current_title:
                items.append({"name": current_title, "url": None, "href": None})
    elif current_title:
        items.append({"name": current_title, "url": None, "href": None})

    if len(items) < 2:
        return

    context["breadcrumb_items"] = items

    # Prepend visible HTML breadcrumbs directly inside <article role="main"> so they
    # match BreadcrumbList JSON-LD (Sphinx page.html overrides block body without super()).
    # Visible links use relative hrefs so local previews stay on localhost.
    if "body" in context:
        lis = []
        for item in items:
            label = html_escape(item["name"])
            if item.get("href"):
                lis.append(f'<li><a href="{html_escape(item["href"])}">{label}</a></li>')
            else:
                lis.append(f'<li><span aria-current="page">{label}</span></li>')
        nav = f'<nav class="cs-breadcrumb html-only" aria-label="Breadcrumb"><ol>{"".join(lis)}</ol></nav>\n'
        context["body"] = nav + context["body"]


DEFAULT_DESCRIPTION = (
    "Hardware and software manuals for Chipsee industrial panel PCs, "
    "embedded computers, displays and kiosks."
)


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _truncate_description(text: str, limit: int = 160) -> str:
    text = _clean_text(text)
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut[limit // 2 :]:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:-") + "…"


def _extract_description(doctree) -> str:
    if doctree is None:
        return DEFAULT_DESCRIPTION

    def first_good_para(root) -> str | None:
        for para in root.findall(docutils_nodes.paragraph):
            if para.next_node(docutils_nodes.image) is not None and len(_clean_text(para.astext())) < 40:
                continue
            txt = _clean_text(para.astext())
            if len(txt) < 25:
                continue
            if re.match(r"^(?:English\s*\|\s*中文|Supported Devices:|支持设备：)", txt, re.I):
                continue
            return _truncate_description(txt)
        return None

    for section in doctree.findall(docutils_nodes.section):
        title_node = section.next_node(docutils_nodes.title)
        if title_node is not None and _clean_text(title_node.astext()).lower() in ("overview", "概述"):
            found = first_good_para(section)
            if found:
                return found

    return first_good_para(doctree) or DEFAULT_DESCRIPTION


def _extract_version(doctree) -> str | None:
    if doctree is not None:
        for rubric in doctree.findall(docutils_nodes.rubric):
            m = re.search(r"Version\s+([\w.+-]+)", rubric.astext(), re.I)
            if m:
                return m.group(1)
    return None


def _git_last_modified(paths: list[Path]) -> str | None:
    existing = [str(p) for p in paths if p.is_file()]
    if not existing:
        return None
    try:
        res = subprocess.run(
            ["git", "log", "-1", "--format=%cI", "--", *existing],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    val = res.stdout.strip()
    return val if res.returncode == 0 and val else None


def _product_about(pagename: str) -> dict | list[dict] | None:
    from pdf import _is_product_page_url
    from specs import SPECS

    data = SPECS.get(pagename)
    if not data:
        return None
    seen: set[str] = set()
    items: list[dict[str, str]] = []
    for p in data.get("products", []):
        url = (p.get("shop_url") or "").strip()
        if not _is_product_page_url(url):
            continue
        norm = url.rstrip("/") + "/"
        if norm.lower() not in seen:
            seen.add(norm.lower())
            items.append({"@id": f"{norm}#product"})
    if not items:
        return None
    return items[0] if len(items) == 1 else items


def add_seo_context(app, pagename, templatename, context, doctree) -> None:
    context["meta_description"] = DEFAULT_DESCRIPTION
    context["tech_article"] = None
    if app.builder.name != "html" or doctree is None:
        return
    if pagename in ("index", "search", "genindex"):
        return

    description = _extract_description(doctree)
    context["meta_description"] = description

    # Emit TechArticle on manuals and guides, not category index pages.
    pageurl = context.get("pageurl")
    if pagename.endswith("/index") or not pageurl:
        return

    from pdf import pdf_info

    title = _clean_text(re.sub(r"<[^>]+>", "", context.get("title") or ""))
    article: dict = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "@id": f"{pageurl}#article",
        "headline": title,
        "description": description,
        "url": pageurl,
        "mainEntityOfPage": pageurl,
        "author": {"@id": "https://chipsee.com/#organization"},
        "publisher": {"@id": "https://chipsee.com/#organization"},
        "inLanguage": "zh-CN" if pagename.endswith(("_CN", "-CN")) or re.search(r"[\u4e00-\u9fff]", title) else "en",
    }

    version = _extract_version(doctree)
    if version:
        article["version"] = version

    try:
        src_path = Path(app.env.doc2path(pagename))
        spec_path = Path(app.srcdir, "_data", "specs", f"{pagename}.json")
        modified = _git_last_modified([src_path, spec_path])
        if modified:
            article["dateModified"] = modified
    except Exception:
        pass

    about = _product_about(pagename)
    if about:
        article["about"] = about

    info = pdf_info(app, pagename)
    if info is not None:
        article["associatedMedia"] = {
            "@type": "MediaObject",
            "contentUrl": urljoin(html_baseurl, info["pdf"]),
            "encodingFormat": "application/pdf",
            "name": info["title"],
        }

    context["tech_article"] = article


def clean_sitemap(app, exception) -> None:
    if exception is not None or app.builder.name != "html":
        return
    sitemap_path = Path(app.outdir).joinpath("sitemap.xml")
    if not sitemap_path.is_file():
        return

    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    tree = ET.parse(sitemap_path)
    root = tree.getroot()
    excluded = ("/search.html", "/genindex.html")
    removed = False
    for url_el in list(root.findall(f"{{{ns}}}url")):
        loc_el = url_el.find(f"{{{ns}}}loc")
        if loc_el is not None and loc_el.text and loc_el.text.strip().endswith(excluded):
            root.remove(url_el)
            removed = True
    if removed:
        tree.write(sitemap_path, encoding="utf-8", xml_declaration=True)


def setup(app):
    # Override the existing image directive with our custom image directive
    app.add_directive("image", CustomImageDirective, override=True)
    app.connect("html-page-context", render_home_page)
    app.connect("html-page-context", add_breadcrumb_context)
    app.connect("html-page-context", add_seo_context)
    app.connect("build-finished", fingerprint_static_assets)
    app.connect("build-finished", clean_sitemap)

    return {
        'version': '0.1',
        'parallel_read_safe': True,
        'parallel_write_safe': True,
    }
