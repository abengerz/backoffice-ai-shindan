#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""診断サイトに、検索から人が来るための読み物ページを作る。

  python3 build_pages.py

なぜ作るか（2026-12-26 に Search Console と GA4 を見て決めた）:
  診断サイトは index と zeirishi の2ページしかなく、90日の検索表示が9回しかない。
  順位は3.4位・4.5位で上位には出ているので、順位ではなく「狙っている語を
  誰も検索していない」のが原因だった。拾えた語は「bpo 無料 診断」と「むけai」だけ。

  一方で、コーポレートの /ai-bpo/ には実際の需要が出ている（90日）:
    ai bpo              表示58  順位34.1
    ai bpo とは系4語    表示20  順位23〜26
    経理ai bpo          表示 4  順位14.2
  サジェストでも「経理代行 相場」「経理代行 料金表」「記帳代行 相場」が出る。
  需要があるのに、受け皿のページが無い。そこをこの2ページで埋める。

書かないもの（note-team/CLAUDE.md と同じ約束）:
  - 顧問先の社数・名前・財務
  - 実測していない効果（「◯%削減できます」は測るまで書かない）
  - 煽り（劇的・圧倒的・革命）
  - 税務の個別判断。税理士法の線は越えない
  - 競合の個別名と価格。相場は帯で見せ、出典は公表元だけを挙げる
    （小さな同業を名指しで並べて自社を上に置く形にはしない）

料金について:
  自社の金額はこのページに書かない。規模で変わるので診断で出す。
  べた書きすると site/index.html の定数と食い違ったまま残る（料金の連動表.md 参照）。
"""
import datetime, io, json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "site")
BASE = "https://shindan.avengerz-japan.com"
HOJOKIN = "https://hojokin.avengerz-japan.com/"
GA = "G-L3CLM9H3YQ"
TODAY = datetime.date.today().isoformat()

CSS = """
:root{--paper:#FAFAFA;--paper-2:#FFFFFF;--ice:#EEF1F4;--ink:#23272F;
 --ink-70:rgba(35,39,47,.72);--ink-55:rgba(35,39,47,.55);--ink-40:rgba(35,39,47,.40);
 --rule:rgba(35,39,47,.10);--rule-2:rgba(35,39,47,.055);--ai:#30A8B0;--ai-2:#28939A;
 --alert:#E2563B;--max:1180px;
 --serif:"Outfit","Noto Sans JP",-apple-system,"Hiragino Sans",sans-serif;
 --sans:"Noto Sans JP",-apple-system,"Hiragino Sans","Yu Gothic",sans-serif;
 --r-m:14px;--r-l:20px;--ease:cubic-bezier(.22,1,.36,1)}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);
 font-size:16px;line-height:1.85;font-feature-settings:"palt" 1;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.wrap{max-width:var(--max);margin:0 auto;padding:0 24px}
.narrow{max-width:800px}
.topbar{background:var(--paper);color:var(--ink-40);font-size:12px;letter-spacing:.04em;
 border-bottom:1px solid var(--rule-2)}
.topbar .wrap{display:flex;justify-content:space-between;align-items:center;gap:16px;
 min-height:36px;flex-wrap:wrap}
.topbar nav{display:flex;gap:16px}
.topbar a:hover{color:var(--ink)}
header.site{position:sticky;top:0;z-index:50;background:rgba(250,250,250,.86);
 backdrop-filter:blur(14px);border-bottom:1px solid var(--rule-2)}
header.site .wrap{display:flex;align-items:center;gap:20px;min-height:66px}
.brand{display:flex;align-items:center;gap:11px}
.brand .mark{width:30px;height:30px;flex:none}
.brand b{font-family:var(--serif);font-size:15px;letter-spacing:.02em;display:block;line-height:1.3}
.brand small{color:var(--ink-40);font-size:10.5px;letter-spacing:.1em;display:block}
nav.main{display:flex;gap:20px;margin-left:auto;font-size:13.5px;color:var(--ink-55)}
nav.main a:hover{color:var(--ink)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:9px;font-weight:700;
 font-size:14px;padding:13px 26px;border:1px solid var(--ink);background:var(--ink);color:#fff;
 border-radius:999px;transition:.2s var(--ease)}
.btn:hover{background:var(--ai);border-color:var(--ai)}
.btn.sm{padding:9px 18px;font-size:13px}
.btn.ghost{background:transparent;color:var(--ink)}
.crumbs{font-size:12px;color:var(--ink-40);padding:18px 0 0}
.crumbs a:hover{color:var(--ink)}.crumbs span{margin:0 7px}
.hd{padding:26px 0 8px}
.hd .eyebrow{font-family:var(--serif);font-size:11px;letter-spacing:.16em;color:var(--ai);margin:0 0 10px}
h1{font-family:var(--serif);font-size:31px;line-height:1.5;letter-spacing:.02em;margin:0 0 14px}
.lede{color:var(--ink-70);font-size:15px;margin:0 0 6px}
.meta{color:var(--ink-40);font-size:12px;margin:14px 0 0}
section.body{padding:14px 0 10px}
h2{font-family:var(--serif);font-size:21px;letter-spacing:.02em;margin:40px 0 12px;
 padding-top:18px;border-top:1px solid var(--rule)}
