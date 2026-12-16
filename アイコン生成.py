#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""site/ に置くファビコンと OGP 画像を作り直す。

この site/ はビルドが無く静的HTMLを直接置いているので、画像もここで一度
作って commit する。中身を変えたら、このスクリプトを回して差し替えること。

  python3 アイコン生成.py

作るもの
  site/favicon.ico            16/32/48 を束ねたもの
  site/icon-192.png           Android ホーム画面・PWA
  site/icon-512.png           同上
  site/apple-touch-icon.png   iOS ホーム画面（180px・透過不可）
  site/assets/og.png          1200x630。X・LINE・Slack の共有カード（診断トップ）
  site/assets/og-zeirishi.png 同上（税理士事務所むけページ）

絵柄の決めごと
  地は #23272F の角丸タイル。補助金ナビ（kyushu-hojokin/build.py の
  build_icons）と同じ地・同じ配色で、兄弟サイトだと分かるようにする。
  ただし積み木の向きを変えてある。補助金ナビは横に3本（並ぶ＝一覧）、
  こちらは縦に3本の上り棒（測る＝スコア）。16pxでも潰れないよう、
  要素は3つまで、線は使わない。
"""
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "site")

INK = "#23272F"      # 地
AI = "#30A8B0"       # 主色（--ai）
SKY = "#8ED6DA"      # 明るい方（--sky）
WHITE = "#FFFFFF"

FONTS = ["/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
         "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
         "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
         "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc"]


def _font_path():
    for f in FONTS:
        if os.path.exists(f):
            return f
    return None


def build_icons():
    from PIL import Image, ImageDraw
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    u = S / 32.0                               # 32分割の座標系
    def box(x, y, w, h, fill, r=2.2):
        dr.rounded_rectangle([x * u, y * u, (x + w) * u, (y + h) * u],
                             radius=r * u, fill=fill)
    box(0, 0, 32, 32, INK, r=7.0)              # 角丸タイル
    # 上り3本。足を揃えて高さだけ変える＝「測って上がる」。
    # 16pxでいちばん低い棒が点に潰れないよう、幅7・最低11は確保する。
    box(5.0, 16.0, 7.0, 11.0, AI)
    box(12.5, 10.5, 7.0, 16.5, SKY)
    box(20.0, 6.0, 7.0, 21.0, WHITE)
    os.makedirs(OUT, exist_ok=True)
    for n in (192, 512):
        img.resize((n, n), Image.LANCZOS).save(
            os.path.join(OUT, "icon-%d.png" % n), "PNG", optimize=True)
    # Apple は透過を黒く塗るので、地の色で敷いてから保存する
    at = Image.new("RGB", (S, S), INK)
    at.paste(img, (0, 0), img)
    at.resize((180, 180), Image.LANCZOS).save(
        os.path.join(OUT, "apple-touch-icon.png"), "PNG", optimize=True)
    img.save(os.path.join(OUT, "favicon.ico"), "ICO",
             sizes=[(16, 16), (32, 32), (48, 48)])
    print("favicon written (ico 16/32/48, png 192/512, apple 180)")


def _og_base():
    """2枚に共通の地。地色・グラデーション・左の罫まで。"""
    from PIL import Image, ImageDraw
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), INK)
    dr = ImageDraw.Draw(img)
    for i in range(H):                         # 上から下への淡いグラデーション
        t = i / H
        dr.line([(0, i), (W, i)],
                fill=(int(27 + 14 * t), int(34 + 30 * t), int(42 + 46 * t)))
    dr.rectangle([70, 96, 76, 534], fill=SKY)  # 左の罫
    return img, dr


def build_og_zeirishi():
    """税理士事務所むけページ用。診断の絵柄を貼ると中身と食い違うので別に作る。"""
    from PIL import ImageFont
    img, dr = _og_base()
    # 右側は2段構えの図。内側＝先生の事務所、外側＝そこから広げる顧問先。
    # 重ねると意味が読めないので入れ子にする（内→外の順で読ませる）。
    dr.rounded_rectangle([745, 165, 1125, 490], radius=20, outline=SKY, width=3)
    dr.rounded_rectangle([800, 250, 1070, 400], radius=16, fill=AI)
    fp = _font_path()
    if fp:
        f1 = ImageFont.truetype(fp, 54)
        f2 = ImageFont.truetype(fp, 29)
        f3 = ImageFont.truetype(fp, 24)
        f4 = ImageFont.truetype(fp, 21)
        f5 = ImageFont.truetype(fp, 20)
        dr.text((112, 128), "AIパートナープラン", font=f1, fill=WHITE)
        dr.text((114, 206), "FOR TAX ACCOUNTANTS", font=f4, fill=SKY)
        dr.text((112, 280), "まず先生の事務所に入れて、", font=f2, fill="#F2F4F5")
        dr.text((112, 324), "慣れたら顧問先に広げる2段構え", font=f2, fill="#F2F4F5")
        dr.text((112, 418), "顧問先との契約は先生のまま", font=f3, fill=SKY)
        dr.text((112, 464), "税理士事務所むけ｜九州・沖縄｜AVENGERZ", font=f4, fill="#9AA3AC")
        dr.text((860, 310), "先生の事務所", font=f5, fill=INK)
        dr.text((788, 196), "そのあと顧問先へ", font=f5, fill=SKY)
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    img.save(os.path.join(OUT, "assets", "og-zeirishi.png"), "PNG", optimize=True)
    print("og-zeirishi.png written (1200x630)")


def build_og():
    from PIL import ImageFont
    img, dr = _og_base()

    # 右側に上り棒。ファビコンと同じ絵柄を大きくしたもの。
    # 罫を先に引いてから棒を載せる。順番を逆にすると罫が棒の上を横切る。
    bx, by, bw, gap = 760, 470, 72, 34
    for y in (by, by - 110, by - 190, by - 280):
        dr.line([(735, y), (1120, y)], fill=(255, 255, 255), width=1)
    for i, (h, c) in enumerate([(110, AI), (190, SKY), (280, WHITE)]):
        x = bx + i * (bw + gap)
        dr.rounded_rectangle([x, by - h, x + bw, by], radius=14, fill=c)

    fp = _font_path()
    if not fp:
        print("[warn] 日本語フォントが見つからないため OGP は図版のみ")
    else:
        f1 = ImageFont.truetype(fp, 60)
        f2 = ImageFont.truetype(fp, 29)
        f3 = ImageFont.truetype(fp, 24)
        f4 = ImageFont.truetype(fp, 21)
        dr.text((112, 128), "バックオフィスAI診断", font=f1, fill=WHITE)
        dr.text((114, 212), "BACKOFFICE AI CHECK", font=f4, fill=SKY)
        dr.text((112, 286), "いまのAI活用度が", font=f2, fill="#F2F4F5")
        dr.text((112, 330), "100点満点のスコアで分かる", font=f2, fill="#F2F4F5")
        dr.text((112, 424), "8問2分・登録不要", font=f3, fill=SKY)
        dr.text((112, 470), "九州・沖縄の事業者向け｜AVENGERZ", font=f4, fill="#9AA3AC")
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    img.save(os.path.join(OUT, "assets", "og.png"), "PNG", optimize=True)
    print("og.png written (1200x630)")


if __name__ == "__main__":
    try:
        from PIL import Image  # noqa: F401
    except Exception:
        raise SystemExit("Pillow が要ります:  python3 -m pip install Pillow")
    build_icons()
    build_og()
    build_og_zeirishi()
