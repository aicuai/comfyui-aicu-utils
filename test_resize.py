#!/usr/bin/env python3
"""ResizeShortestTo が「短辺を指定 px にする」を本当に守るかを確かめる。

    python3 test_resize.py

⚠️ 通ることだけでなく、**落ちるべきものが落ちる**ことも見る。
"""
import sys
import torch
from resize_nodes import ResizeShortestTo

n = ResizeShortestTo()
fails = []


def ck(name, got, want):
    if got != want:
        fails.append(f"{name}: got={got} want={want}")
        print(f"  ✗ {name}  got={got} want={want}")
    else:
        print(f"  ✓ {name}")


def img(h, w):
    return torch.rand(1, h, w, 3)


print("── 短辺が指定値になるか ──")
for (h, w), size in [((1024, 768), 640), ((768, 1024), 640), ((512, 512), 640),
                     ((300, 900), 640), ((1080, 1920), 480)]:
    out, ow, oh = n.resize(img(h, w), size, "lanczos")
    ck(f"{h}x{w} → 短辺{size}", min(oh, ow), size)
    # 縦横比が保たれているか（丸め誤差 1px まで許容）
    want_long = round(max(h, w) * size / min(h, w))
    ck(f"  長辺 ≈ {want_long}", abs(max(oh, ow) - want_long) <= 1, True)
    ck("  返り値の shape が一致", tuple(out.shape[1:3]), (oh, ow))

print("── 出力の型と範囲 ──")
out, _, _ = n.resize(img(1024, 768), 640, "lanczos")
ck("dtype が float32", out.dtype, torch.float32)
ck("0..1 に収まる", bool((out.min() >= 0.0) and (out.max() <= 1.0)), True)
ck("チャンネル数が 3", out.shape[-1], 3)

print("── 8の倍数への丸め ──")
out, ow, oh = n.resize(img(1000, 1500), 640, "lanczos", round_to_multiple_of=8)
ck("幅が8の倍数", ow % 8, 0)
ck("高さが8の倍数", oh % 8, 0)
# ⚠️ 短辺は指定値を**下回らない**こと。切り捨てると 640 指定で 632 が出る
ck("短辺が指定値を下回らない", min(ow, oh) >= 640, True)

print("── 何もしなくてよい場合 ──")
src = img(640, 640)
out, ow, oh = n.resize(src, 640, "lanczos")
ck("同一サイズなら素通し", bool(torch.equal(out, src)), True)

print("── 補間方法をすべて通す ──")
for m in ["lanczos", "bicubic", "bilinear", "area", "nearest-exact"]:
    try:
        o, w2, h2 = n.resize(img(800, 600), 320, m)
        ck(f"{m} が動く", min(w2, h2), 320)
    except Exception as e:
        fails.append(f"{m}: {e}")
        print(f"  ✗ {m} で例外: {e}")

print("── 落ちるべきものが落ちるか ──")
try:
    n.resize(torch.rand(1, 0, 100, 3), 640, "lanczos")
    fails.append("辺が0の画像で例外が出なかった")
    print("  ✗ 辺が0の画像で素通りした")
except ValueError:
    print("  ✓ 辺が0の画像で ValueError")

print("── バッチ ──")
out, _, _ = n.resize(torch.rand(4, 900, 600, 3), 300, "lanczos")
ck("バッチ4が保たれる", out.shape[0], 4)

print()
if fails:
    print(f"❌ {len(fails)} 件失敗")
    for f in fails:
        print("   " + f)
    sys.exit(1)
print("✅ すべて通過")
