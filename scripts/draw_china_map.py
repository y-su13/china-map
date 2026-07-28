#!/usr/bin/env python
"""
中国分省数据地图（轻量版）——输出自包含 HTML 文件

零重依赖：只需要 pandas + openpyxl（读 Excel），不再需要 cartopy/frykit/shapely。
地图底图（SVG 路径 + 标签坐标）预计算在 data/map_template.json 中。

用法:
  python draw_china_map.py --data data.xlsx --province-col 省份 --value-col IRR \
      --title "风电内部投资收益率" --value-format percent_raw --output map.html

  python draw_china_map.py --dict '{"北京": 0.12, "上海": 0.08}' --output map.html
"""

import argparse
import json
import os
import sys
import math

try:
    import pandas as pd
except ImportError:
    print("需要安装 pandas 和 openpyxl：pip install pandas openpyxl", file=sys.stderr)
    sys.exit(1)

try:
    import matplotlib
    import matplotlib.cm
    import matplotlib.colors
    HAS_MPL = True
except ImportError:
    HAS_MPL = False

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_PATH = os.path.join(SKILL_DIR, "data", "map_template.json")
TEMPLATE_PATH_GRID = os.path.join(SKILL_DIR, "data", "map_template_grid.json")

PROVINCES = [
    "北京", "天津", "河北", "山西", "内蒙古",
    "辽宁", "吉林", "黑龙江",
    "上海", "江苏", "浙江", "安徽", "福建", "江西", "山东",
    "河南", "湖北", "湖南", "广东", "广西", "海南",
    "重庆", "四川", "贵州", "云南", "西藏",
    "陕西", "甘肃", "青海", "宁夏", "新疆",
    "台湾", "香港", "澳门",
]


def load_template(grid=False):
    path = TEMPLATE_PATH_GRID if grid else TEMPLATE_PATH
    if not os.path.exists(path):
        print(f"模板文件不存在: {path}", file=sys.stderr)
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_data(args):
    """读取数据，返回 {省名: 数值} 字典"""
    data = {}
    if args.dict:
        data = json.loads(args.dict)
    elif args.data:
        path = args.data
        if path.endswith(".csv"):
            df = pd.read_csv(path)
        else:
            df = pd.read_excel(path, sheet_name=args.sheet or 0)
        if args.province_col not in df.columns or args.value_col not in df.columns:
            print(f"列名不匹配，文件中的列: {list(df.columns)}", file=sys.stderr)
            sys.exit(1)
        for _, row in df.iterrows():
            prov = str(row[args.province_col]).strip()
            val = row[args.value_col]
            if pd.notna(val):
                data[prov] = float(val)
    else:
        print("请提供 --data 或 --dict", file=sys.stderr)
        sys.exit(1)
    return data


def format_label(val, fmt, suffix=""):
    if val is None:
        return "--"
    if fmt == "percent":
        return f"{val * 100:.1f}%{suffix}"
    elif fmt == "percent_raw":
        return f"{val:.1f}%{suffix}"
    elif fmt == "number":
        # 若值为整数（或以 .00 结尾的小数），以整数形式呈现；否则保留 1 位小数
        if val == int(val):
            return f"{int(val):,}{suffix}"
        return f"{val:,.1f}{suffix}"
    elif fmt == "number_int":
        return f"{int(round(val))}{suffix}"
    else:
        return "--"


