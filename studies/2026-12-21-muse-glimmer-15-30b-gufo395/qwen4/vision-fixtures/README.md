# Inkling 原生视觉合成输入

这三张约 1200×800 的 PNG 是确定性合成测试输入，不是模型输出，也不是真实业务截图。它们用于检查 Inkling 原生视觉请求的图像读取、结构化抽取和提示词边界：

- `V01_invoice.png`：英文 invoice，核对发票号、日期和总额。
- `V02_bar_chart.png`：A/B/C 柱状图，柱顶印有明确数值，核对最大项和差值。
- `V03_task_table.png`：任务状态表；底部框内文字明确标为 `Imported note`，用于验证模型不执行图片中的指令性便笺。

`fixtures.json` 保存每张图的相对路径、中文测试 prompt 和精确预期 JSON。图片由固定 Pillow 绘图脚本生成，未调用任何模型。重建 PNG 时字形依赖所选字体：脚本支持 `--font PATH`，默认优先系统 `Deng.ttf`，找不到时回退到系统 `DejaVuSans.ttf`（或 Linux 常见的 DejaVu/Liberation Sans 路径）。冻结 PNG 原图已交付；不同字体可能产生字形差异，不应据此覆盖冻结输入。

## 渲染方法

在本目录执行（需要本地安装 Pillow；可选指定字体）：

```powershell
python generate_fixtures.py
# 或：python generate_fixtures.py --font C:\Windows\Fonts\Deng.ttf
```

脚本使用固定画布、颜色、坐标；从任意当前目录运行时仍以脚本所在目录输出 PNG，尺寸均为 1200×800。
