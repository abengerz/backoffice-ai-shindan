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
  index.html            診断（1ファイル完結。ビルド不要）
  zeirishi/index.html   税理士事務所むけ
  CNAME
```

ビルドステップはない。HTMLを直接編集して push する。

## 入っていないもの

料金の根拠、プラン設計の経緯、料金一覧PDF、フォーム作成スクリプトは
社内資料なのでこのリポジトリに入れていない（`.gitignore` 参照）。