h3{font-size:16px;margin:26px 0 6px}
p{margin:0 0 15px;color:var(--ink-70)}
ul,ol{margin:0 0 16px;padding-left:1.25em;color:var(--ink-70)}
li{margin:0 0 7px}
b,strong{color:var(--ink)}
table{width:100%;border-collapse:collapse;margin:8px 0 10px;font-size:14px}
th{text-align:left;font-weight:500;font-size:12px;color:var(--ink-40);letter-spacing:.05em;
 border-bottom:1px solid var(--rule);padding:7px 10px}
td{padding:9px 10px;border-bottom:1px solid var(--rule-2);color:var(--ink-70)}
td b{color:var(--ink)}
tr:last-child td{border-bottom:none}
.note{background:var(--ice);border-radius:var(--r-m);padding:16px 18px;font-size:13.5px;
 color:var(--ink-55);margin:0 0 18px}
.cta{background:var(--paper-2);border:1px solid var(--rule);border-radius:var(--r-l);
 padding:28px;margin:34px 0 10px;text-align:center}
.cta h2{border:none;padding:0;margin:0 0 8px;font-size:19px}
.cta p{font-size:14px;margin:0 0 18px}
.prefs{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 0}
.prefs a{display:inline-block;padding:8px 14px;border:1px solid var(--line);
border-radius:999px;font-size:14px;text-decoration:none;color:var(--ink)}
.prefs a:hover{border-color:var(--ai);color:var(--ai)}
.src{font-size:12.5px;color:var(--ink-40)}
.src a{text-decoration:underline;text-underline-offset:2px}
.src li{margin:0 0 4px}
footer.site{border-top:1px solid var(--rule);margin-top:46px;padding:34px 0 56px;
 color:var(--ink-40);font-size:12.5px}
footer.site .wrap{display:flex;justify-content:space-between;gap:18px;flex-wrap:wrap}
footer.site a:hover{color:var(--ink)}
@media(max-width:760px){h1{font-size:25px}nav.main{display:none}.wrap{padding:0 18px}}
"""

MARK = ('<svg class="mark" viewBox="0 0 32 32" aria-hidden="true">'
        '<rect x="2" y="6" width="5.5" height="22" rx="1.8" fill="#23272F"/>'
        '<rect x="9.5" y="12" width="5.5" height="16" rx="1.8" fill="#23272F" opacity=".5"/>'
        '<rect x="17" y="17" width="5.5" height="11" rx="1.8" fill="#30A8B0"/>'
        '<rect x="24.5" y="21.5" width="5.5" height="6.5" rx="1.8" fill="#30A8B0" opacity=".55"/></svg>')


def layout(path, title, desc, eyebrow, h1, lede, body, crumb, schema=""):
    url = BASE + "/" + path
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="AVENGERZ">
<meta property="og:locale" content="ja_JP">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta name="twitter:card" content="summary_large_image">
<meta property="og:image" content="{BASE}/assets/og.png?v=20261219">
<meta name="twitter:image" content="{BASE}/assets/og.png?v=20261219">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" type="image/png" href="/icon-192.png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#23272F">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&family=Outfit:wght@500;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
<script async src="https://www.googletagmanager.com/gtag/js?id={GA}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}
gtag('js',new Date());gtag('config','{GA}');</script>
<script type="application/ld+json">{schema}</script>
</head>
<body>
<div class="topbar"><div class="wrap">
 <span>九州・沖縄の事業者むけ　バックオフィスAI化の無料診断</span>
 <nav><a href="/zeirishi/">税理士事務所の方へ</a><a href="{HOJOKIN}">九州補助金ナビ</a><a href="https://avengerz-japan.com/">運営会社</a></nav>
</div></div>
<header class="site"><div class="wrap">
 <a class="brand" href="/">{MARK}<span><b>バックオフィスAI診断</b><small>AVENGERZ ／ 九州・沖縄</small></span></a>
 <nav class="main"><a href="/ai-bpo/">AI BPOとは</a><a href="/price/">料金の相場</a><a href="{HOJOKIN}">補助金をさがす</a></nav>
 <a class="btn sm" href="/">診断をはじめる</a>
</div></header>
<main>
<div class="wrap narrow">
 <div class="crumbs"><a href="/">バックオフィスAI診断</a><span>/</span>{crumb}</div>
 <div class="hd">
  <p class="eyebrow">{eyebrow}</p>
  <h1>{h1}</h1>
  <p class="lede">{lede}</p>
 </div>
</div>
<div class="wrap narrow"><section class="body">
{body}
</section></div>
</main>
<footer class="site"><div class="wrap">
 <span>株式会社アベンジャーズ｜AI BPO（九州・沖縄）</span>
 <nav style="display:flex;gap:18px;flex-wrap:wrap">
  <a href="https://avengerz-japan.com/">コーポレートサイト</a>
  <a href="/zeirishi/">税理士事務所の方へ</a>
  <a href="{HOJOKIN}">九州補助金ナビ</a>
 </nav>
</div></footer>
</body>
</html>
"""


def crumbs_ld(pairs):
    items = ",".join(
        '{{"@type":"ListItem","position":{},"name":"{}","item":"{}"}}'.format(i + 1, n, u)
        for i, (n, u) in enumerate(pairs))
    return '{{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{}]}}'.format(items)


