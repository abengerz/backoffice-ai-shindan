#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""県別ページの数字を一次ソースから取り直して data/prefs.json を更新する。

    python3 refresh_prefs.py            取り直して、変わっていれば書き込む
    python3 refresh_prefs.py --dry-run  取り直すが書き込まない（差分だけ出す）

数字が古いまま公開されているのがいちばんまずいので、人が気づくのを待たずに
機械で追う。取得元は厚生労働省・全国健康保険協会・自社の九州補助金ナビ。
いずれも出典を明示したうえで利用している。

**どれか1つでも取れなかったら、何も書かずに異常終了する。**
一部だけ新しくて一部が古い、という状態がいちばん分かりにくいため。

変わる時期:
  最低賃金        毎年10〜12月（発効日は県ごとに違う）
  協会けんぽ料率  毎年3月分（4月納付分）から
  補助金の件数    巡回のたび（毎日01:43 JST）
"""
import datetime
import html
import io
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "data", "prefs.json")
UA = "Mozilla/5.0 (compatible; avengerz-shindan/1.0)"

KY = ["福岡県", "佐賀県", "長崎県", "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県"]
SLUG = {"福岡県": "fukuoka", "佐賀県": "saga", "長崎県": "nagasaki", "熊本県": "kumamoto",
        "大分県": "oita", "宮崎県": "miyazaki", "鹿児島県": "kagoshima", "沖縄県": "okinawa"}

MHLW = ("https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/"
        "roudoukijun/minimumichiran/")
KENPO = "https://www.kyoukaikenpo.or.jp/g7/cat330/sb3130/r{:02d}/"
# 補助金は自分のところのデータ。手元にあればそれを、無ければ公開リポジトリから。
MUNI_LOCAL = os.path.join(ROOT, "..", "kyushu-hojokin", "data", "municipal.json")
MUNI_RAW = ("https://raw.githubusercontent.com/abengerz/kyushu-hojokin/"
            "main/data/municipal.json")

ZEN = str.maketrans("０１２３４５６７８９．％（）", "0123456789.%()")
IT_KW = re.compile(r"(DX|ＤＸ|デジタル|IT|ＩＴ|ソフト|システム|電子|クラウド|情報化|"
                   r"業務効率|生産性|省力|自動化|AI|ＡＩ|テレワーク|インボイス|キャッシュレス)")


class Stale(Exception):
    """取得に失敗した。古い数字を残したまま先へ進まない。"""


def get(url, binary=False):
    """urllib で取りに行き、TLS で弾かれたら curl に落とす。

    協会けんぽのサーバは macOS 同梱 Python の LibreSSL と折り合いが悪く
    TLSV1_ALERT_PROTOCOL_VERSION を返す。curl では通るのでそちらを使う。
    """
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
    except Exception as e:
        out = subprocess.run(["curl", "-sL", "--max-time", "60", "-A", UA, url],
                             capture_output=True)
        if out.returncode != 0 or not out.stdout:
            raise Stale("{} を取得できませんでした（urllib: {}）".format(url, e))
        raw = out.stdout
    if binary:
        return raw
    for enc in ("utf-8", "cp932", "euc-jp"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def text_of(page):
    page = re.sub(r"<(script|style).*?</\1>", " ", page, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return re.sub(r"\s+", " ", t).translate(ZEN)


# ------------------------------------------------------------------ 最低賃金
def fetch_wage():
    """厚労省の一覧ページから、全国一覧のPDFを見つけて読む。

    一覧ページ本体は JavaScript で表を描いていて、HTMLからは表が取れない。
    PDFへのリンクは生のHTMLに入っているので、そこから辿る。
    リンク先のファイル名は年度ごとに変わるので、固定せずリンク文字列で探す。
    """
    page = get(MHLW)
    # 「改定状況」のPDF（平成14年度からの推移）は別物なので外す
    cands = [(h, t) for h, t in re.findall(r'href="([^"]+\.pdf)"[^>]*>([^<]*)', page)
             if "全国一覧" in t and "改定状況" not in t]
    if not cands:
        raise Stale("厚労省のページに『地域別最低賃金全国一覧』のPDFリンクが見つかりません。"
                    "ページの作りが変わった可能性があります: " + MHLW)
    href, label = cands[0]
    url = href if href.startswith("http") else "https://www.mhlw.go.jp" + href
    pdf = get(url, binary=True)

    try:
        import fitz
    except ImportError:
        raise Stale("PyMuPDF が入っていません（pip install pymupdf）。"
                    "最低賃金のPDFを読めません")
    doc = fitz.open(stream=pdf, filetype="pdf")
    t = "\n".join(p.get_text() for p in doc)
    # 県名の中に全角スペースが入っている（「沖　縄」）。空白を全部落としてから拾う。
    t = re.sub(r"[ \t\u3000]+", "", t.translate(ZEN))

    out, miss = {}, []
    for pref in KY:
        k = pref[:-1]
        m = re.search(k + r"\n?([1-9],\d{3})\n?\(?([1-9],\d{3})\)?\n?"
                          r"(\d+)\n?([\d.]+)%\n?令和(\d+)年(\d+)月(\d+)日", t)
        if not m:
            miss.append(pref)
            continue
        amt, prev, up, rate, y, mo, dd = m.groups()
        out[pref] = {
            "最低賃金": int(amt.replace(",", "")),
            "最低賃金_前年": int(prev.replace(",", "")),
            "最低賃金_引上げ": int(up),
            "最低賃金_発効日": "令和{}年{}月{}日".format(y, mo, dd),
            "最低賃金_発効日ISO": "{:04d}-{:02d}-{:02d}".format(2018 + int(y), int(mo), int(dd)),
        }
    if miss:
        raise Stale("最低賃金を読めなかった県があります: {}（PDFの書式が変わった"
                    "可能性があります: {}）".format("・".join(miss), url))
    return out, url, label.strip()


# ------------------------------------------------------------- 協会けんぽ料率
def _reiwa_now():
    d = datetime.date.today()
    # 料率は3月分（4月納付分）から変わる。1〜3月はまだ前年度の表が最新。
    y = d.year - 2018
    return y if d.month >= 4 else y - 1


def fetch_kenpo():
    """協会けんぽの都道府県単位保険料率。年度のページを新しいほうから探す。

    URLに年度が入っている（.../r08/）。新年度のページは、年度が替わる少し前に
    公開されることがあるので、1つ先の年度から順に当たって、最初に表が
    取れたページを使う。
    """
    base = _reiwa_now()
    tried = []
    for y in (base + 1, base, base - 1):
        if y < 1:
            continue
        url = KENPO.format(y)
        tried.append(url)
        try:
            t = text_of(get(url))
        except Stale:
            continue
        rows = re.findall(r"([一-龥]{2,4}[都道府県])\s*([\d.]+)%\s*[↓↑→]\s*([\d.]+)%", t)
        rates = {p: {"prev": float(a), "curr": float(b)} for p, a, b in rows}
        if sum(1 for p in KY if p in rates) < len(KY):
            continue
        kaigo = re.search(r"介護保険料率\(([\d.]+)%\)", t)
        kosodate = re.search(r"子ども・子育て支援金\(([\d.]+)%\)", t)
        if not kaigo or not kosodate:
            continue
        return (rates, float(kaigo.group(1)), float(kosodate.group(1)),
                url, "令和{}年度".format(y))
    raise Stale("協会けんぽの料率表を読めませんでした。当たったURL: " + " / ".join(tried))


# --------------------------------------------------------------------- 補助金
def fetch_hojokin():
    """九州補助金ナビが集めた市区町村の独自制度。手元に無ければ公開リポジトリから。"""
    if os.path.exists(MUNI_LOCAL):
        src = os.path.abspath(MUNI_LOCAL)
        recs = json.load(io.open(MUNI_LOCAL, encoding="utf-8"))
    else:
        src = MUNI_RAW
        recs = json.loads(get(MUNI_RAW))
    if not isinstance(recs, list) or len(recs) < 1000:
        raise Stale("補助金のデータが少なすぎます（{}件）。取得に失敗している"
                    "可能性があります: {}".format(len(recs), src))

    romaji = {}
    sf = os.path.join(ROOT, "..", "kyushu-hojokin", "data", "muni_slug.json")
    if os.path.exists(sf):
        romaji = json.load(io.open(sf, encoding="utf-8"))
    else:
        try:
            romaji = json.loads(get(MUNI_RAW.replace("municipal.json", "muni_slug.json")))
        except Stale:
            pass   # ローマ字が無ければリンク無しで出す。数字は出せる。

    cnt, muni, it = {}, {}, {}
    for p in KY:
        cnt[p], muni[p], it[p] = 0, {}, []
    for r in recs:
        p = r.get("pref")
        if p not in cnt:
            continue
        cnt[p] += 1
        m = r.get("muni", "")
        muni[p][m] = muni[p].get(m, 0) + 1
        if IT_KW.search(r.get("title", "")):
            it[p].append({"muni": m, "title": r["title"], "max": r.get("max") or 0,
                          "slug": romaji.get("{}/{}".format(p, m), "")})
    out = {}
    for p in KY:
        if cnt[p] == 0:
            raise Stale("{} の制度が0件です。取得に失敗している可能性があります".format(p))
        it[p].sort(key=lambda x: -x["max"])
        out[p] = {
            "補助金_件数": cnt[p],
            "補助金_自治体数": len(muni[p]),
            "主な自治体": [[k, v] for k, v in
                          sorted(muni[p].items(), key=lambda kv: -kv[1])[:8]],
            "IT関連": it[p][:12],
        }
    return out, src


# ----------------------------------------------------------------------- 本体
def sanity(new, old):
    """読み違えた数字をそのまま公開しないための歯止め。

    出典の書式が少し変わったとき、正規表現が「何かには当たるが別の数字を拾う」
    のがいちばん怖い。止まってくれれば気づけるが、もっともらしい数字が
    静かに公開されると気づけない。ありえない値と、ありえない動き方で弾く。
    """
    g = new["_全国共通"]
    if not 0.5 <= g["介護保険料率"] <= 3.0:
        raise Stale("介護保険料率が{}%。読み違えている可能性があります".format(g["介護保険料率"]))
    if not 0.05 <= g["子ども・子育て支援金"] <= 2.0:
        raise Stale("子ども・子育て支援金が{}%。読み違えている可能性があります"
                    .format(g["子ども・子育て支援金"]))
    for p in KY:
        w, o = new["県"][p], (old or {}).get("県", {}).get(p, {})
        if not 900 <= w["最低賃金"] <= 3000:
            raise Stale("{}の最低賃金が{}円。読み違えている可能性があります"
                        .format(p, w["最低賃金"]))
        if w["最低賃金"] <= w["最低賃金_前年"]:
            raise Stale("{}の最低賃金が前年({}円)以下の{}円。地域別最低賃金は下がらないので、"
                        "列を取り違えている可能性があります"
                        .format(p, w["最低賃金_前年"], w["最低賃金"]))
        if o.get("最低賃金") and w["最低賃金"] < o["最低賃金"]:
            raise Stale("{}の最低賃金が前回取得({}円)より低い{}円になっています"
                        .format(p, o["最低賃金"], w["最低賃金"]))
        if not 8.0 <= w["健保料率"] <= 15.0:
            raise Stale("{}の健康保険料率が{}%。読み違えている可能性があります"
                        .format(p, w["健保料率"]))
        n, a = w["補助金_件数"], o.get("補助金_件数")
        if a and not (a * 0.5 <= n <= a * 1.5):
            raise Stale("{}の補助金が{}件→{}件と大きく動いています。巡回が途中で"
                        "落ちた可能性があるので、確認してから入れてください"
                        .format(p, a, n))


def diff_lines(old, new):
    """人が読んで分かる差分。数字が動いたところだけ出す。"""
    lines = []
    if not old:
        return ["  （はじめての取得）"]
    for p in KY:
        a, b = old.get("県", {}).get(p, {}), new["県"][p]
        for k in ("最低賃金", "最低賃金_発効日", "健保料率", "補助金_件数", "補助金_自治体数"):
            if a.get(k) != b.get(k):
                lines.append("  {} {}: {} → {}".format(p, k, a.get(k, "―"), b.get(k)))
        na, nb = len(a.get("IT関連", [])), len(b.get("IT関連", []))
        if na != nb:
            lines.append("  {} IT関連の制度: {}件 → {}件".format(p, na, nb))
    return lines or ["  数字に変わりはありません"]


def main():
    dry = "--dry-run" in sys.argv
    print("一次ソースから取り直します" + ("（--dry-run 書き込みません）" if dry else ""))

    wage, wage_url, wage_label = fetch_wage()
    print("  最低賃金   {} ← {}".format(wage_label or "全国一覧", wage_url))
    rates, kaigo, kosodate, kenpo_url, kenpo_year = fetch_kenpo()
    print("  保険料率   {} ← {}".format(kenpo_year, kenpo_url))
    hoj, hoj_src = fetch_hojokin()
    print("  補助金     {}件 ← {}".format(sum(v["補助金_件数"] for v in hoj.values()), hoj_src))

    today = datetime.date.today().isoformat()
    new = {
        # 確認日は毎回の実行で更新する（ページに出すのはこちら。読む人が知りたいのは
        # 「いつ時点の数字か」であって「いつ変わったか」ではない）。
        # 更新日は、数字が実際に動いたときだけ進める。
        "_確認日": today,
        "_更新日": today,
        "_出典": {
            "最低賃金": "厚生労働省「地域別最低賃金の全国一覧」 " + wage_url,
            "健康保険料率": "全国健康保険協会（協会けんぽ）{} 都道府県単位保険料率 {}".format(
                kenpo_year, kenpo_url),
            "補助金": "九州補助金ナビが各自治体の公式サイトから収集した市区町村の独自制度"
                      "（{}時点）".format(today),
            "IT関連の制度": "同上のうち、制度名にデジタル・IT・業務効率化などの語を"
                            "含むものを抜き出した",
        },
        "_全国共通": {"介護保険料率": kaigo, "子ども・子育て支援金": kosodate,
                      "厚生年金": 18.3},
        "県": {},
    }
    for p in KY:
        new["県"][p] = dict(
            {"slug": SLUG[p]}, **dict(
                wage[p],
                健保料率_前年度=rates[p]["prev"], 健保料率=rates[p]["curr"],
                **hoj[p]))

    old = json.load(io.open(OUT, encoding="utf-8")) if os.path.exists(OUT) else None
    sanity(new, old)

    moved = (not old or old.get("県") != new["県"]
             or old.get("_全国共通") != new["_全国共通"])
    if not moved:
        # 数字が動いていなければ、更新日は前のまま。確認日だけ進む。
        new["_更新日"] = old.get("_更新日") or old.get("_取得日") or today

    print("\n差分:")
    for ln in diff_lines(old, new):
        print(ln)
    if not moved:
        print("  （確認日だけ {} に進めます。ページの日付が新しくなります）".format(today))

    if dry:
        return 0
    io.open(OUT, "w", encoding="utf-8").write(
        json.dumps(new, ensure_ascii=False, indent=1))
    print("\n{} を書きました".format(os.path.relpath(OUT, ROOT)))
    print("ページに反映するには: python3 build_pages.py")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stale as e:
        print("\n取得できませんでした。data/prefs.json は変えていません。", file=sys.stderr)
        print("  " + str(e), file=sys.stderr)
        sys.exit(1)
