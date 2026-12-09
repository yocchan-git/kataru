#!/usr/bin/env python3
"""kataru: rirekisho.md から、厚生労働省の履歴書様式例に沿った A4 2枚の PDF を作る。

使い方:
  rirekisho_pdf.py <rirekisho.md> [--photo 写真.jpg] [-o 出力.pdf] [--html]

- 写真は --photo で渡すか、rirekisho.md と同じフォルダに photo.jpg / photo.png を置く（縦4cm × 横3cm の枠に収める）
- 「【本人が記入】」のままの欄は空欄で出力し、どの欄が空いているかを標準エラーに出す
- PDF への変換には Google Chrome（ヘッドレス）を使う。外部の Python ライブラリは不要
"""
import argparse
import base64
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile

PLACEHOLDER = re.compile(r"【[^】]*】")  # 【本人が記入】【任意：…】など。PDF では空欄にする
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "chromium", "chromium-browser",
]

# 1枚目と2枚目の学歴・職歴の行数、免許・資格の行数（様式例に近い数）
ROWS_PAGE1 = 15
ROWS_PAGE2 = 6
ROWS_LICENSE = 6


def strip_md(s):
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = s.replace("<br>", "\n")
    return s.strip()


def sections(md):
    """## 見出しごとに本文を分ける。先頭（見出しの前）は '' に入る。"""
    out, key = {"": []}, ""
    for line in md.splitlines():
        m = re.match(r"^##\s+(.+)", line)
        if m:
            key = m.group(1).strip()
            out[key] = []
        else:
            out[key].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def table_rows(text):
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows[1:] if rows else []  # 見出し行を除く


def find_section(secs, prefix):
    for k, v in secs.items():
        if k.startswith(prefix):
            return v
    return ""


def parse(md_path):
    md = open(md_path, encoding="utf-8").read()
    secs = sections(md)
    head = secs[""]
    date = ""
    m = re.search(r"(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日\s*現在", head)
    if m:
        date = f"{m.group(1)}年{int(m.group(2))}月{int(m.group(3))}日現在"
    info, missing = {}, []
    for cells in table_rows(head):
        if len(cells) < 2:
            continue
        key, val = strip_md(cells[0]), strip_md(cells[1])
        if PLACEHOLDER.search(val):
            rest = PLACEHOLDER.sub("", val).strip()
            if "本人が記入" in val and (not rest or rest.startswith("（満")):
                missing.append(key)
            val = PLACEHOLDER.sub("", val).strip()
        info[key] = val
    history = []
    for cells in table_rows(find_section(secs, "学歴")):
        cells = (cells + ["", "", ""])[:3]
        y, mo, txt = (strip_md(c) for c in cells)
        if "本人が記入" in y + mo + txt:
            missing.append("学歴・職歴：" + PLACEHOLDER.sub("□", txt))
        y, mo, txt = (PLACEHOLDER.sub("", c).strip() for c in (y, mo, txt))
        history.append((y, mo, txt))
    licenses = []
    for cells in table_rows(find_section(secs, "免許")):
        cells = (cells + ["", "", ""])[:3]
        licenses.append(tuple(PLACEHOLDER.sub("", strip_md(c)).strip() for c in cells))
    motive = strip_md(find_section(secs, "志望"))
    wish = strip_md(find_section(secs, "本人希望"))
    return date, info, history, licenses, motive, wish, missing


def esc(s):
    return html.escape(s or "").replace("\n", "<br>")


def history_row(y, mo, txt):
    cls = ""
    if txt in ("学歴", "職歴"):
        cls = ' class="center"'
    elif txt == "以上":
        cls = ' class="right"'
    return f"<tr><td class=y>{esc(y)}</td><td class=m>{esc(mo)}</td><td{cls}>{esc(txt)}</td></tr>"


def pad(rows, n):
    return rows + [("", "", "")] * max(0, n - len(rows))


