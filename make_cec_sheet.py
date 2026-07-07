# -*- coding: utf-8 -*-
"""
CEC Sheet generator (TEMPLATE) — Claim–Evidence–Citation 対応表ジェネレータ.

ハルシネーション防止の設計:
  - 書誌情報（著者 / 誌名 / 巻号頁 / 年 / DOI / タイトル / abstract）は
    PubMed E-utilities (efetch, retmode=xml) から取得してそのまま埋め込む。
  - 人が用意するのは Claim 分類・Evidence 要約・支持度のみ（abstract に基づく）。
  - efetch で取得できなかった PMID は警告表示し、捏造しない。

使い方:
  1) このファイルを論文フォルダにコピー。
  2) 下の TITLE / TOPIC / OUTPUT_FILENAME を埋める。
  3) THEMES を論文の論理に沿って書く（各文献は {pmid, support, evidence}）。
     ※ evidence は必ず abstract を読んでから書くこと（記憶で書かない）。
  4) python make_cec_sheet.py を実行。ログで全 PMID が [OK] か確認。
  5) 出力 HTML をブラウザで開く（PMID/DOI リンク・abstract 折りたたみ付き）。

依存: 標準ライブラリのみ（urllib, xml.etree）。ネット接続が必要。
"""
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import html as _html
import os
import sys
import io
from datetime import date

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

# ============================================================
# ▼▼▼ ここを論文ごとに編集 ▼▼▼
# ============================================================
TITLE = "（論文タイトルをここに）"
TOPIC = "（短いサブタイトル・対象テーマ）"
OUTPUT_FILENAME = "CEC_sheet.html"

# support: "direct"（直接支持） / "partial"（部分的支持） / "concept"（背景・概念）
# テーマは論文の論理の流れに沿って並べる。mediation 研究なら例:
#   曝露→アウトカム / 曝露→媒介(path a) / 媒介→アウトカム(path b)
#   / 媒介の定義・独立性・予後 / サブグループ根拠 / 最近接研究 / 測定尺度 …
THEMES = [
    {
        "title": "1. （テーマ名：例 曝露とアウトカムの背景）",
        "claim": "（この節で主張したいこと＝Claim を 1 文で）",
        "refs": [
            {"pmid": "00000000", "support": "direct",
             "evidence": "（その論文が示した核心的所見を abstract に基づき 1–3 文で）"},
            {"pmid": "00000000", "support": "partial",
             "evidence": "（別集団・一部のみ等で部分的に支持する所見）"},
        ],
    },
    {
        "title": "2. （テーマ名：例 媒介の定義・概念）",
        "claim": "（Claim を 1 文で）",
        "refs": [
            {"pmid": "00000000", "support": "concept",
             "evidence": "（定義・概念・背景の紹介）"},
        ],
    },
]
# ============================================================
# ▲▲▲ 編集はここまで。以下のロジックは通常触らない ▲▲▲
# ============================================================

SUPPORT_LABEL = {"direct": "直接支持", "partial": "部分的支持", "concept": "背景・概念"}
SUPPORT_CLASS = {"direct": "s-direct", "partial": "s-partial", "concept": "s-concept"}


