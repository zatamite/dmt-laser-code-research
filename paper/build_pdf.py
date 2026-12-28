"""Build print-ready PDF from paper/The_DMT_Laser_Code_Explained.md via headless Chrome (CPU-only)."""

from __future__ import annotations

import base64
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = ROOT / "paper"
MD_PATH = PAPER_DIR / "The_DMT_Laser_Code_Explained.md"
HTML_PATH = PAPER_DIR / "The_DMT_Laser_Code_Explained.html"
PDF_PATH = PAPER_DIR / "The_DMT_Laser_Code_Explained.pdf"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def inline_md(text: str) -> str:
    # Escape HTML first
    t = html.escape(text)
    # Inline code
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    # Links [label](url)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    # Bold + italic
    t = re.sub(r"\*\*\*([^*]+)\*\*\*", r"<strong><em>\1</em></strong>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", t)
    return t


def img_to_data_uri(rel_path: str) -> str:
    fp = (PAPER_DIR / rel_path).resolve()
    if not fp.exists():
        print(f"  WARN missing image: {fp}")
        return ""
    ext = fp.suffix.lower().lstrip(".")
    mime = "image/png" if ext == "png" else ("image/jpeg" if ext in ("jpg", "jpeg") else "application/octet-stream")
    b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def md_to_html_body(md: str) -> str:
    lines = md.splitlines()
    out = []
    i = 0
    in_ul = False
    in_ol = False
    in_quote = False

    def close_lists():
        nonlocal in_ul, in_ol, in_quote
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False
        if in_quote:
            out.append("</blockquote>")
            in_quote = False

    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()

        if not stripped:
            close_lists()
            i += 1
            continue

        # Horizontal rule
        if stripped in ("---", "***"):
            close_lists()
            out.append("<hr>")
            i += 1
            continue

        # Image on its own line: ![caption](path)
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            close_lists()
            cap, src = m_img.group(1), m_img.group(2)
            uri = img_to_data_uri(src)
            out.append(
                f'<figure><img src="{uri}" alt="{html.escape(cap)}">'
                f"<figcaption>{inline_md(cap)}</figcaption></figure>"
            )
            i += 1
            continue

        # Headings
        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            close_lists()
            lvl = len(m_h.group(1))
            cls = ' class="doc-title"' if lvl == 1 else ""
            out.append(f"<h{lvl}{cls}>{inline_md(m_h.group(2))}</h{lvl}>")
            i += 1
            continue

        # Markdown table
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
            close_lists()
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append('<div class="table-wrap"><table><thead><tr>')
            for h in headers:
                out.append(f"<th>{inline_md(h)}</th>")
            out.append("</tr></thead><tbody>")
            for r in rows:
                out.append("<tr>")
                for c in r:
                    out.append(f"<td>{inline_md(c)}</td>")
                out.append("</tr>")
            out.append("</tbody></table></div>")
            continue

        # Blockquote / callout
        if stripped.startswith(">"):
            if in_ul or in_ol:
                close_lists()
            if not in_quote:
                out.append("<blockquote>")
                in_quote = True
            qtxt = stripped.lstrip(">").strip()
            if qtxt:
                out.append(f"<p>{inline_md(qtxt)}</p>")
            i += 1
            continue

        # Unordered list
        m_ul = re.match(r"^[-*]\s+(.*)$", stripped)
        if m_ul:
            if in_ol or in_quote:
                close_lists()
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline_md(m_ul.group(1))}</li>")
            i += 1
            continue

        # Ordered list
        m_ol = re.match(r"^\d+\.\s+(.*)$", stripped)
        if m_ol:
            if in_ul or in_quote:
                close_lists()
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{inline_md(m_ol.group(1))}</li>")
            i += 1
            continue

        # Regular paragraph
        close_lists()
        para = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith("#") or nxt.startswith("|") or nxt.startswith(">")
                or nxt.startswith("![") or re.match(r"^[-*]\s+", nxt) or re.match(r"^\d+\.\s+", nxt)
                or nxt in ("---", "***")):
                break
            para.append(nxt)
            i += 1
        out.append(f"<p>{inline_md(' '.join(para))}</p>")

    close_lists()
    return "\n".join(out)