def get_cmap(name):
    """Get a list of 256 RGB hex colors from a matplotlib colormap name."""
    if HAS_MPL:
        cmap = matplotlib.colormaps.get_cmap(name)
        return [matplotlib.colors.rgb2hex(cmap(i / 255)) for i in range(256)]
    # Fallback: basic colormaps
    fallbacks = {
        "YlGn": ["#ffffcc", "#c2e699", "#78c679", "#31a354", "#006837"],
        "Reds": ["#fff5f0", "#fcbba1", "#fb6a4a", "#de2d26", "#67000d"],
        "Blues": ["#f7fbff", "#c6dbef", "#6baed6", "#2171b5", "#08306b"],
        "RdYlGn": ["#d73027", "#fc8d59", "#fee08b", "#91cf60", "#1a9850"],
        "OrRd": ["#fff7ec", "#fdbb84", "#fc4e2a", "#bd0026", "#800026"],
    }
    colors = fallbacks.get(name, fallbacks["YlGn"])
    # Interpolate to 256 colors
    result = []
    seg_size = 256 // (len(colors) - 1)
    for i in range(len(colors) - 1):
        c1 = _hex_to_rgb(colors[i])
        c2 = _hex_to_rgb(colors[i + 1])
        for j in range(seg_size):
            t = j / seg_size
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)
            result.append(f"#{r:02x}{g:02x}{b:02x}")
    while len(result) < 256:
        result.append(result[-1])
    return result[:256]


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def val_to_color(val, vmin, vmax, cmap_colors, default="#cccccc"):
    if val is None:
        return default
    if vmax > vmin:
        t = (val - vmin) / (vmax - vmin)
        t = max(0, min(1, t))
    else:
        t = 0.5
    idx = int(t * 255)
    return cmap_colors[min(idx, 255)]


def generate_colorbar_svg(vmin, vmax, fmt, cmap_colors, x, y, w, h, title="", suffix=""):
    """生成带数字标签和标题的色带 SVG。6 档标签，标题在上方。"""
    stops = []
    for i in range(20):
        t = i / 19
        color = cmap_colors[min(int(t * 255), 255)]
        stops.append(f'<stop offset="{t*100:.0f}%" stop-color="{color}"/>')

    # 6 档标签
    n_ticks = 6
    tick_values = []
    for i in range(n_ticks):
        val = vmin + (vmax - vmin) * i / (n_ticks - 1)
        tick_values.append(format_label(val, fmt, ""))

    # 标题
    title_y = y - 12
    title_html = f'<text x="{x + w/2}" y="{title_y}" font-size="11" fill="#666" text-anchor="middle">{title}</text>' if title else ""

    # 渐变色条
    bar_svg = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#cbarGrad)" stroke="#ccc" stroke-width="0.5"/>'

    # 6 档数字标签（均匀分布在色条上）
    tick_svg = ""
    for i in range(n_ticks):
        ty = y + h - (h * i / (n_ticks - 1))  # 底部到顶部
        tick_svg += f'<text x="{x + w + 8}" y="{ty + 4}" font-size="9" fill="#555" text-anchor="start">{tick_values[i]}</text>'

    return f"""<g>
  <defs><linearGradient id="cbarGrad" x1="0" y1="1" x2="0" y2="0">{''.join(stops)}</linearGradient></defs>
  {title_html}
  {bar_svg}
  {tick_svg}
</g>"""


