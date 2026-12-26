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
import datetime, io, os, re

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
        body = body.replace("CTA_SLOT", cta(p["cta"][0], p["cta"][1]))
        schema = crumbs_ld([("バックオフィスAI診断", BASE + "/"),
                            (p["crumb"], BASE + "/" + p["url"])])
        made.append(write(p["path"], layout(
            p["url"], p["title"], p["desc"], p["eyebrow"],
            p["h1"], p["lede"], body, p["crumb"], schema)))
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
    urls = [("", "1.0"), ("zeirishi/", "0.8")] + [(p["url"], "0.7") for p in PAGES]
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


if __name__ == "__main__":
    build()
