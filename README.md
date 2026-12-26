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
