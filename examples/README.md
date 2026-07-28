# 示例说明

## 连续数据示例：GDP 分布

```bash
python scripts/draw_china_map.py \
  --data 各省GDP.xlsx \
  --province-col 省份 \
  --value-col GDP \
  --title "各省GDP" \
  --colorbar-title "GDP（万亿元）" \
  --cmap Blues \
  --value-format number \
  --output 各省GDP.html
```

## 分类数据示例：五大战区

手动配色 + JSON 模板方式生成，参考 `examples/military_theaters.html`。

核心逻辑：为每个战区指定离散颜色，直接操作 `map_template.json` 写入 SVG。

## 适用场景

- 财务/投资：分省 IRR、成本、收入分布
- 能源/电力：装机容量、发电量、利用小时数
- 宏观经济：GDP、人口、财政收支
- 市场分析：市场规模、渗透率、增速
- 分类统计：战区划分、电网区域、能源类型

## PNG 导出

```bash
# Chrome headless 截图，500 DPI，仅画布区域
chrome --headless=new --disable-gpu --no-sandbox \
  --window-size=891,704 \
  --force-device-scale-factor=5.21 \
  --screenshot=output.png file:///path/to/clean.html
python -c "from PIL import Image; img=Image.open('output.png'); img.save('output.png', dpi=(500,500))"
```