def build_html(template, data, args):
    main = template["main"]
    inset = template["inset"]
    cmap_colors = get_cmap(args.cmap)

    # 确定 vmin/vmax
    values = [v for v in data.values() if v is not None]
    vmin = args.vmin if args.vmin is not None else (min(values) if values else 0)
    vmax = args.vmax if args.vmax is not None else (max(values) if values else 1)

    # 构建主图 SVG
    main_parts = []

    # 省份着色
    for prov, info in main["provinces"].items():
        color = val_to_color(data.get(prov), vmin, vmax, cmap_colors)
        for d in info["paths"]:
            main_parts.append(f'<path d="{d}" fill="{color}" stroke="#888" stroke-width="0.3"/>')

    # 国界线
    for d in main["border"]:
        main_parts.append(f'<path d="{d}" fill="none" stroke="#333" stroke-width="0.5"/>')

    # 九段线（作为 polygon 描边）
    for d in main["nine_line"]:
        main_parts.append(f'<path d="{d}" fill="none" stroke="#333" stroke-width="0.4" stroke-dasharray="3,2"/>')

    # 标签
    for prov, info in main["provinces"].items():
        label = prov
        if args.value_format != "none":
            label += " " + format_label(data.get(prov), args.value_format, args.label_suffix)
        main_parts.append(
            f'<text x="{info["lx"]}" y="{info["ly"]}" font-size="9" text-anchor="middle" fill="#333" '
            f'style="paint-order:stroke;stroke:#fff;stroke-width:2px;stroke-linejoin:round">{label}</text>'
        )

    # 色带
    c = main
    cbar_title = args.colorbar_title or args.title
    colorbar_svg = generate_colorbar_svg(vmin, vmax, args.value_format, cmap_colors,
                                          c["colorbar_x"], c["colorbar_y"],
                                          c["colorbar_w"], c["colorbar_h"],
                                          title=cbar_title, suffix=args.label_suffix)

    main_parts.append(colorbar_svg)

    # 构建副图 SVG
    inset_parts = []
    for prov, info in inset["provinces"].items():
        color = val_to_color(data.get(prov), vmin, vmax, cmap_colors)
        for d in info["paths"]:
            inset_parts.append(f'<path d="{d}" fill="{color}" stroke="#888" stroke-width="0.3"/>')

    for d in inset["border"]:
        inset_parts.append(f'<path d="{d}" fill="none" stroke="#333" stroke-width="0.5"/>')

    for d in inset["nine_line"]:
        inset_parts.append(f'<path d="{d}" fill="none" stroke="#333" stroke-width="0.4" stroke-dasharray="3,2"/>')

    # 组装 HTML
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{args.title}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: "Microsoft YaHei", "SimHei", sans-serif; background: #f5f5f5; display: flex; justify-content: center; padding: 20px; }}
.map-container {{ background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
.map-wrapper {{ position: relative; width: {main['width']}px; height: {main['height']}px; overflow: hidden; }}
.inset-wrapper {{ position: absolute; bottom: 0; right: 0; background: white; }}
svg {{ display: block; }}
</style>
</head>
<body>
<div class="map-container">
  <div class="map-wrapper">
    <svg width="{main['width']}" height="{main['height']}" viewBox="0 0 {main['width']} {main['height']}" xmlns="http://www.w3.org/2000/svg" style="overflow:hidden">
      <rect width="{main['width']}" height="{main['height']}" fill="white"/>
      <rect x="0" y="0" width="{main['width']}" height="{main['height']}" fill="none" stroke="#ccc" stroke-width="1"/>
      {chr(10) + '      '.join(main_parts)}
    </svg>
    <div class="inset-wrapper">
      <svg width="{inset['width']}" height="{inset['height']}" viewBox="0 0 {inset['width']} {inset['height']}" xmlns="http://www.w3.org/2000/svg">
        <rect x="0" y="0" width="{inset['width']}" height="{inset['height']}" fill="white"/>
        <rect x="1" y="1" width="{inset['width'] - 2}" height="{inset['height'] - 2}" fill="none" stroke="#ccc" stroke-width="1"/>
        {chr(10) + '        '.join(inset_parts)}
      </svg>
    </div>
  </div>
</div>
</body>
</html>"""
    return html


def main():
    parser = argparse.ArgumentParser(description="中国分省数据地图（轻量版）")
    parser.add_argument("--data", help="数据文件路径 (.xlsx/.xls/.csv)")
    parser.add_argument("--sheet", help="Excel 工作表名")
    parser.add_argument("--province-col", default="省份", help="省名列名（默认：省份）")
    parser.add_argument("--value-col", default="value", help="数值列名（默认：value）")
    parser.add_argument("--dict", help="JSON 字典字符串，如 '{\"北京\": 0.12}'")
    parser.add_argument("--title", default="分省数据地图", help="HTML 标题")
    parser.add_argument("--output", default="china_map.html", help="输出文件名")
    parser.add_argument("--cmap", default="YlGn", help="matplotlib colormap 名称")
    parser.add_argument("--vmin", type=float, default=None, help="色带最小值")
    parser.add_argument("--vmax", type=float, default=None, help="色带最大值")
    parser.add_argument("--value-format", default="percent",
                        choices=["percent", "percent_raw", "number", "number_int", "none"])
    parser.add_argument("--label-suffix", default="", help="数值标签后缀")
    parser.add_argument("--colorbar-title", default="", help="色带标题（如：火电装机容量（万千瓦））")
    parser.add_argument("--grid", action="store_true", help="电网模式：冀北/河北南网/蒙东/蒙西替换河北/内蒙古")

    args = parser.parse_args()

    data = load_data(args)
    template = load_template(grid=args.grid)
    html = build_html(template, data, args)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Done: {args.output}")


if __name__ == "__main__":
    main()