def cta(title, text, label="8問2分の診断をはじめる"):
    return (f'<div class="cta"><h2>{title}</h2><p>{text}</p>'
            f'<a class="btn" href="/">{label}</a></div>')


def write(path, html):
    p = os.path.join(SITE, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8").write(html)
    return path, len(html)


# ====================================================== 1. AI BPOとは
AI_BPO_BODY = """
<p>BPO（ビジネス・プロセス・アウトソーシング）は、社内の業務を外の会社に任せることです。
AI BPOは、その業務をそのまま人手で引き受けるのではなく、<b>先に工程をAIで組み替えてから引き受ける</b>ことを指します。</p>

<p>言葉としてはまだ定まっていません。「AIツールを売る」「AIの使い方を教える」ところまでを
AI BPOと呼ぶ会社もあります。ここでは、実際に業務を受けている側から見た整理を書きます。</p>

<h2>従来のBPOとの違い</h2>
<table>
<thead><tr><th>　</th><th>従来のBPO</th><th>AI BPO</th></tr></thead>
<tbody>
<tr><td><b>処理量を増やすには</b></td><td>人を増やす</td><td>工程を変える</td></tr>
<tr><td><b>料金の決まり方</b></td><td>作業量（仕訳数・時間）に比例しやすい</td><td>対象の業務範囲で決めやすい</td></tr>
<tr><td><b>担当者が抜けたとき</b></td><td>引き継ぎが要る</td><td>手順が仕組みの側に残る</td></tr>
<tr><td><b>向いている状態</b></td><td>処理する量が多い</td><td>量より、属人化や手戻りが問題</td></tr>
</tbody></table>

<p>この違いは、どちらが優れているという話ではありません。
<b>仕訳を大量に入れるだけなら、従来型のほうが安く済みます。</b>
AIを挟む意味が出るのは、転記・突き合わせ・確認のように
「人が毎回同じ判断をしている」工程が残っているときです。</p>

<h2>経理のどこまでをAIに渡せるか</h2>
<p>渡せる範囲と、人が持ったままにする範囲は、はっきり分かれます。
ここを曖昧にしたまま導入すると、確認作業だけが増えます。</p>
<table>
<thead><tr><th>工程</th><th>扱い</th><th>理由</th></tr></thead>
<tbody>
<tr><td>証憑の読み取り・入力</td><td><b>渡せる</b></td><td>形が決まっていて、間違いも見つけやすい</td></tr>
<tr><td>定型の仕訳</td><td><b>渡せる</b></td><td>過去と同じ型を当てるだけ</td></tr>
<tr><td>請求書の作成・送付</td><td><b>渡せる</b></td><td>元の数字が決まれば機械的</td></tr>
<tr><td>残高の突き合わせ</td><td><b>渡せる</b></td><td>差分を出すところまでは自動でよい</td></tr>
<tr><td>差分の原因を決める</td><td>人が持つ</td><td>現場に聞かないと分からないことがある</td></tr>
<tr><td>例外処理・新しい取引の判断</td><td>人が持つ</td><td>前例が無いので当てる型が無い</td></tr>
<tr><td>税務の判断</td><td><b>税理士</b></td><td>税理士法で定められた業務。当社は行いません</td></tr>
</tbody></table>

<div class="note">当社は税理士事務所ではありません。記帳や資料の整備までを受け、
税務申告や税務相談は、顧問の税理士の先生に行っていただきます。
税理士事務所と組んで進める形もとっています。</div>

<h2>使っているもの</h2>
<p>会計は<b>freee</b>、文章と判断の補助に<b>Claude</b>、社内の手順や情報の置き場に<b>Notion</b>を使っています。
特別なシステムを新しく作るのではなく、すでにあるものを組み合わせます。
乗り換えが要る場合も、移行そのものを引き受けます。</p>

<h2>向く会社、向かない会社</h2>
<h3>向いていること</h3>
<ul>
<li>経理の担当者が1人しかおらず、その人が抜けると止まる</li>
<li>会計ソフトは入れたのに、結局その前後を手で埋めている</li>
<li>月次が締まるのが翌月の後半になる</li>
<li>人を採りたいが、経理1人分の求人が埋まらない</li>
</ul>
<h3>向いていないこと</h3>
<ul>
<li>仕訳を入れてもらうだけでよい場合。記帳代行のほうが安く済みます</li>
<li>いまの手順を一切変えたくない場合。工程を変えないとAIを挟む場所がありません</li>
<li>紙の書類を紙のまま回し続けたい場合</li>
</ul>

<h2>補助金が使えることがあります</h2>
<p>ソフトの導入や業務の見直しに対して、国・県・市区町村が制度を用意していることがあります。
当社では九州・沖縄8県の制度を集めた
<a href="HOJOKIN_URL"><b>九州補助金ナビ</b></a>を運営していて、
国のオープンデータと282自治体の公式サイトから集めたものを無料で公開しています。
制度ごとに要件が違うので、該当するかどうかは公式ページでご確認ください。</p>

PREF_NAV

CTA_SLOT
"""

# ====================================================== 2. 料金の相場
PRICE_BODY = """
<p>公表されている料金を集めると、
<b>2つの層にはっきり割れていて、その間がほとんど空いています。</b></p>

<table>
<thead><tr><th>層</th><th>月額の帯</th><th>主に何をするか</th></tr></thead>
<tbody>
<tr><td><b>記帳代行</b></td><td><b>5,000〜30,000円</b></td><td>仕訳を入力する。仕訳数で課金されることが多い</td></tr>
<tr><td>（ここが空いている）</td><td>30,000〜100,000円</td><td>公表している会社がほとんど無い帯</td></tr>
<tr><td><b>経理BPO</b></td><td><b>100,000〜600,000円</b></td><td>経理業務をまとめて引き受ける。担当者が付く</td></tr>
</tbody></table>

<p>九州・沖縄で検索して出てくる事務所は、ほぼ全部が上の層です。
全国展開しているBPOは下の層で、従業員5名の会社でも月10万円からという提示になります。</p>

<h2>なぜ2つに割れるのか</h2>
<p>課金の仕組みが違うからです。</p>
<p><b>記帳代行は仕訳の数で決まります。</b>「100仕訳で16,500円」「1仕訳80円」といった形です。
この建て付けだと、何時間かかっても仕訳が増えなければ金額は変わりません。
だから安く出せる代わりに、<b>仕訳を入れる以外のことは範囲の外</b>になります。</p>
<p><b>経理BPOは人の時間で決まります。</b>「20名以下・月30時間」のように、
使う時間で値段が付きます。範囲は広くなりますが、
人を貼る以上そこから安くはなりません。</p>

<h2>「月5,000円」と「月15万円」は、同じ仕事ではありません</h2>
<p>見積もりを比べるときは、金額より先に<b>どこまでが範囲か</b>を確かめたほうが早いです。
よく外れているのは次のところです。</p>
<table>
<thead><tr><th>確かめること</th><th>よくある落とし穴</th></tr></thead>
<tbody>
<tr><td>証憑を誰が揃えるか</td><td>こちらで整理して渡す前提になっている</td></tr>
<tr><td>仕訳数の上限</td><td>超過分が100仕訳ごとに加算される</td></tr>
<tr><td>請求・支払が入るか</td><td>記帳だけで、請求書の作成は別料金</td></tr>
<tr><td>給与計算が入るか</td><td>ほぼ別。社労士の領域と分かれる</td></tr>
<tr><td>会計ソフトの利用料</td><td>別。こちらで契約することが多い</td></tr>
<tr><td>年末調整・決算</td><td>別。税理士の業務になる</td></tr>
<tr><td>月次がいつ締まるか</td><td>締め日が決まっていない契約がある</td></tr>
</tbody></table>

<div class="note">価格を公表している会社自体が多くありません。
全国系はほとんどが個別見積もりで、公表しているのは一部です。
下の出典は、いずれも各社の公式ページか、公開されている比較記事です。
比較記事の数字は公式発表ではないため、実際の見積もりとは差が出ます。</div>

<h2>当社がどこにいるか</h2>
<p>当社は、空いている真ん中の帯をまたぐ位置に料金を引いています。
記帳だけなら上の層のほうが安く、人を貼ってほしいなら下の層のほうが確実です。
その間、<b>「工程を変えて、人を増やさずに回るようにする」</b>ところを受けています。</p>
<p>金額は従業員規模と、任せる業務の範囲で変わります。
固定の料金表を1つ出しても自社に当てはまらないので、
<b>8問の診断で、自社の場合の月額と、いま何時間かかっているかを出す</b>形にしています。
登録は要りません。</p>

PREF_NAV

CTA_SLOT

<h2>出典</h2>
<p class="src">2026年12月13日に確認した、公表されている情報です。料金は改定されることがあるので、
最新は各社の公式ページでご確認ください。</p>
<ul class="src">
<li><a href="https://biz.moneyforward.com/campaign/keiri_bpo/" rel="nofollow" target="_blank">中小企業向け経理代行（マネーフォワード公式）</a></li>
<li><a href="https://note.freee.co.jp/n/n7567f76c501a" rel="nofollow" target="_blank">“超伴走型”「freee AIコンサル」とは（freee公式note）</a></li>
<li><a href="https://biz.moneyforward.com/accounting/basic/83900/" rel="nofollow" target="_blank">沖縄で経理代行サービスを依頼するには（マネーフォワード）</a></li>
<li><a href="https://biz.moneyforward.com/accounting/basic/83883/" rel="nofollow" target="_blank">鹿児島で経理代行サービスを依頼するには（マネーフォワード）</a></li>
<li><a href="https://boxil.jp/mag/a3050/" rel="nofollow" target="_blank">経理代行サービス・経理アウトソーシング会社比較（BOXIL）</a></li>
<li><a href="https://it-trend.jp/accounting_outsourcing/9602/price" rel="nofollow" target="_blank">メリービズの価格・料金プラン（ITトレンド）</a></li>
</ul>
"""


PREF_NAV = """
<h2>県別の数字</h2>
<p>最低賃金・社会保険の料率・使える補助金は県ごとに違います。
九州・沖縄8県ぶんを、それぞれのページにまとめました。括弧の中は最低賃金です。</p>
PREFLINKS_SLOT
"""

PAGES = [
    dict(path="ai-bpo/index.html", url="ai-bpo/",
         title="AI BPOとは？ BPOとの違いと、任せられる範囲｜AVENGERZ",
         desc="AI BPOは、業務をそのまま人手で引き受けるのではなく、先に工程をAIで組み替えてから"
              "引き受けることです。従来のBPOとの違い、経理のどこまでをAIに渡せてどこで止めるか、"
              "向く会社と向かない会社を、九州・沖縄で実際に受けている側から整理しました。",
         eyebrow="WHAT IS AI BPO", crumb="AI BPOとは",
         h1="AI BPOとは何か。<br>BPOとの違いと、任せられる範囲",
         lede="AIを使う外注、という意味では説明になりません。"
              "従来のBPOと何が違うのか、経理のどこまでを渡せてどこで止めるのかを書きます。",
         body=AI_BPO_BODY,
         cta=("自社はどこまで渡せるのか、2分で出します",
              "8つの質問に答えると、いまのAI活用度と、どの業務をいくらで任せられるかが出ます。"
              "登録もメールアドレスも要りません。")),
    dict(path="price/index.html", url="price/",
         title="経理代行・記帳代行の料金相場（2026年12月調べ）｜AVENGERZ",
         desc="公表されている料金を17社ぶん集めると、月5,000〜30,000円の記帳代行と、"
              "月100,000円超の経理BPOに割れていて、間の帯がほとんど空いていました。"
              "課金の仕組みの違いと、見積もりを比べるときに確かめるところを整理しています。",
         eyebrow="PRICE", crumb="料金の相場",
         h1="経理代行・記帳代行の料金相場。<br>2つの層に割れています",
         lede="2026年12月に、全国と九州・沖縄の17社の公表額を調べました。"
              "金額より先に「どこまでが範囲か」を見たほうが早い、という話です。",
         body=PRICE_BODY,
         cta=("自社の場合はいくらか、2分で出します",
              "従業員規模と任せる範囲で変わるので、8問の診断で出す形にしています。"
              "いま何時間かかっているかと、使える補助金も一緒に表示します。")),
]


def build():
    made = []
    for p in PAGES:
        body = p["body"].replace("HOJOKIN_URL", HOJOKIN)
        body = body.replace("PREF_NAV", PREF_NAV.replace(
            "PREFLINKS_SLOT", pref_links()))
        body = body.replace("CTA_SLOT", cta(p["cta"][0], p["cta"][1]))
        schema = crumbs_ld([("バックオフィスAI診断", BASE + "/"),
                            (p["crumb"], BASE + "/" + p["url"])])
        made.append(write(p["path"], layout(
            p["url"], p["title"], p["desc"], p["eyebrow"],
            p["h1"], p["lede"], body, p["crumb"], schema)))
    made += build_prefs()
    sitemap()
    for path, n in made:
        print("  {:<24} {:,}バイト".format(path, n))
    print("{}ページ書き出し → site/".format(len(made)))
    return made


def sitemap():
    """既存2ページと、ここで作るページをまとめて書き出す。

    もともと手書きだったが、ページが増えると足し忘れるのでここで作る。
    lastmod は、そのHTMLを最後に書き換えた日（ファイルの更新日）に合わせる。
    """
    urls = ([("", "1.0"), ("zeirishi/", "0.8")]
            + [(p["url"], "0.7") for p in PAGES]
            + [("pref/{}/".format(w["slug"]), "0.6") for w in PREFS["県"].values()])
    rows = []
    for u, pri in urls:
        f = os.path.join(SITE, u, "index.html")
        mod = (datetime.date.fromtimestamp(os.path.getmtime(f)).isoformat()
               if os.path.exists(f) else TODAY)
        rows.append("  <url>\n    <loc>{}/{}</loc>\n    <lastmod>{}</lastmod>\n"
                    "    <changefreq>monthly</changefreq>\n    <priority>{}</priority>\n  </url>"
                    .format(BASE, u, mod, pri))
    io.open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!--\n  build_pages.py が書き出しています。手で直さないこと。\n'
        '  ページを足すときは build_pages.py の PAGES に1行足す。\n-->\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows) + "\n</urlset>\n")



# ====================================================== 3. 県別ページ
# 中身が同じページを8枚並べると、検索エンジンから見れば誘導ページでしかない。
# 県ごとに本当に違う一次データ（最低賃金・協会けんぽの料率・その県で集めた
# 補助金の数）を載せられるぶんだけ作る。data/prefs.json に取得日と出典を
# 書いてあるので、数字が古くなったらそこを取り直す。
# 最低賃金は毎年10〜12月、協会けんぽの料率は毎年3月分から変わる。

PREFS = json.load(io.open(os.path.join(ROOT, "data", "prefs.json"), encoding="utf-8"))
HOJOKIN_PREF = "https://hojokin.avengerz-japan.com/pref/{}/"
WORK_H = 160          # 試算に使う月の労働時間
NENKIN = 18.3         # 厚生年金保険料率（全国一律）


def hitohi(pref):
    """最低賃金ちょうどで1人雇ったときの、会社が払う額のざっくり試算。

    標準報酬月額の等級表ではなく、月額賃金にそのまま料率を掛けている。
    等級に当てはめると数百円ずれるので、ページにもその旨を書くこと。
    介護保険（40歳以上）・雇用保険・労災・賞与・交通費は入れていない。
    """
    w = PREFS["県"][pref]
    base = w["最低賃金"] * WORK_H
    kenpo = round(base * w["健保料率"] / 100 / 2)      # 労使折半
    nenkin = round(base * NENKIN / 100 / 2)
    return base, kenpo, nenkin, base + kenpo + nenkin


def pref_body(pref):
    w = PREFS["県"][pref]
    n = pref[:-1]                                      # 「福岡県」→「福岡」
    base, kenpo, nenkin, total = hitohi(pref)
    up_pct = round(w["最低賃金_引上げ"] / w["最低賃金_前年"] * 100, 1)
    kenpo_dir = ("下がりました" if w["健保料率"] < w["健保料率_前年度"]
                 else ("上がりました" if w["健保料率"] > w["健保料率_前年度"] else "据え置きです"))
    hoj = HOJOKIN_PREF.format(w["slug"])
    return f"""
<p>{pref}で経理や総務を人に任せるか、外に出すかを決めるとき、
先に見ておいたほうがいい数字が3つあります。
<b>最低賃金</b>、<b>社会保険の料率</b>、<b>使える補助金</b>です。
どれも県ごとに違います。{_date(PREFS)}時点の、公的な資料にある数字です。</p>

<h2>{pref}の最低賃金</h2>
<table>
<tbody>
<tr><td>時間額</td><td><b>{w["最低賃金"]:,}円</b></td></tr>
<tr><td>前年度</td><td>{w["最低賃金_前年"]:,}円（{w["最低賃金_引上げ"]}円の引上げ・{up_pct}%）</td></tr>
<tr><td>発効日</td><td><b>{w["最低賃金_発効日"]}</b></td></tr>
</tbody></table>
INSIGHT_SLOT
<p>九州・沖縄は<b>発効日が県ごとに1〜2か月ずれます</b>。
複数の県に事業場がある会社は、給与計算の単価を切り替える日を県ごとに分ける必要があります。
同じ月に全県いっせいに変わるわけではありません。</p>

<h2>{pref}の健康保険料率（協会けんぽ）</h2>
<table>
<tbody>
<tr><td>令和8年度</td><td><b>{w["健保料率"]}%</b></td></tr>
<tr><td>令和7年度</td><td>{w["健保料率_前年度"]}%（{kenpo_dir}）</td></tr>
<tr><td>介護保険料率（40〜64歳）</td><td>{PREFS["_全国共通"]["介護保険料率"]}%（全国一律）</td></tr>
<tr><td>子ども・子育て支援金</td><td>{PREFS["_全国共通"]["子ども・子育て支援金"]}%（全国一律）</td></tr>
<tr><td>厚生年金</td><td>{NENKIN}%（全国一律）</td></tr>
</tbody></table>
KENPO_SLOT

<h2>1人雇うと、会社はいくら払うか</h2>
<p>{pref}の最低賃金ちょうどで、月{WORK_H}時間働いてもらった場合の概算です。</p>
<table>
<thead><tr><th>項目</th><th>月額</th></tr></thead>
<tbody>
<tr><td>賃金（{w["最低賃金"]:,}円 × {WORK_H}時間）</td><td>{base:,}円</td></tr>
<tr><td>健康保険の会社負担（{w["健保料率"]}% の半分）</td><td>{kenpo:,}円</td></tr>
<tr><td>厚生年金の会社負担（{NENKIN}% の半分）</td><td>{nenkin:,}円</td></tr>
<tr><td><b>会社が払う額</b></td><td><b>約{total:,}円</b></td></tr>
</tbody></table>
<div class="note">標準報酬月額の等級表ではなく、賃金にそのまま料率を掛けた概算です。
等級に当てはめると数百円ずれます。介護保険料（40歳以上）・雇用保険・労災保険・賞与・
交通費・採用にかかる費用は入れていません。実際の計算は社会保険労務士にご確認ください。</div>
<p>これが、経理を人に任せる場合の下限です。<b>{pref}の最低賃金で、1人分で月{total//10000}万円前後。</b>
この金額と、外に出した場合の金額を並べて比べるのが出発点になります。
外に出す側の相場は<a href="/price/">料金の相場</a>にまとめました。</p>

<h2>{pref}で使える補助金</h2>
<p>当社が運営している<a href="{hoj}"><b>九州補助金ナビ</b></a>では、
{pref}の<b>{w["補助金_自治体数"]}市区町村から{w["補助金_件数"]:,}件</b>の独自制度を集めています
（{PREFS["_確認日"]}時点）。国のオープンデータに載らない、自治体が単独で公募しているものです。
ソフトの導入や業務の見直しが対象になる制度もあります。</p>
<p>このうち、<b>デジタル化や業務効率化に関係する制度</b>を抜き出すと次のとおりです
（上限額の大きい順）。制度名に「DX」「デジタル」「システム」「生産性向上」などが
入っているものを拾いました。</p>
IT_SLOT
<p>{pref}の中で、制度の数そのものが多い自治体は次のとおりです。</p>
MUNI_SLOT
<p>要件は制度ごとに違います。同じ市町村でも、年度によって公募が無い制度もあります。
該当するかどうかは、必ず各自治体の公式ページでご確認ください。</p>

<h2>ほかの県の数字</h2>
<p>同じ3つの数字を、九州・沖縄のほかの県ぶんも並べています。括弧の中は最低賃金です。</p>
PREFLINKS_SLOT

CTA_SLOT

<h2>出典</h2>
<ul class="src">
<li><a href="https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/roudoukijun/minimumichiran/" rel="nofollow" target="_blank">地域別最低賃金の全国一覧（厚生労働省）</a></li>
<li><a href="https://www.kyoukaikenpo.or.jp/g7/cat330/sb3130/r08/" rel="nofollow" target="_blank">令和8年度の都道府県単位保険料率（全国健康保険協会）</a></li>
<li><a href="{hoj}" rel="noopener">{pref}の補助金・助成金（九州補助金ナビ）</a></li>
</ul>
"""


def build_prefs():
    made = []
    for pref, w in PREFS["県"].items():
        n, slug = pref[:-1], w["slug"]
        url = "pref/{}/".format(slug)
        body = pref_body(pref)
        body = body.replace("INSIGHT_SLOT", pref_insight(pref))
        body = body.replace("PREFLINKS_SLOT", pref_links(exclude=pref))
        body = body.replace("IT_SLOT", pref_it_block(pref))
        body = body.replace("MUNI_SLOT", pref_muni_block(pref))
        body = body.replace("KENPO_SLOT", "")
        body = body.replace("CTA_SLOT", cta(
            "{}の自社の場合は、2分で出します".format(n),
            "8つの質問に答えると、いまのAI活用度と、どの業務をいくらで任せられるかが出ます。"
            "{}で使える補助金も一緒に表示します。登録は要りません。".format(n)))
        schema = crumbs_ld([("バックオフィスAI診断", BASE + "/"),
                            ("{}の経理代行".format(n), BASE + "/" + url)])
        made.append(write(url + "index.html", layout(
            url,
            "{}の経理代行・記帳代行｜最低賃金と社会保険から見た相場｜AVENGERZ".format(n),
            "{}の最低賃金は{:,}円（{}発効）、協会けんぽの健康保険料率は{}%です。"
            "最低賃金で1人雇うと会社はいくら払うか、外に出す場合の相場はいくらかを並べました。"
            "{}の市区町村の補助金{:,}件も案内しています。".format(
                n, w["最低賃金"], w["最低賃金_発効日"], w["健保料率"], n, w["補助金_件数"]),
            slug.upper(),
            "{}で経理を、<br>雇うか外に出すかを決める数字".format(n),
            "人を1人増やすのと、外に出すのと、どちらがいくらかかるか。"
            "{}の数字で並べました。".format(n),
            body, "{}の経理代行".format(n), schema)))
    return made




def _date(d):
    """2026-12-26 → 2026年12月26日。確認日（毎週の実行で進む）を出す。"""
    y, m, dd = d["_確認日"].split("-")
    return "{}年{}月{}日".format(y, int(m), int(dd))


def rank_of(key, pref, reverse=True):
    """8県の中での順位。reverse=True なら大きいほうが1位。"""
    xs = sorted(PREFS["県"].items(), key=lambda kv: kv[1][key], reverse=reverse)
    for i, (p, _) in enumerate(xs, 1):
        if p == pref:
            return i, len(xs)
    return 0, len(xs)


def pref_insight(pref):
    """その県の数字が8県の中でどこにいるかを、県ごとに違う文にする。

    同じ型の文章を8枚並べると、数字だけ差し替えた複製ページになる。
    実際に順位や前年比が県ごとに違うので、そこから文を組む。
    """
    w = PREFS["県"][pref]
    n = pref[:-1]
    ws = {p: v["最低賃金"] for p, v in PREFS["県"].items()}
    ks = {p: v["健保料率"] for p, v in PREFS["県"].items()}
    ds = {p: v["最低賃金_発効日ISO"] for p, v in PREFS["県"].items()}
    s = []

    # 最低賃金の位置
    wr, tot = rank_of("最低賃金", pref)
    hi = max(ws, key=ws.get); lo = min(ws, key=ws.get)
    if wr == 1:
        s.append("{}の{:,}円は、九州・沖縄8県で<b>いちばん高い</b>額です。"
                 "いちばん低い{}（{:,}円）との差は{}円で、月{}時間だと{:,}円になります。"
                 .format(n, ws[pref], lo[:-1], ws[lo], ws[pref] - ws[lo],
                         WORK_H, (ws[pref] - ws[lo]) * WORK_H))
    elif wr == tot:
        s.append("{}の{:,}円は、九州・沖縄8県で<b>いちばん低い</b>額です。"
                 "いちばん高い{}（{:,}円）との差は{}円で、月{}時間だと{:,}円の差になります。"
                 .format(n, ws[pref], hi[:-1], ws[hi], ws[hi] - ws[pref],
                         WORK_H, (ws[hi] - ws[pref]) * WORK_H))
    else:
        s.append("{}の{:,}円は8県で{}番目です。最も高い{}（{:,}円）とは{}円差、"
                 "最も低い{}（{:,}円）とは{}円差です。"
                 .format(n, ws[pref], wr, hi[:-1], ws[hi], ws[hi] - ws[pref],
                         lo[:-1], ws[lo], ws[pref] - ws[lo]))

    # 発効日の位置
    early = min(ds, key=ds.get); late = max(ds, key=ds.get)
    if ds[pref] == ds[late]:
        s.append("発効日の{}は、8県で<b>いちばん遅い</b>切り替えです。"
                 "いちばん早い{}より{}か月ほど後になります。"
                 .format(w["最低賃金_発効日"], early[:-1],
                         max(1, (int(ds[late][5:7]) - int(ds[early][5:7])))))
    elif ds[pref] == ds[early]:
        s.append("発効日の{}は、8県で<b>いちばん早い</b>切り替えです。"
                 "最も遅い{}とは{}か月ほどずれます。"
                 .format(w["最低賃金_発効日"], late[:-1],
                         max(1, (int(ds[late][5:7]) - int(ds[early][5:7])))))
    else:
        s.append("発効日は{}です。8県の中では{}（{}）から{}（{}）の間に散らばっていて、"
                 "同じ月に揃いません。"
                 .format(w["最低賃金_発効日"], early[:-1], PREFS["県"][early]["最低賃金_発効日"],
                         late[:-1], PREFS["県"][late]["最低賃金_発効日"]))

    # 健保料率の位置
    kr, _ = rank_of("健保料率", pref, reverse=False)      # 低いほうが1位
    klo = min(ks, key=ks.get); khi = max(ks, key=ks.get)
    diff = round(w["健保料率"] - w["健保料率_前年度"], 2)
    if kr == 1:
        s.append("健康保険料率{}%は、8県で<b>いちばん低い</b>料率です。"
                 "いちばん高い{}（{}%）とは{}ポイント違います。"
                 .format(w["健保料率"], khi[:-1], ks[khi],
                         round(ks[khi] - ks[klo], 2)))
    elif kr == len(ks):
        s.append("健康保険料率{}%は、8県で<b>いちばん高い</b>料率です。"
                 "いちばん低い{}（{}%）とは{}ポイント違い、"
                 "同じ給与でも会社負担が変わります。"
                 .format(w["健保料率"], klo[:-1], ks[klo], round(ks[khi] - ks[klo], 2)))
    else:
        s.append("健康保険料率{}%は8県で{}番目の低さです。"
                 "{}の{}%から{}の{}%まで開きがあります。"
                 .format(w["健保料率"], kr, klo[:-1], ks[klo], khi[:-1], ks[khi]))
    if diff < 0:
        s.append("前年度の{}%からは{}ポイント下がりましたが、"
                 "子ども・子育て支援金{}%が別に乗るため、負担が軽くなったとは限りません。"
                 .format(w["健保料率_前年度"], abs(diff),
                         PREFS["_全国共通"]["子ども・子育て支援金"]))
    elif diff == 0:
        s.append("前年度から据え置きです。8県の中では珍しく、動いていません。")
    else:
        s.append("前年度の{}%から{}ポイント上がっています。"
                 .format(w["健保料率_前年度"], diff))
    return "".join("<p>{}</p>".format(x) for x in s)


def pref_muni_block(pref):
    """その県で制度を多く載せている自治体。県ごとに中身がまったく違う。"""
    w = PREFS["県"][pref]
    rows = "".join(
        "<tr><td>{}</td><td>{}件</td></tr>".format(m, c) for m, c in w["主な自治体"])
    return ('<table><thead><tr><th>自治体</th><th>集めた制度の数</th></tr></thead>'
            '<tbody>{}</tbody></table>'.format(rows))




def man(yen):
    """6000000 → 600万円。0 は空。"""
    if not yen:
        return ""
    if yen >= 100000000:
        return "{:,.1f}億円".format(yen / 100000000).replace(".0億", "億")
    return "{:,}万円".format(int(yen / 10000))


def pref_it_block(pref):
    """その県で出ている、デジタル・業務効率化まわりの制度。

    制度の説明文は載せない。九州補助金ナビ側に書いてあるものを写すと、
    自社のサイト同士で同じ文章が並ぶことになる。ここでは制度名と自治体と
    上限額だけを並べて、詳しくはナビ側を見てもらう。
    """
    w = PREFS["県"][pref]
    rows = w.get("IT関連", [])
    if not rows:
        return ""
    tr = ""
    for r in rows:
        name = r["title"]
        if len(name) > 38:
            name = name[:37] + "…"
        link = ('<a href="https://hojokin.avengerz-japan.com/muni/{}/">{}</a>'
                .format(r["slug"], r["muni"]) if r["slug"] else r["muni"])
        tr += "<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            link, name, man(r["max"]) or "—")
    return ('<table><thead><tr><th>自治体</th><th>制度名</th><th>上限</th></tr></thead>'
            '<tbody>{}</tbody></table>'.format(tr))




def pref_links(exclude=None):
    """県別ページへのリンク。孤立したページはクロールされないので、
    読み物ページと県別ページの両方から互いに張っておく。"""
    xs = []
    for p, w in PREFS["県"].items():
        if p == exclude:
            continue
        xs.append('<a href="/pref/{}/">{}（{:,}円）</a>'.format(
            w["slug"], p[:-1], w["最低賃金"]))
    return '<p class="prefs">{}</p>'.format("".join(xs))


if __name__ == "__main__":
    build()
