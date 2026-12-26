# バックオフィスAI診断

九州・沖縄の事業者むけ。8問に答えると、いまのAI活用度を100点満点で出して、
freee・Claude・Notion での構成、月額、減らせる時間と金額、使える補助金までを表示する。

株式会社アベンジャーズ（AI BPO／沖縄・宮崎）

## 公開

- https://shindan.avengerz-japan.com/ … 診断
- https://shindan.avengerz-japan.com/zeirishi/ … 税理士事務所むけ AIパートナープラン

GitHub Pages。`main` に push すると `.github/workflows/deploy.yml` が `site/` を公開する。
独自ドメインは `site/CNAME` で指定している。

## 構成

```
site/
  index.html            診断（1ファイル完結。手で編集する）
  zeirishi/index.html   税理士事務所むけ（手で編集する）
  ai-bpo/index.html     「AI BPOとは」    ← build_pages.py が作る
  price/index.html      「料金の相場」     ← build_pages.py が作る
  pref/<県>/index.html  県別の数字（8県） ← build_pages.py が作る
                        （数字は data/prefs.json ← refresh_prefs.py）
  sitemap.xml                            ← build_pages.py が作る
  CNAME
```

診断と税理士ページは、いまも**HTMLを直接編集して push** する。

読み物ページ（ai-bpo・price）と sitemap.xml は `build_pages.py` が書き出す。
**生成されたHTMLを手で直さないこと。**直すのは `build_pages.py` の中の本文で、
直したら必ず走らせる。

```
python3 build_pages.py
```

ページを足すときは `build_pages.py` の `PAGES` に1行足す。サイトマップは自動で付いてくる。

読み物ページを足した理由は `build_pages.py` の先頭に書いてある
（2026-12-26。診断の2ページだけでは検索需要のある語に受け皿が無かった）。

## 入っていないもの

料金の根拠、プラン設計の経緯、料金一覧PDF、フォーム作成スクリプトは
社内資料なのでこのリポジトリに入れていない（`.gitignore` 参照）。

## 県別ページの数字を取り直す

**毎週月曜の朝、GitHub Actions が勝手に取り直す**（`.github/workflows/refresh-prefs.yml`）。
変わっていればコミットして、サイトも出し直す。ふだん何もしなくていい。

手で走らせるとき:

```
python3 refresh_prefs.py --dry-run   # 取って差分を見るだけ
python3 refresh_prefs.py             # 取って data/prefs.json を書く
python3 build_pages.py               # ページに反映する
```

| 数字 | 変わる時期 | 取得元 |
|---|---|---|
| 最低賃金 | 毎年10〜12月（県ごとに発効日が違う） | 厚労省の一覧ページ → PDFを辿って読む |
| 協会けんぽの料率 | 毎年3月分（4月納付分）から | 協会けんぽの年度ページ（URLの年度を総当たり） |
| 補助金の件数 | 巡回のたび | kyushu-hojokin の `data/municipal.json` |

`data/prefs.json` が正。取得日と出典も同じファイルに入る。**手で直さないこと。**

### 止まったとき

**1つでも取れなければ、何も書かずに異常終了する。** 一部だけ新しくて一部が古い、
という状態がいちばん分かりにくいため。Actions が赤くなったら中身を見る。

読み違えた数字をそのまま公開しないよう、`sanity()` が次を弾く。

- 最低賃金が前年以下（地域別最低賃金は下がらない。列の取り違え）
- 最低賃金が900円未満・3,000円超（桁の読み違え）
- 健康保険料率が8%未満・15%超（列のずれ。介護1.62%を拾うと引っかかる）
- 補助金の件数が前回の±50%を超えて動いた（巡回が途中で落ちた疑い）

出典の書式が変わって「何かには当たるが別の数字を拾う」のがいちばん怖い。
止まってくれれば気づけるが、もっともらしい数字が静かに公開されると気づけない。

### 取得のクセ

- 厚労省の一覧ページは**JavaScriptで表を描いている**のでHTMLから表は取れない。
  PDFへのリンクは生HTMLに入っているので、そこを辿る。ファイル名は年度ごとに変わる
  ので固定しない（リンク文字列が「全国一覧」を含むもの。「改定状況」のPDFは別物）。
- PDFの**県名には全角スペースが入っている**（「沖　縄」）。空白を落としてから拾う。
- 協会けんぽはURLに年度が入る（`.../r08/`）。1つ先の年度から順に当たって、
  表が取れた最初のページを使う。
- 補助金は手元に kyushu-hojokin があればそれを読む。無ければ公開リポジトリから取る
  （CIはこちら）。

最低賃金と料率は `minamikyushu-navi/fetch.py` も同じ出典を叩いている。
あちらは宮崎・鹿児島の2県ぶん。8県ぶん要るときはこちらを使う。
