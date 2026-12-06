#!/usr/bin/env python3
"""kataru: shokumu-keirekisho.md（職務経歴書）を A4 の PDF にする。

使い方:
  shokumu_pdf.py <shokumu-keirekisho.md> [-o 出力.pdf] [--html]

- 「氏名：【本人が記入】」は、同じフォルダの rirekisho.md に氏名が書いてあれば、それで埋める
- 見出し・段落・箇条書き・表・太字だけを扱う、テンプレート向けの簡単な変換
- PDF への変換には Google Chrome（ヘッドレス）を使う。外部の Python ライブラリは不要
"""
import argparse
import html
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rirekisho_pdf import PLACEHOLDER, find_chrome, parse as parse_rirekisho  # noqa: E402


def inline(s):
    s = html.escape(s)
    s = s.replace("&lt;br&gt;", "<br>")
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def md_to_html(md):
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    lines = md.splitlines()
    out, para, i = [], [], 0

    def flush():
        if para:
            out.append("<p>" + "<br>".join(inline(p) for p in para) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            flush(); i += 1; continue
        m = re.match(r"^(#{1,3})\s+(.+)", s)
        if m:
            flush()
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
            i += 1; continue
        if s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(cells(lines[i])); i += 1
            body = [r for r in rows[1:] if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]
            cls = f"cols{len(rows[0])}"
            t = [f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>"]
            for r in body:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            out.append("".join(t) + "</tbody></table>")
            continue
        if re.match(r"^[-*]\s+", s):
            flush()
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i])); i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            continue
        para.append(s); i += 1
    flush()
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm;
  @bottom-center { content: counter(page) " / " counter(pages); font-size: 8pt; color: #555; } }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic", "Meiryo", sans-serif;
  font-size: 9.5pt; line-height: 1.7; color: #111; }
h1 { font-size: 17pt; text-align: center; letter-spacing: 4mm; margin: 0 0 2mm; font-weight: 600; }
h1 + p { text-align: right; margin: 0 0 5mm; font-size: 9pt; }
h2 { font-size: 11.5pt; border-bottom: 1.2pt solid #111; padding-bottom: 0.8mm; margin: 6mm 0 2.5mm; break-after: avoid; }
h3 { font-size: 10.5pt; margin: 4mm 0 1.5mm; break-after: avoid; }
p { margin: 0 0 2mm; }
ul { margin: 0 0 2.5mm; padding-left: 5mm; }
li { margin-bottom: 0.8mm; }
strong { font-weight: 600; }
table { width: 100%; border-collapse: collapse; margin: 1.5mm 0 3mm; font-size: 8.6pt; line-height: 1.55; }
th, td { border: 0.6pt solid #666; padding: 1.4mm 2mm; vertical-align: top; text-align: left; }
th { background: #eee; font-weight: 600; }
tr { break-inside: avoid; }
thead { display: table-header-group; }
table.cols4 th:nth-child(1), table.cols4 td:nth-child(1) { width: 17mm; white-space: nowrap; }
table.cols4 th:nth-child(3), table.cols4 td:nth-child(3) { width: 34mm; }
table.cols4 th:nth-child(4), table.cols4 td:nth-child(4) { width: 34mm; }
table.cols3 th:nth-child(1), table.cols3 td:nth-child(1) { width: 22mm; }
table.cols3 th:nth-child(3), table.cols3 td:nth-child(3) { width: 58mm; }
"""


def main():
    ap = argparse.ArgumentParser(description="職務経歴書の Markdown を PDF にする")
    ap.add_argument("md")
    ap.add_argument("-o", "--out")
    ap.add_argument("--html", action="store_true", help="PDF と一緒に HTML も残す")
    a = ap.parse_args()

    md_dir = os.path.dirname(os.path.abspath(a.md))
    out = a.out or os.path.join(md_dir, "shokumu-keirekisho.pdf")
    md = open(a.md, encoding="utf-8").read()

    # 氏名は履歴書から引く
    name = ""
    rk = os.path.join(md_dir, "rirekisho.md")
    if os.path.exists(rk):
        name = parse_rirekisho(rk)[1].get("氏名", "")
    md = re.sub(r"(氏名：)\s*【[^】]*】", lambda m: m.group(1) + name, md)
    left = PLACEHOLDER.findall(md)

    page = f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>職務経歴書</title><style>{CSS}</style></head><body>{md_to_html(md)}</body></html>'
    chrome = find_chrome()
    if a.html or not chrome:
        open(os.path.splitext(out)[0] + ".html", "w", encoding="utf-8").write(page)
    if not chrome:
        print("Chrome が見つからないため、HTML だけ書きました（ブラウザで開いて PDF に印刷してください）", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "shokumu.html")
        open(src, "w", encoding="utf-8").write(page)
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={td}/profile", f"--print-to-pdf={out}", "file://" + src],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"書き出しました：{out}")
    if not name:
        print("氏名：空欄（rirekisho.md の氏名を書くと入る）", file=sys.stderr)
    if left:
        print("ほかに空欄のまま：" + "、".join(left), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
