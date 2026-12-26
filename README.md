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

`data/prefs.json` に、最低賃金・協会けんぽの料率・補助金の数が入っている。
取得日と出典も同じファイルに書いてある。**手で直さず、元のデータから取り直すこと。**

| 数字 | 変わる時期 | 取得元 |
|---|---|---|
| 最低賃金 | 毎年10〜12月（県ごとに発効日が違う） | 厚労省「地域別最低賃金全国一覧」のPDF |
| 協会けんぽの料率 | 毎年3月分（4月納付分）から | 協会けんぽの都道府県単位保険料率 |
| 補助金の件数 | 巡回のたび | kyushu-hojokin の `data/municipal.json` |

最低賃金と料率は `minamikyushu-navi/fetch.py` が同じ出典を叩いている。
あちらは宮崎・鹿児島の2県ぶんだけなので、8県ぶん取るときは厚労省のPDFから拾う。

数字が古いまま公開されているのがいちばんまずい。ページには取得日を出してある。