def fetch_pubmed(pmids):
    """efetch で書誌を取得して {pmid: dict} を返す。失敗 PMID は欠落させる。"""
    uniq = list(dict.fromkeys(pmids))
    params = urllib.parse.urlencode({"db": "pubmed", "id": ",".join(uniq), "retmode": "xml"})
    req = urllib.request.Request(EUTILS + "?" + params,
                                 headers={"User-Agent": "CEC-sheet-builder/1.0 (research use)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        xml = r.read().decode("utf-8", errors="replace")
    root = ET.fromstring(xml)
    out = {}
    for art in root.findall(".//PubmedArticle"):
        mc = art.find(".//MedlineCitation")
        pmid = mc.findtext("PMID")
        article = mc.find("Article")
        title = "".join(article.find("ArticleTitle").itertext()) if article.find("ArticleTitle") is not None else ""
        journal = article.find("Journal")
        iso = journal.findtext("ISOAbbreviation") or journal.findtext("Title") or ""
        ji = journal.find("JournalIssue")
        vol = (ji.findtext("Volume") or "") if ji is not None else ""
        issue = (ji.findtext("Issue") or "") if ji is not None else ""
        year = ""
        pd = ji.find("PubDate") if ji is not None else None
        if pd is not None:
            year = pd.findtext("Year") or (pd.findtext("MedlineDate") or "")[:4]
        pages = article.findtext(".//Pagination/MedlinePgn") or ""
        authors = []
        al = article.find("AuthorList")
        if al is not None:
            for au in al.findall("Author"):
                ln = au.findtext("LastName")
                ini = au.findtext("Initials") or ""
                if ln:
                    authors.append((ln + " " + ini).strip())
                elif au.findtext("CollectiveName"):
                    authors.append(au.findtext("CollectiveName"))
        doi = ""
        for el in article.findall("ELocationID"):
            if el.get("EIdType") == "doi":
                doi = el.text or ""
        if not doi:
            for aid in art.findall(".//ArticleIdList/ArticleId"):
                if aid.get("IdType") == "doi":
                    doi = aid.text or ""
        abst = " ".join("".join(a.itertext()) for a in article.findall(".//Abstract/AbstractText"))
        out[pmid] = {"pmid": pmid, "title": title, "journal": iso, "volume": vol,
                     "issue": issue, "year": year, "pages": pages, "authors": authors,
                     "doi": doi, "abstract": abst}
    return out


def citation(b):
    """元 CEC シート風の Citation 文字列を組み立てる。"""
    if not b["authors"]:
        who = ""
    elif len(b["authors"]) == 1:
        who = b["authors"][0]
    else:
        who = b["authors"][0] + ", et al."
    vi = b["volume"] + (f"({b['issue']})" if b["issue"] else "")
    tail = ""
    if vi or b["pages"]:
        tail = " " + vi + (f":{b['pages']}" if b["pages"] else "")
    yr = f" ({b['year']})" if b["year"] else ""
    return f"{who}{yr} {b['journal']}{tail}.".replace("  ", " ").strip()


def esc(s):
    return _html.escape(s or "")


def build_html(themes, biblio, missing):
    today = date.today().isoformat()
    n_refs = sum(len(t["refs"]) for t in themes)
    parts = []
    parts.append(f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CEC Sheet — {esc(TOPIC)}</title>
<style>
 body{{font-family:"Segoe UI","Hiragino Sans","Yu Gothic",sans-serif;margin:0;background:#f6f7f9;color:#1c2127;line-height:1.6}}
 header{{background:#1f3a5f;color:#fff;padding:22px 28px}}
 header h1{{margin:0 0 6px;font-size:21px}}
 header .sub{{font-size:13px;opacity:.9}}
 .wrap{{max-width:1080px;margin:0 auto;padding:22px 28px 60px}}
 .note{{background:#eef2f7;border-left:4px solid #1f3a5f;padding:12px 16px;font-size:13px;margin:18px 0;border-radius:4px}}
 .legend{{display:flex;gap:10px;flex-wrap:wrap;font-size:12px;margin:14px 0}}
 .badge{{display:inline-block;padding:2px 9px;border-radius:11px;font-size:11px;font-weight:600;white-space:nowrap}}
 .s-direct{{background:#d6f0dd;color:#176b34}}
 .s-partial{{background:#fdeed2;color:#9a6212}}
 .s-concept{{background:#e2e6ea;color:#46505a}}
 section.theme{{background:#fff;border:1px solid #e2e6ea;border-radius:8px;margin:18px 0;overflow:hidden}}
 .theme>h2{{margin:0;background:#eaf0f7;padding:12px 18px;font-size:16px;color:#1f3a5f}}
 .claim{{padding:12px 18px;font-size:14px;background:#fbfcfd;border-bottom:1px solid #eef1f4}}
 .claim b{{color:#1f3a5f}}
 table{{width:100%;border-collapse:collapse;font-size:13px}}
 th,td{{text-align:left;vertical-align:top;padding:10px 14px;border-bottom:1px solid #eef1f4}}
 th{{background:#fafbfc;font-size:12px;color:#5b6670}}
 td.num{{width:30px;color:#9aa3ac;font-variant-numeric:tabular-nums}}
 td.sup{{width:96px}}
 .cite{{font-weight:600}}
 .ids a{{font-size:12px;margin-right:10px;text-decoration:none;color:#1f6feb}}
 details{{margin-top:6px}}
 summary{{cursor:pointer;font-size:12px;color:#5b6670}}
 .abst{{font-size:12px;color:#39424b;background:#fafbfc;border:1px solid #eef1f4;border-radius:5px;padding:8px 10px;margin-top:6px;white-space:pre-wrap}}
 .miss{{color:#b3261e;font-weight:600}}
 footer{{font-size:12px;color:#5b6670;margin-top:26px;border-top:1px solid #e2e6ea;padding-top:14px}}
</style></head><body>
<header>
 <h1>CEC Sheet — {esc(TITLE)}</h1>
 <div class="sub">Claim–Evidence–Citation 対応表 ｜ 文献{n_refs}件 ｜ 書誌は PubMed E-utilities API で取得 ｜ 生成 {today}</div>
</header>
<div class="wrap">
 <div class="note">
  この表は各 <b>主張(Claim)</b> に対し、それを支える各論文の <b>核心的所見(Evidence)</b> と <b>出典(Citation)</b> を対応づけたものです。
  <b>ハルシネーション防止のため、著者・誌名・巻号頁・年・DOI・abstract は PubMed E-utilities (efetch) から自動取得</b>しており、人手で書誌を入力していません。
  Evidence 欄は各論文の abstract に基づく要約、支持度の判定は作成補助によるものです（原文は各行の「abstract を表示」で確認できます）。
 </div>
 <div class="legend">
  <span class="badge s-direct">直接支持</span> 主要結果が主張を直接裏づける
  <span class="badge s-partial">部分的支持</span> 関連するが一部・別集団など
  <span class="badge s-concept">背景・概念</span> 背景知識・定義・概念の紹介
 </div>
""")
    n = 0
    for t in themes:
        parts.append('<section class="theme">')
        parts.append(f"<h2>{esc(t['title'])}</h2>")
        parts.append(f'<div class="claim"><b>主張</b>　{esc(t["claim"])}</div>')
        parts.append("<table><thead><tr><th>#</th><th>Evidence（その論文が示したこと）</th><th>Citation</th><th>支持度</th></tr></thead><tbody>")
        for ref in t["refs"]:
            n += 1
            pmid = ref["pmid"]
            b = biblio.get(pmid)
            sup_cls = SUPPORT_CLASS[ref["support"]]
            sup_lbl = SUPPORT_LABEL[ref["support"]]
            if b is None:
                cite_html = f'<span class="miss">⚠ PMID {esc(pmid)} を PubMed から取得できませんでした（要手動確認）</span>'
                ids_html = ""
            else:
                cite_html = f'<span class="cite">{esc(citation(b))}</span>'
                links = [f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pmid}/" target="_blank">PMID {pmid}</a>']
                if b["doi"]:
                    links.append(f'<a href="https://doi.org/{esc(b["doi"])}" target="_blank">DOI</a>')
                ids_html = '<div class="ids">' + "".join(links) + "</div>"
                if b["abstract"]:
                    ids_html += f'<details><summary>abstract を表示</summary><div class="abst">{esc(b["abstract"])}</div></details>'
            parts.append(
                f'<tr><td class="num">{n}</td>'
                f'<td>{esc(ref["evidence"])}</td>'
                f'<td>{cite_html}{ids_html}</td>'
                f'<td class="sup"><span class="badge {sup_cls}">{sup_lbl}</span></td></tr>'
            )
        parts.append("</tbody></table></section>")

    miss_note = ""
    if missing:
        miss_note = '<p class="miss">⚠ 取得できなかった PMID: ' + ", ".join(esc(m) for m in missing) + "</p>"
    parts.append(f"""
 <footer>
  {miss_note}
  書誌情報の出典: PubMed (NCBI) E-utilities efetch。各行の PMID/DOI リンクから原文にアクセスできます。<br>
  Evidence 要約と支持度判定は作成補助によるもので、最終確認は原文 abstract で行ってください。
 </footer>
</div></body></html>""")
    return "".join(parts)


def main():
    all_pmids = [r["pmid"] for t in THEMES for r in t["refs"]]
    print(f"fetching {len(set(all_pmids))} unique PMIDs from PubMed ...")
    biblio = fetch_pubmed(all_pmids)
    missing = [p for p in dict.fromkeys(all_pmids) if p not in biblio]
    for p in dict.fromkeys(all_pmids):
        tag = "OK " if p in biblio else "MISS"
        ttl = (biblio[p]["title"][:70] if p in biblio else "")
        print(f"  [{tag}] {p}  {ttl}")
    html_str = build_html(THEMES, biblio, missing)
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), OUTPUT_FILENAME)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_str)
    print(f"\nsaved: {out_path}")
    if missing:
        print("WARNING missing PMIDs:", missing)


if __name__ == "__main__":
    main()
