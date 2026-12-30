# 光文的写法 · Format

版本 1，2026.12.29。照这一页，谁都能自己写一个读的、写的。

*Version 1. Everything needed to write your own encoder or decoder.*

## 第一条 · The first rule

> 最少得有一亮一暗。
> 全是亮的，念不出字。全是暗的，也念不出字。
> 就是太极。

*At least one light and one dark. All light spells nothing; all dark spells nothing.*

这一条在 Unicode 里也成立：十六画全亮是 FFFF，标准里永远不给任何字；全暗是 0000，是个空的控制符。凡是能念的字，都有亮有暗。

*It holds in Unicode as well: FFFF is permanently a noncharacter, and 0000 is the null control code. Every character you can read has both.*

## 一个字 · One character

| | |
|---|---|
| 编码 Encoding | UTF-16，一圈一个码元，十六位，高位在前。表情和生僻字占两圈。<br>One UTF-16 code unit per ring, 16 bits, most significant first. Characters outside the BMP take two rings. |
| 阳 1 | 亮。连着的几画连成一道弧。 Light; neighbouring 1s join into one arc. |
| 阴 0 | 暗，只留一颗小点。 Dark, with a faint dot. |
| 方向 Direction | 顺时针 Clockwise |
| 起笔 Start | 白点。最外一圈在正上方，往里每一圈晚 1/16 圈。<br>A white dot. The outermost ring starts at twelve o'clock; each ring inward starts 1/16 turn later. |

第 `i` 圈（从外往里，从 0 数）第 `k` 画的中间，在从正上方起顺时针 `(i + k + 0.5) / 16` 圈的地方。

*The middle of stroke `k` on ring `i` (from the outside, counting from 0) lies `(i + k + 0.5) / 16` of a turn clockwise from the top.*

## 一朵 · One disc

画布 2000 × 2000，圆心 (1000, 1000)。`n` 圈，1 到 36。

*Canvas 2000 × 2000, centre (1000, 1000), `n` rings from 1 to 36.*

```
step  = 0                        n = 1
        min(95, 742.5 / (n - 1)) n > 1

inner = 123.5 + (9 - n) * 22     n < 9
        866 - step * (n - 1)     n >= 9

radius(i) = inner + step * (n - 1 - i)
```

图里不另写圈数。读的时候从 1 试到 36，白点全都对得上的那个最大的 `n` 就是。

*The ring count is not stored. Try every `n`; the largest one whose white dots are all in place is the answer.*

## 长信 · Long text

超过三十六圈，就再开一朵，从上往下接成一长条。图的高是宽的整数倍。

*Beyond 36 rings, further discs are stacked top to bottom. The height is a whole multiple of the width.*

## 不带字的 · Decoration

颜色、当中的太极、外圈的先天八卦、那根细线、星尘，都只是画，读的时候不看。

*Colour, the taiji, the eight trigrams, the thin thread and the dust carry no data.*

## 它不能做的 · Limits

- 没有纠错。压缩、缩小不怕；裁了边或多带一截的，只要最外一圈完整，读法会自己找圆心。歪着拍、对着屏幕拍不行。 No error correction. Compression and scaling are fine. Cropped or padded screenshots work as long as the outermost ring is complete: the reader finds the centre by itself. Rotation and photos of a screen are not supported.
- 不是加密。 Not encryption.
