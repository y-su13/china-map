---
name: china-map
version: 2.4.0
description: >-
  中国分省数据地图（choropleth）绘制工具。当用户需要把分省数据可视化到中国地图上、
  按省份着色显示数值大小时使用。触发词包括："画地图""分省地图""中国地图着色"
  "省级数据可视化""各省数据分布""地图配色""choropleth""分省着色"
  "投资地图""收益率地图""各省XX分布图"。输出自包含HTML文件（内嵌SVG），
  浏览器双击即开。支持 Excel/CSV/直接传字典三种数据输入。
  轻量架构：只需 pip install pandas openpyxl，无需 cartopy/frykit/shapely。
---

# china-map · 中国分省数据地图

## 核心定位

把分省数据画到中国地图上——每个省份按数值大小着色，输出**自包含 HTML 文件**（内嵌 SVG），浏览器双击即开。

## 依赖

```
pip install pandas openpyxl
```

不再需要 cartopy / frykit / shapely。地图底图（SVG 路径 + 标签坐标）已预计算并固化在 `data/map_template.json`（1.5 MB）。

**不需要 matplotlib** 也能运行——脚本内置了 5 套基础 colormap 的 RGB 插值回退。安装 matplotlib 则解锁全部 colormap。

## 何时触发

用户说以下任何一种时触发：
- "画个地图""分省地图""中国地图着色"
- "各省 XX 分布图""省级数据可视化"
- "投资收益率地图""把数据画到地图上"
- "choropleth""分省着色"

---

## 标准交互流程（严格按顺序执行）

用户提供数据文件后，按以下六个步骤逐项确认，**每一步必须等到用户明确回复后才能进入下一步，不允许跳过或合并步骤**。

### 第一步 · 解析数据 & 确认绘制列

1. 读取用户提供的数据文件（.xlsx / .xls / .csv）
2. 列出文件中所有数值列，让用户选择绘制哪一列
3. **省名校验**：逐一比对数据中的省名是否与标准列表匹配。常见不匹配情况：
   - "广西省" → 应改为 "广西"
   - "内蒙" → 应改为 "内蒙古"
   - "新疆维吾尔自治区" → 应改为 "新疆"
   - 等等
4. 列出**所有不匹配的省名 + 建议修正方案**，请用户确认
5. 输出一个 Markdown 表格，包含：省份、原始值、修正后的值，让用户最终确认

省名标准列表：北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广西 海南 重庆 四川 贵州 云南 西藏 陕西 甘肃 青海 宁夏 新疆 台湾 香港 澳门

**电网模式**（`--grid`）：以省级电网为单位，用 `冀北` + `河北南网` 替换 `河北`，`蒙东` + `蒙西` 替换 `内蒙古`，其余省不变，共 36 区。数据中省份名需相应调整。

### 第二步 · 判断数据类型

请用户确认数据是**分类数据**还是**连续数据**：

**分类数据**（每个省归入一个类别）：
- 示例：能源类型（风电/光伏/水电/火电）、风险等级（高/中/低）
- 流程：推荐分类配色方案 → 用户确认或自定义 → **直接跳到第五步绘图**
- 如果用户给出了明确的 RGB 值（如"高风险 #E74C3C, 中风险 #F39C12"），直接用用户的方案

**连续数据**（每个省一个数值，颜色随数值渐变）：
- 示例：IRR、装机容量、GDP增速
- 进入第三步

### 第三步 · 评估参数（仅连续数据）

根据数据特征，逐项给出推荐并请用户确认：

| 评估项 | 说明 |
|---|---|
| **vmin / vmax** | 推荐色带的最小值和最大值。通常取数据范围的 ±10% 兜底，或取整到合适的边界 |
| **数值单位** | 数据过大时推荐合适单位（如"万千瓦"→"亿千瓦"、"元"→"万元"），给用户一个 `--label-suffix` 建议 |
| **小数位数** | 小数过多时推荐保留位数（如 4 位→2 位） |
| **百分比** | 数据含"率"字或比值类数据，推荐 `--value-format percent` 或 `percent_raw` |
| **等差 vs 等比** | 数据分布均匀→等差配色（10, 20, 30, 40）；数据跨越多个数量级→等比配色（1, 10, 100, 1000）。图例标签设 4-6 个 |

### 第四步 · 推荐配色方案（仅连续数据）

根据数据含义推荐 colormap + vmin/vmax：

| 场景 | --cmap | 效果 |
|---|---|---|
| 收益率/正向指标 | YlGn | 浅黄→深绿，越高越绿 |
| 风险/负向指标 | Reds | 浅粉→深红，越高越红 |
| 高低对比 | RdYlGn | 红→黄→绿 |
| 对比中性 | coolwarm | 蓝→白→红 |
| 蓝调 | Blues | 浅蓝→深蓝 |
| 热力图 | OrRd | 橙→红 |