CSS = """
@page {
  size: letter;
  margin: 0.65in 0.70in 0.70in 0.70in;
  @bottom-right { content: counter(page); font-family: 'Segoe UI', Arial, sans-serif; font-size: 8.5pt; color: #64748b; }
}
* { box-sizing: border-box; }
body {
  font-family: Georgia, 'Cambria', serif;
  font-size: 9.3pt;
  line-height: 1.42;
  color: #1e293b;
  margin: 0;
  padding: 0;
  background: #ffffff;
}
h1.doc-title {
  font-family: 'Segoe UI', Arial, sans-serif;
  font-size: 20pt;
  line-height: 1.18;
  font-weight: 800;
  color: #0f172a;
  margin: 0 0 8pt 0;
  padding-bottom: 8pt;
  border-bottom: 2.5pt solid #0f766e;
}
h2 {
  font-family: 'Segoe UI', Arial, sans-serif;
  font-size: 13pt;
  font-weight: 700;
  color: #0f172a;
  margin: 18pt 0 6pt 0;
  padding-bottom: 3pt;
  border-bottom: 1pt solid #cbd5e1;
  page-break-after: avoid;
}
h3 {
  font-family: 'Segoe UI', Arial, sans-serif;
  font-size: 10.6pt;
  font-weight: 700;
  color: #0f766e;
  margin: 12pt 0 4pt 0;
  page-break-after: avoid;
}
p { margin: 0 0 7pt 0; text-align: left; }
ul, ol { margin: 4pt 0 8pt 0; padding-left: 18pt; }
li { margin-bottom: 3.5pt; }
code {
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 8.4pt;
  background: #f1f5f9;
  color: #0f172a;
  padding: 1pt 3.5pt;
  border-radius: 2.5pt;
}
a { color: #0f766e; text-decoration: none; }
hr { border: none; border-top: 1pt solid #e2e8f0; margin: 12pt 0; }
blockquote {
  margin: 9pt 0;
  padding: 8pt 12pt;
  border-left: 3.5pt solid #0f766e;
  background: #f0fdfa;
  color: #0f172a;
  border-radius: 0 4pt 4pt 0;
  page-break-inside: avoid;
}
blockquote p:last-child { margin-bottom: 0; }
.table-wrap { margin: 9pt 0 11pt 0; page-break-inside: avoid; }
table { width: 100%; border-collapse: collapse; font-family: 'Segoe UI', Arial, sans-serif; font-size: 8.2pt; }
th {
  background: #0f172a;
  color: #f8fafc;
  text-align: left;
  padding: 5pt 6pt;
  font-weight: 600;
  border: 0.6pt solid #0f172a;
}
th code {
  background: rgba(255,255,255,0.18);
  color: #f8fafc;
}
td { padding: 5pt 6.5pt; border: 0.6pt solid #cbd5e1; vertical-align: top; }
tr:nth-child(even) td { background: #f8fafc; }
figure {
  margin: 8pt 0 9pt 0;
  padding: 4pt;
  border: 0.75pt solid #cbd5e1;
  background: #0f1117;
  border-radius: 4pt;
  page-break-inside: avoid;
}
figure img { max-width: 100%; max-height: 4.9in; width: auto; height: auto; margin: 0 auto; display: block; border-radius: 2pt; }
figcaption {
  font-family: 'Segoe UI', Arial, sans-serif;
  font-size: 7.9pt;
  color: #e2e8f0;
  padding: 5pt 4pt 2pt 4pt;
  line-height: 1.35;
}
"""


def main() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    body = md_to_html_body(md_text)
    full_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The DMT Laser Code Explained</title>
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>"""
    HTML_PATH.write_text(full_html, encoding="utf-8")
    cmd = [
        CHROME,
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        HTML_PATH.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not PDF_PATH.exists():
        raise RuntimeError(f"Chrome PDF build failed ({res.returncode}): {res.stderr}")
    print(f"Built PDF: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
