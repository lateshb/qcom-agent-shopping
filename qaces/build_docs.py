"""Turn deliverables/*.md into .docx (python-docx) and .pdf (Microsoft Word export).

  .venv\\Scripts\\python -m qaces.build_docs report findings_summary qa_prep video_script

Supports the Markdown we use: # headings, paragraphs, - bullets, 1. lists,
| tables |, **bold**, *italic*, `code`, and images as ![caption](../figures/x.png).
Refuses to build a file that still contains a {{PLACEHOLDER}}.
"""
from __future__ import annotations

import re
import subprocess
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Inches, Pt, RGBColor

from . import config

DELIV = config.ROOT / "deliverables"


def _runs(par, text):
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if not tok:
            continue
        if tok.startswith("**"):
            r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("*"):
            r = par.add_run(tok[1:-1]); r.italic = True
        elif tok.startswith("`"):
            r = par.add_run(tok[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9.5)
        else:
            par.add_run(tok)


def build(name: str) -> None:
    src = DELIV / f"{name}.md"
    text = src.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    left = re.findall(r"\{\{[A-Z_]+\}\}", text)
    if left:
        raise SystemExit(f"{name}.md still has placeholders: {sorted(set(left))}")
    doc = Document()
    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            h = doc.add_heading(m.group(2), level=min(len(m.group(1)) - (0 if len(m.group(1)) > 1 else 1), 3))
            for r in h.runs:
                r.font.color.rgb = RGBColor(0x2b, 0x1f, 0x5c)
            i += 1; continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)", ln)
        if m:
            path = (src.parent / m.group(2)).resolve()
            doc.add_picture(str(path), width=Inches(6.3))
            cap = doc.add_paragraph(); r = cap.add_run(m.group(1)); r.italic = True; r.font.size = Pt(9.5)
            i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Light Grid Accent 1"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for ri, row in enumerate(rows):
                for ci, c in enumerate(row[:len(rows[0])]):
                    p = t.cell(ri, ci).paragraphs[0]; _runs(p, c)
                    for r in p.runs:
                        r.font.size = Pt(9.5)
                        if ri == 0:
                            r.bold = True
            doc.add_paragraph()
            continue
        m = re.match(r"^(\s*)[-*]\s+(.*)", ln)
        if m:
            p = doc.add_paragraph(style="List Bullet" if not m.group(1) else "List Bullet 2"); _runs(p, m.group(2))
            i += 1; continue
        m = re.match(r"^\s*\d+\.\s+(.*)", ln)
        if m:
            p = doc.add_paragraph(style="List Number"); _runs(p, m.group(1))
            i += 1; continue
        para = [ln.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||!\[|\s*[-*]\s|\s*\d+\.\s)", lines[i]):
            para.append(lines[i].strip()); i += 1
        _runs(doc.add_paragraph(), " ".join(para))
    out = DELIV / f"{name}.docx"
    doc.save(out)
    pdf = DELIV / f"{name}.pdf"
    ps = (f"$w=New-Object -ComObject Word.Application; $w.Visible=$false; "
          f"$d=$w.Documents.Open('{out}'); $d.SaveAs([ref]'{pdf}',[ref]17); $d.Close(); $w.Quit()")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    print(f"{name}: docx ok; pdf {'ok' if pdf.exists() and r.returncode == 0 else 'FAILED: ' + r.stderr[:200]}")


if __name__ == "__main__":
    for n in sys.argv[1:] or ["report"]:
        build(n)