def build_html(date, info, history, licenses, motive, wish, photo_uri):
    g = lambda k: info.get(k, "")
    age = ""
    birth = g("生年月日")
    m = re.search(r"（?満\s*(\d*)\s*歳）?", birth)
    if m:
        age = m.group(1)
        birth = birth[:m.start()].strip()
    photo = (f'<img src="{photo_uri}">' if photo_uri else
             '<div class=photo-note>写真をはる位置<br><br>1. 縦 36〜40mm<br>　横 24〜30mm<br>2. 本人単身胸から上</div>')

    # 学歴・職歴が2枚目の枠を超えたら、2枚目の行を増やす
    p1, rest = history[:ROWS_PAGE1], history[ROWS_PAGE1:]
    p1 = pad(p1, ROWS_PAGE1)
    p2 = pad(rest, ROWS_PAGE2)
    lic = pad(licenses, ROWS_LICENSE)

    hist_head = "<tr><th class=y>年</th><th class=m>月</th><th>学歴・職歴（各別にまとめて書く）</th></tr>"
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>履歴書</title>
<style>
@page {{ size: A4; margin: 14mm 14mm 12mm 16mm; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: "Hiragino Mincho ProN", "YuMincho", "Yu Mincho", serif; font-size: 10pt; color: #000; }}
.page {{ height: 271mm; position: relative; page-break-after: always; padding-right: 0.8mm; }}
.page:last-child {{ page-break-after: auto; }}
table {{ border-collapse: collapse; width: 100%; }}
td, th {{ border: 0.6pt solid #000; padding: 1mm 2mm; vertical-align: middle; }}
th {{ font-weight: normal; }}
.top {{ display: flex; justify-content: space-between; align-items: flex-end; }}
h1 {{ font-size: 20pt; letter-spacing: 8mm; margin: 0 0 2mm 0; font-weight: normal; }}
.date {{ font-size: 9pt; margin: 0 2mm 1mm 0; }}
.personal {{ display: flex; gap: 4mm; }}
.personal .left {{ flex: 1; }}
.photo {{ width: 30mm; height: 40mm; border: 0.5pt dashed #000; margin-top: 2mm; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
.photo img {{ width: 100%; height: 100%; object-fit: cover; }}
.photo-note {{ font-size: 6.5pt; line-height: 1.4; padding: 2mm; }}
.label {{ font-size: 7.5pt; }}
.kana td {{ border-bottom: 0.5pt dotted #000; height: 7mm; }}
.name td {{ border-top: none; height: 17mm; font-size: 18pt; }}
.addr {{ margin-top: 3mm; }}
.addr td {{ height: 8mm; }}
.addr .kana-row td {{ border-bottom: 0.5pt dotted #000; height: 6.5mm; }}
.addr .big td {{ height: 13mm; }}
.addr .tel {{ width: 50mm; }}
.history {{ margin-top: 4mm; }}
.history td, .history th {{ height: 8.6mm; }}
.history .y {{ width: 16mm; text-align: center; }}
.history .m {{ width: 10mm; text-align: center; }}
.center {{ text-align: center; }}
.right {{ text-align: right; padding-right: 6mm; }}
.box {{ border: 0.5pt solid #000; margin-top: 4mm; padding: 1.5mm 2.5mm; }}
.box .label {{ display: block; margin-bottom: 1.5mm; }}
.box .text {{ line-height: 1.75; }}
.motive {{ height: 82mm; }}
.wish {{ height: 50mm; }}
.footnote {{ font-size: 7pt; margin-top: 1.5mm; }}
</style></head><body>

<div class="page">
  <div class="top"><h1>履歴書</h1><div class="date">{esc(date)}</div></div>
  <div class="personal">
    <div class="left">
      <table>
        <tr class="kana"><td><span class=label>ふりがな</span>　{esc(g("ふりがな"))}</td></tr>
        <tr class="name"><td><span class=label style="font-size:7.5pt;vertical-align:top">氏名</span>　{esc(g("氏名"))}</td></tr>
      </table>
      <table style="border-top:none">
        <tr><td style="border-top:none;height:10mm">{esc(birth) or "　　　　年　　月　　日生"}　（満 {esc(age) or "　　"} 歳）</td>
            <td style="border-top:none;width:32mm"><span class=label>※性別</span>　{esc(g("性別"))}</td></tr>
      </table>
    </div>
    <div class="photo">{photo}</div>
  </div>
  <table class="addr">
    <tr class="kana-row"><td><span class=label>ふりがな</span>　{esc(g("現住所ふりがな"))}</td><td class="tel" rowspan="2"><span class=label>電話</span><br>{esc(g("電話"))}</td></tr>
    <tr class="big"><td><span class=label>現住所　〒{esc(g("郵便番号"))}</span><br>{esc(g("現住所"))}</td></tr>
    <tr><td colspan="2"><span class=label>E-mail</span>　{esc(g("メール"))}</td></tr>
    <tr class="kana-row"><td><span class=label>ふりがな</span>　{esc(g("連絡先ふりがな"))}</td><td class="tel" rowspan="2"><span class=label>電話</span><br>{esc(g("連絡先電話"))}</td></tr>
    <tr class="big"><td><span class=label>連絡先　〒{esc(g("連絡先郵便番号"))}　（現住所以外に連絡を希望する場合のみ記入）</span><br>{esc(g("連絡先"))}</td></tr>
  </table>
  <table class="history">{hist_head}{"".join(history_row(*r) for r in p1)}</table>
  <div class="footnote">※「性別」欄：記載は任意です。未記載とすることも可能です。</div>
</div>

<div class="page">
  <table class="history" style="margin-top:0">{hist_head}{"".join(history_row(*r) for r in p2)}</table>
  <table class="history">
    <tr><th class=y>年</th><th class=m>月</th><th>免許・資格</th></tr>
    {"".join(f"<tr><td class=y>{esc(y)}</td><td class=m>{esc(mo)}</td><td>{esc(t)}</td></tr>" for y, mo, t in lic)}
  </table>
  <div class="box motive"><span class=label>志望の動機、特技、好きな学科、アピールポイントなど</span><div class=text>{esc(motive)}</div></div>
  <div class="box wish"><span class=label>本人希望記入欄（特に給料・職種・勤務時間・勤務地・その他についての希望などがあれば記入）</span><div class=text>{esc(wish)}</div></div>
</div>
</body></html>"""


def find_chrome():
    for c in CHROME_CANDIDATES:
        p = c if os.path.isabs(c) else shutil.which(c)
        if p and os.path.exists(p):
            return p
    return None


def main():
    ap = argparse.ArgumentParser(description="rirekisho.md から履歴書の PDF を作る")
    ap.add_argument("md")
    ap.add_argument("--photo")
    ap.add_argument("-o", "--out")
    ap.add_argument("--html", action="store_true", help="PDF と一緒に HTML も残す")
    a = ap.parse_args()

    md_dir = os.path.dirname(os.path.abspath(a.md))
    out = a.out or os.path.join(md_dir, "rirekisho.pdf")
    photo = a.photo
    if not photo:
        for name in ("photo.jpg", "photo.jpeg", "photo.png", "photo.webp"):
            if os.path.exists(os.path.join(md_dir, name)):
                photo = os.path.join(md_dir, name)
                break
    photo_uri = ""
    if photo:
        ext = os.path.splitext(photo)[1].lower()
        mime = {".png": "image/png", ".webp": "image/webp"}.get(ext, "image/jpeg")
        photo_uri = f"data:{mime};base64," + base64.b64encode(open(photo, "rb").read()).decode()

    date, info, history, licenses, motive, wish, missing = parse(a.md)
    page = build_html(date, info, history, licenses, motive, wish, photo_uri)

    chrome = find_chrome()
    html_path = os.path.splitext(out)[0] + ".html"
    if a.html or not chrome:
        open(html_path, "w", encoding="utf-8").write(page)
    if not chrome:
        print(f"Chrome が見つからないため、HTML だけ書きました：{html_path}（ブラウザで開いて PDF に印刷してください）", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "rirekisho.html")
        open(src, "w", encoding="utf-8").write(page)
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={td}/profile", f"--print-to-pdf={out}", "file://" + src],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"書き出しました：{out}")
    if not photo:
        print("写真：なし（--photo で渡すか、同じフォルダに photo.jpg を置く）", file=sys.stderr)
    if missing:
        print("空欄のまま：" + "、".join(missing), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
