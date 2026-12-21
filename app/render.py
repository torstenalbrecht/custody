"""Jinja-Umgebung, Record-HTML (eigenständig, liegt im Beweispaket) und PDF."""
from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, pass_context, select_autoescape

from . import config
from .i18n import check_text, flag_label, fmt_num, t

TEMPLATES = Path(__file__).parent / "templates"

env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]))


@pass_context
def _num(ctx, v):
    return fmt_num(v, ctx.get("lang") or "de")


def _dur(ms):
    return "" if not ms else f"{ms / 1000:.1f} s"


env.filters["num"] = _num
env.filters["dur"] = _dur
env.globals.update(TOOL=config.TOOL_NAME, VERSION=config.VERSION, t=t, flag_label=flag_label, check_text=check_text)


def render_record_html(record: dict, evidence_hashes: list[dict], lang: str = "de") -> str:
    return env.get_template("record.html").render(r=record, hashes=evidence_hashes, lang=lang)


def render_pdf(html_path: Path, pdf_path: Path) -> None:
    from weasyprint import CSS, HTML  # optional; fehlt sie, gibt es eben kein PDF
    from weasyprint.text.fonts import FontConfiguration
    fc = FontConfiguration()
    fonts = CSS(filename=str(TEMPLATES.parent / "static" / "fonts" / "fonts.css"), font_config=fc)
    HTML(filename=str(html_path), base_url=str(html_path.parent)).write_pdf(
        str(pdf_path), stylesheets=[fonts], font_config=fc)
