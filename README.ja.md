# ComfyUI AICU Utils 📐

[AICU](https://aicu.jp) の ComfyLTS と書籍で使う、小さくて依存の無いユーティリティノード集です。

**torch 以外に依存がありません**（torch は ComfyUI が既に要求します）。numpy や pillow の
版を固定しないので、他のノードの依存を巻き戻しません。

## ノード

### Resize Shortest Side To 📐 (`ResizeShortestTo`)

**短辺**が指定 px になるように、縦横比を保ったまま拡大・縮小します。

| 入力 | |
|---|---|
| `image` | IMAGE |
| `size` | 短辺の目標 px（既定 640） |
| `method` | `lanczos` / `bicubic` / `bilinear` / `area` / `nearest-exact` |
| `round_to_multiple_of` | 任意。両辺を N の倍数に切り上げる（VAE 向けには 8） |

返り値は `(image, width, height)`。

知っておくと良い点が2つあります。

- **縮小時はアンチエイリアスを掛けています。** 掛けないと高周波が折り返して、細い線や
  文字がギザつきます。LANCZOS を選ぶ人が避けたいのはまさにそれです。torch に lanczos
  カーネルは無いので、`lanczos` は最も近い bicubic + antialias に割り当てています。
  bicubic はオーバーシュートするため 0..1 に clamp します
- **`round_to_multiple_of` は切り上げます。** 切り捨てると 640 指定が 632 になり、
  後段の想定を黙って壊します

## なぜ作ったか

SG26 の書籍ワークフローは ComfyUI-LogicUtils の `ResizeShortestToNode` を使っていました。
**そのパッケージから使っていたのは、それ1つだけ**です。

LogicUtils 1.7.2 は numpy を 1.26.4 へ巻き戻します。Colab では**起動が約109秒延び、
依存衝突が18件**出ていました（2026-08-26 実測。該当工程 108.8秒 → 0.2秒）。
リサイズ1つのために払う代償としては大きすぎます。

fork も選べませんでした。上流リポジトリは**ライセンスを宣言していない**ため、改変版を
再配布する許諾がありません。そこで、上流のコードに触れずに書き起こしました。

## ライセンス

Apache License 2.0 — [LICENSE](LICENSE) を参照。

Copyright 2026 AICU Japan K.K.
