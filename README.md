# 微尺 MicroRuler

一张标尺、一张光栅。微尺分别校正两张显微照片的倾角，把像素换算成微米，并在图上标出用于计算的每个周期。所有计算在本机完成。

[**下载 Windows x64 便携版**](https://github.com/xiaowangmiao/MicroRuler/releases/latest)　·　[使用指南](GUIDE.txt)　·　[隐私说明](PRIVACY.md)　·　[反馈问题](https://github.com/xiaowangmiao/MicroRuler/issues)

![微尺主界面。左侧显示倾斜的透射光栅、取样区域和灰度剖面，右侧显示 1.2060 μm 的光栅常数](gallery/desktop.jpg)

## 先测一组示例

1. 完整解压便携包，保留 `_internal` 和 `samples`，双击 `MicroRuler.exe`。支持 64 位 Windows 10 2004 及以上版本和 Windows 11，需要 [Edge WebView2 运行时](https://developer.microsoft.com/microsoft-edge/webview2/)。
2. 启动时显示透射明场。点「刻度尺」，确认每格 10 μm。切回「光栅」，点「校正图」观察倾斜的条纹如何变直。
3. 放大后检查白点，每个重复周期应对应一个点。也可选「两点测距」，在同一类刻线的相同位置点两次，填入间隔数。从第 1 条到第 11 条，填 10。
4. 选「导出本组」保存数据表、灰度剖面、相位点和校正图。切换样例前请先导出想保留的调整。

## 显微图像实例

| 反射明场 | 反射暗场 | 反射 DIC | 透射明场 |
| :---: | :---: | :---: | :---: |
| ![反射明场光栅](gallery/G1.jpg) | ![反射暗场光栅](gallery/G2.jpg) | ![反射 DIC 光栅](gallery/G3.jpg) | ![透射明场光栅](gallery/G4.jpg) |
| 3.3334 μm | 3.3440 μm | 3.3370 μm | 1.2060 μm |

| 反射明场标尺 | 反射暗场标尺 | 透射明场标尺 |
| :---: | :---: | :---: |
| ![反射明场标尺](gallery/R1.jpg) | ![反射暗场标尺](gallery/R2.jpg) | ![透射明场标尺](gallery/R3.jpg) |
| 182.649 px/格 | 182.336 px/格 | 182.690 px/格 |

以上为预览图。便携版和商店包附带 7 张 3296 × 2472 的无损 TIFF。反射 DIC 示例沿用同倍率反射明场标尺，使用自己的照片时优先采用同条件拍摄的标尺。

## 用自己的照片

在「刻度尺」和「光栅」下分别选择「更换图像」。两张照片应有相同的物镜倍率、相机和采样设置。支持 TIFF、PNG、JPEG 和 BMP，多帧 TIFF 读取首帧。可单独设置两张照片的法线方向，用滚轮缩放，框选中央清晰区域，避开斑点和刻线末端。

设标尺每格实际长度为 L，像素间距为 P，光栅的像素周期为 p。比例系数 k = L/P，光栅常数 d = kp。若 d 以 μm 为单位，线密度为 1000/d 线/mm。手动测量取两点连线在刻线法线上的投影。

以透射明场为例，标尺法线约为 2.563°，光栅法线约为 15.097°。分别校正后得到 10 ÷ 182.690 × 22.032 ≈ 1.2060 μm。

## 如何复核

- 「软件自测」用 8 组合成条纹核对已知角度与间距。1.0 版测试的最大周期相对误差约 0.00187%，最大角度误差约 0.00234°。
- 「整组复算」对 7 张配套照片分别进行横向频谱和空间自相关复核。两种方法与主算法的最大周期差异分别为 0.0844% 和 0.0963%。这些数值仅描述这组输入的结果。
- 暗场下同一刻线的两侧可能同时发亮。请核对是否出现倍频。条纹弯曲、存在明显透视变形或照片被单独缩放时，应重新取样或拍摄。工具面向教育和实验观察，不用于医学诊断或法定计量。

## 从源码运行

Windows x64，Python 3.11。仓库自带编译过的界面。若要加载配套示例，将发行包中的 `samples` 文件夹复制到仓库根目录。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\scope.py
.\.venv\Scripts\python.exe src\check.py
.\build.ps1 -Python .\.venv\Scripts\python.exe
~~~

修改界面时，在 `src/ui` 中执行 `pnpm install --frozen-lockfile`、`pnpm exec tailwindcss -i style.css -o output.css --minify`、`node build.cjs`。桌面端由 pywebview 承载，界面组件基于 [Liquid Glass](https://github.com/bilalgursen/liquid-glass)。详见[第三方许可](THIRD-PARTY-NOTICES.txt)。

**English** · MicroRuler is an offline Windows application for microscope calibration and grating measurements. It corrects the orientation of each image independently, projects manual point measurements onto the grating normal, and exports calibrated results. The interface is in Simplified Chinese.
