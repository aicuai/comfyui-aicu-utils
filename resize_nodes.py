"""Resize nodes for ComfyUI.

`ResizeShortestTo` scales an image so that its **shorter side** becomes a given
number of pixels, preserving aspect ratio.

Why this node exists
--------------------
The SG26 book workflows used `ResizeShortestToNode` from ComfyUI-LogicUtils for
exactly this, and nothing else from that package. LogicUtils 1.7.2 pinned numpy back
to 1.26.4, which added about 109 seconds to Colab startup and produced 18 dependency
conflicts. Paying that for one resize is a bad trade, and the upstream repository
declares no license, so it cannot be forked and maintained downstream either.

This is a clean-room reimplementation: it depends only on torch, which ComfyUI
already requires.
"""

import torch
import torch.nn.functional as F

# ComfyUI が「lanczos」を出す UI と揃える。torch には lanczos が無いので、
# 見た目が近い bicubic + antialias を割り当てる（下の _resize を参照）。
_METHODS = ["lanczos", "bicubic", "bilinear", "area", "nearest-exact"]


def _resize(img_bchw, h, w, method):
    """(B, C, H, W) を (B, C, h, w) にする。

    ⚠️ **縮小には antialias が要る。** 付けないと高周波が折り返して、
    細い線やテキストがギザつく。LANCZOS を選ぶ利用者が期待しているのは
    まさにこの滑らかさなので、既定で有効にする。
    """
    if method == "nearest-exact":
        return F.interpolate(img_bchw, size=(h, w), mode="nearest-exact")
    if method == "area":
        return F.interpolate(img_bchw, size=(h, w), mode="area")
    # torch に lanczos は無い。bicubic + antialias が最も近い
    mode = "bicubic" if method in ("lanczos", "bicubic") else "bilinear"
    out = F.interpolate(img_bchw, size=(h, w), mode=mode,
                        align_corners=False, antialias=True)
    # bicubic は範囲外へオーバーシュートする。0..1 に戻さないと後段で白飛びする
    return out.clamp(0.0, 1.0)


class ResizeShortestTo:
    """短辺を指定 px にして、縦横比を保ったまま拡大・縮小する。"""

    CATEGORY = "AICU/image"
    FUNCTION = "resize"
    RETURN_TYPES = ("IMAGE", "INT", "INT")
    RETURN_NAMES = ("image", "width", "height")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "size": ("INT", {"default": 640, "min": 1, "max": 16384, "step": 1}),
                "method": (_METHODS, {"default": "lanczos"}),
            },
            "optional": {
                # 8 の倍数に丸める。多くの VAE が 8 で割り切れる解像度を要求するため、
                # ここで揃えておくと後段の「Sizes must be divisible by 8」を避けられる。
                "round_to_multiple_of": ("INT", {"default": 1, "min": 1, "max": 64, "step": 1}),
            },
        }

    def resize(self, image, size, method, round_to_multiple_of=1):
        # ComfyUI の IMAGE は (B, H, W, C) の float32 0..1
        b, h, w, c = image.shape
        if h == 0 or w == 0:
            raise ValueError(f"入力画像の辺が 0 です: {h}x{w}")

        scale = size / min(h, w)
        nh, nw = max(1, round(h * scale)), max(1, round(w * scale))

        # 丸めは**短辺が指定値を下回らない**方向に寄せる。切り捨てると
        # 「640 と指定したのに 632」になり、後段の想定を崩す
        m = max(1, int(round_to_multiple_of))
        if m > 1:
            nh = max(m, ((nh + m - 1) // m) * m)
            nw = max(m, ((nw + m - 1) // m) * m)

        if (nh, nw) == (h, w):
            return (image, w, h)

        x = image.movedim(-1, 1)               # (B, C, H, W)
        x = _resize(x, nh, nw, method)
        out = x.movedim(1, -1).contiguous()    # (B, H, W, C)
        return (out, nw, nh)


NODE_CLASS_MAPPINGS = {"ResizeShortestTo": ResizeShortestTo}
NODE_DISPLAY_NAME_MAPPINGS = {"ResizeShortestTo": "Resize Shortest Side To 📐"}