用户可接受推荐，或自行指定 `--cmap` / `--vmin` / `--vmax`。完整 colormap 见 [matplotlib colormaps](https://matplotlib.org/stable/users/explain/colors/colormaps.html)。

### 第五步 · 绘图

所有参数确认后，执行绘图命令：

```bash
python scripts/draw_china_map.py \
  --data 数据文件.xlsx \
  --province-col 省份 \
  --value-col 用户确认的列 \
  --title "标题" \
  --colorbar-title "火电装机容量（万千瓦）" \
  --cmap YlGn \
  --vmin 6.5 --vmax 11.5 \
  --value-format percent_raw \
  --output 输出文件名.html
```

输出自包含 HTML 文件，浏览器双击即开。

### 第六步 · 导出 PNG（仅用户明确要求时执行）

不自动导出——用户说"导出PNG""导出图片"时才执行。

**参数标准**：500 DPI，仅画布区域（无白边）。

**步骤**：

1. 生成无 padding 的精简 HTML（`*{margin:0;padding:0}`，`body{background:white}`，去掉 map-container 外层）
2. Chrome headless 截图：
```bash
chrome --headless=new --disable-gpu --no-sandbox \
  --window-size=<W>,<H> \
  --force-device-scale-factor=5.21 \
  --screenshot=<output.png> <file://.../clean.html>
```
3. Python PIL 写入 500 DPI 元数据：
```python
from PIL import Image
img = Image.open('output.png')
img.save('output.png', dpi=(500, 500))
```
4. 删除临时精简 HTML

**参考输出**：891×704 SVG → 4642×3668 px PNG，~1 MB，9.3×7.3 英寸 @500 DPI。

### 第七步 · 意外分支

绘图完成后，用户可能提出以下调整：

| 允许调整 | 不允许调整 |
|---|---|
| 标签字号（font-size） | 主图四至范围（坐标系已冻结） |
| 配色方案（cmap/vmin/vmax） | 副图范围和大小（125x164 已冻结） |
| 数值格式（percent/number） | 省份标签中心坐标（已冻结） |
| 色带标题（--colorbar-title） | 主图/副图边框位置与样式 |

**缺失省份**：数据中没有的省，默认显示 `--`，配色为灰色（#ccc 或 colormap 最低色）。

---

## 前置条件

**任何 Python 3**（需要 pandas + openpyxl）：
```bash
pip install pandas openpyxl
```

如需完整 colormap 支持，加装 matplotlib：
```bash
pip install matplotlib
```

**Shapefile**：已随 skill 打包在 `data/shp/`，但**用户无需关心**——所有 SVG 路径已预计算为 `data/map_template.json`（1.5 MB，一次性生成，无需重算）。

**GitHub**：[y-su13/china-map](https://github.com/y-su13/china-map) ——在线获取最新版脚本和文档。

## 输出格式

- 主地图：Lambert Conformal 投影，34 省级行政区按数据着色，无标题，约 891×704
- 默认坐标系：四至由省份几何 ±1° 自动确定，南界固定海南岛主岛以南 1°，东侧留白容纳副图
- 南海副地图：右下角 125×164，与主图边框右下角对齐，范围 21°N/2°N/106°E/118°E
- 九段线（虚线）+ 国界线（实线），主图副图统一 `#ccc` 边框
- 省名+数值标注：白描边文字，位置冻结在 CENTER_POINTS
- 色带图例：上方显示数据名称（`--colorbar-title`），右侧 6 档数字标签，位于地图左下

### 电网模式（`--grid`）

使用 `--grid` 参数切换到省级电网单位地图。坐标系、SVG 尺寸、副图完全一致，区别仅为：
- `河北` → `冀北` + `河北南网`
- `内蒙古` → `蒙东` + `蒙西`
- 其余省份不变，共 36 区
- 标签坐标待后续冻结

## 省名标注位置

所有 34 个省级行政区的标签坐标已冻结在 `CENTER_POINTS` 字典中——基于 pole of inaccessibility 算法计算并人工微调。字号、配色、数值变化均不影响标签位置。

## 文件结构

```
china-map/
├── SKILL.md
├── scripts/
│   ├── draw_china_map.py           # 主脚本（轻量版：pandas + openpyxl）
│   └── precompute_template.py      # 预计算脚本（一次性：cartopy + frykit）
├── data/
│   ├── shp_province/               # 省级 shapefile（34区）
│   ├── shp_grid/                   # 电网 shapefile（冀北/河北南网/蒙东/蒙西）
│   ├── map_template.json           # 预计算省级模板（1.5 MB，891×704+副图125×164）
│   └── map_template_grid.json      # 预计算电网模板（1.5 MB，同尺寸36区）
└── examples/
    └── test_map.html
```

## 架构说明

**v2.0 轻量架构**：地图底图（34 省 SVG 路径 + 九段线 + 国界线 + 标签坐标）由 `precompute_template.py` 一次性预计算到 `map_template.json`。用户绘图时只需 `draw_china_map.py`（pandas + openpyxl），不再依赖 cartopy/frykit/shapely 等重包。将整个 `china-map/` 目录复制给他人即可使用。

## 注意事项

1. **任何 Python 3** 均可，只需 `pip install pandas openpyxl`；matplotlib 可选（解锁全部 colormap）
2. **省名要匹配**：数据里的省名必须和标准列表一致
3. **value-format**：小数（如 0.12→12%）用 `percent`；已是百分比数字（如 12→12%）用 `percent_raw`
4. **colorbar-title**：不指定时自动用 `--title` 作为色带标题，推荐显式设置（如"火电装机容量（万千瓦）"）
5. **地图合规**：已包含九段线、国界线、钓鱼岛、赤尾屿等要素
6. **主图/副图已冻结**：坐标系、标签位置、副图尺寸（125×164）、边框样式均不可调，仅配色和字号由用户自定义
7. **审图号**：底图行政区划边界数据来源于国家地理信息公共服务平台（天地图官网 cloudcenter.tianditu.gov.cn/administrativeDivision），审图号为 **GS(2024)0650号**（数据发布于2024年）。输出图件用于正式出版/报审时，须在图面标注审图号（并确认天地图官网当前标注未变更）；内部项目初筛使用无需标注
