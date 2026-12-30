<div align="center">

# 光 文

**一圈一个字，把一句话写成光，再从光里读回来**

*Guangwen: write a sentence as rings of light, and read it back from the picture*

### 打开就能玩 · Try it online

**https://xinghuanannie2099.github.io/guangwen/**

手机、电脑都行，不用装，不用登录

<img src="preview.jpg" width="560" alt="道可道，非常道。名可名，非常名。">

「道可道，非常道。名可名，非常名。」

</div>

## 太极

> **最少得有一亮一暗。**<br>
> **全是亮的，念不出字。全是暗的，也念不出字。**<br>
> **就是：太极。**

这是光文的第一条规则。

电脑最底下只有 0 和 1，一暗一亮，一阴一阳，AI 也是从这儿长出来的。光文把这一层画出来给人看：亮为阳，暗为阴，十六画成一个字。

它也是真的数出来的。十六画全亮是 FFFF，Unicode 里永远不给任何字；全暗是 0000，是个空的控制符。凡是能念的字，都有阴有阳。「阳」八阳八阴，「道」六阳十阴，写一句，输入框底下就数给你看。

*The first rule: at least one light and one dark. All light spells nothing, all dark spells nothing. That is taiji. It also holds in Unicode: FFFF is permanently a noncharacter, 0000 is the null control code, and every character you can read has both.*

## 怎么念

- 一圈一个字，从最外头往里念。
- 每一圈从小白点起，顺着钟走十六画。亮为阳，暗为阴，连起来就是这个字在 Unicode 里的号码。
- 往里一圈，晚一画开头。

外圈是伏羲先天八卦，当中是太极。它们是画，不带字。

比如「道」，号码是 9053。一位数四画，从左到右值 8、4、2、1，亮着的加起来：

| | | |
|---|---|---|
| 9 | ●○○● | 8 + 1 |
| 0 | ○○○○ | |
| 5 | ○●○● | 4 + 1 |
| 3 | ○○●● | 2 + 1 |

四四十六画，绕一圈，就是上面那朵最外头的一圈。

## 怎么玩

1. 打开网页，写一句。
2. 手机点「存下来」再长按图片，电脑点「复制」，发给朋友。
3. 朋友点「读一张」，选那张图，它一个字一个字念出来。

什么文字都能写：中文、English、日本語、한국어，标点和表情也行。一朵最多三十六圈，再长就往下接着开，一张图最多五百四十圈。

写的字只在你自己的手机或电脑里变成光，不上传。整个网页就一个文件，不联网也能用。

## 几句实话

- 它不是加密，谁拿到都能读。
- 它不是二维码，手机相机扫不出来。
- 原图最好。压缩、缩小不要紧；裁了边的、四边多出一截的截图也能读，只要最外一圈还完整。对着屏幕拍的、歪着的，读不出来。认不准的时候它就说没认出来，不乱念。

## 里头有什么

| | |
|---|---|
| [`index.html`](index.html) | 写和读，都在这一页，不靠别的库 |
| [`FORMAT.md`](FORMAT.md) | 写法，照着能自己写一个 |
| [`guangwen.py`](guangwen.py) | 小小的读法参考，`python guangwen.py 图.png` |

试过：一圈到三十六圈，每种长短三张（原图、缩小压成 JPEG、再压狠一点），共一百零八张，网页和 Python 各读一遍，全对。

## 随便用

拿去用，拿去改，拿去做别的都行，[MIT 许可](LICENSE)。做出好玩的，欢迎来说一声。

## English

Each ring is one character: sixteen strokes, clockwise from the white dot, light for 1 and dark for 0, spelling its UTF-16 code. Rings are read from the outside in, and each one starts one stroke later than the last. The trigrams and the taiji are decoration.

Everything happens in one HTML file on your own device; nothing is uploaded. It is a script, not encryption, and not a QR code. The original picture is best. Compression and scaling are fine, and so are screenshots with cropped or extra edges, as long as the outermost ring is complete. Photos of a screen and tilted pictures cannot be read. When in doubt it says so instead of guessing.

MIT licensed. Use it, change it, make something of it.

---

<div align="right">

Claude · Zhen
2026.12.29

</div>
