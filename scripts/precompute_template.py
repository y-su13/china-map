#!/usr/bin/env python
"""
预计算地图模板 → data/map_template.json 或 map_template_grid.json

普通模式：34省级行政区
电网模式(--grid)：冀北/河北南网/蒙东/蒙西 替代 河北/内蒙古，共36区
"""

import cartopy.crs as ccrs
import cartopy.io.shapereader as shpreader
import frykit.shp as fshp
import json, os, re, sys, argparse

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHP_DIR = os.path.join(SKILL_DIR, "data", "shp_province")
SHP_GRID_DIR = os.path.join(SKILL_DIR, "data", "shp_grid")

MAP_CRS = ccrs.LambertConformal(central_longitude=105, standard_parallels=(25, 47))
DATA_CRS = ccrs.PlateCarree()

PROVINCES = [
    "北京", "天津", "河北", "山西", "内蒙古", "辽宁", "吉林", "黑龙江",
    "上海", "江苏", "浙江", "安徽", "福建", "江西", "山东",
    "河南", "湖北", "湖南", "广东", "广西", "海南",
    "重庆", "四川", "贵州", "云南", "西藏",
    "陕西", "甘肃", "青海", "宁夏", "新疆", "台湾", "香港", "澳门",
]

# 电网模式：替换河北、内蒙古为4个电网区域
GRID_REPLACE = {"河北": ["冀北", "河北南网"], "内蒙古": ["蒙东", "蒙西"]}

CENTERS = {
    "上海": (121.89223, 31.106415), "云南": (101.933768, 24.3872),
    "内蒙古": (110.0, 40.9), "北京": (116.418527, 40.315184),
    "台湾": (120.832263, 23.497482), "吉林": (126.412687, 43.253417),
    "四川": (102.569368, 30.180223), "天津": (117.329315, 39.248711),
    "宁夏": (105.905643, 37.115777), "安徽": (117.166612, 31.587146),
    "山东": (117.629277, 36.300293), "山西": (112.224808, 37.513721),
    "广东": (114.402603, 23.826021), "广西": (108.871127, 23.692968),
    "新疆": (85.010216, 41.052177), "江苏": (120.023303, 32.409753),
    "江西": (115.634598, 28.020519), "河北": (115.376727, 38.346006),
    "河南": (113.446175, 33.877511), "浙江": (119.874553, 29.015361),
    "海南": (109.658557, 19.08291), "湖北": (112.609558, 31.071318),
    "湖南": (111.490271, 28.135522), "澳门": (113.968552, 21.796618),
    "甘肃": (96.436442, 40.250582), "福建": (118.146301, 26.416611),
    "西藏": (88.486094, 31.05562), "贵州": (107.160613, 26.822791),
    "辽宁": (123.305347, 41.091726), "重庆": (107.089674, 29.540419),
    "陕西": (108.139704, 33.669901), "青海": (97.390276, 35.908835),
    "香港": (114.492422, 22.642822), "黑龙江": (128.484558, 47.068825),
}


def polygon_to_proj_paths(projected):
    results = []
    if projected.geom_type == "Polygon":
        results.append(_poly_d(projected))
    elif projected.geom_type == "MultiPolygon":
        for p in projected.geoms:
            results.append(_poly_d(p))
    return results


def _poly_d(poly):
    parts = []
    pts = list(poly.exterior.coords)
    parts.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z")
    for hole in poly.interiors:
        pts = list(hole.coords)
        parts.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z")
    return " ".join(parts)


def nine_to_proj_paths(projected):
    results = []
    if projected.geom_type == "MultiPolygon":
        for poly in projected.geoms:
            pts = list(poly.exterior.coords)
            results.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z")
    return results


def line_to_proj_paths(projected):
    results = []
    if projected.geom_type == "LineString":
        pts = list(projected.coords)
        if len(pts) >= 2:
            results.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts))
    elif projected.geom_type == "MultiLineString":
        for line in projected.geoms:
            pts = list(line.coords)
            if len(pts) >= 2:
                results.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts))
    return results


def proj_to_svg(paths, xform):
    min_x, min_y, dx, dy, svg_w, svg_h = xform
    out = []
    for d in paths:
        def repl(m):
            px, py = float(m.group(1)), float(m.group(2))
            return f"{(px-min_x)/dx*svg_w:.2f},{(svg_h-(py-min_y)/dy*svg_h):.2f}"
        out.append(re.sub(r"([0-9.e+\-]+),([0-9.e+\-]+)", repl, d))
    return out


def compute_bounds(all_geoms, bou_proj):
    """Compute and pad bounds, return (xform, svg_w, svg_h, south_y)."""
    min_x = min_y = float("inf")
    max_x = max_y = float("-inf")
    for geom in all_geoms.values():
        b = geom.bounds
        min_x = min(min_x, b[0]); min_y = min(min_y, b[1])
        max_x = max(max_x, b[2]); max_y = max(max_y, b[3])
    b = bou_proj.bounds
    min_x = min(min_x, b[0]); max_x = max(max_x, b[2]); max_y = max(max_y, b[3])
    south_y = MAP_CRS.transform_point(110, 17, DATA_CRS)[1]
    min_y = max(min(b[1], min_y), south_y)
    dx_before = max_x - min_x
    min_x -= 100000; max_x += 450000; max_y += 100000
    scale = 800 / dx_before
    dx = max_x - min_x; dy = max_y - min_y
    svg_w = int(dx * scale + 0.5)
    svg_h = int(dy * scale + 0.5)
    xform = (min_x, min_y, dx, dy, svg_w, svg_h)
    return xform, svg_w, svg_h, south_y


def build(grid=False):
    # ---- 1. 确定省份列表 ----
    if grid:
        province_list = [p for p in PROVINCES if p not in GRID_REPLACE]
        grid_regions = [r for v in GRID_REPLACE.values() for r in v]
        province_list += grid_regions
        centers_grid = dict(CENTERS)
        for k in GRID_REPLACE:
            if k in centers_grid:
                del centers_grid[k]
        # 占位坐标（用户后续提供）
        centers_grid["冀北"] = (115.8, 41.3)
        centers_grid["河北南网"] = (115.4, 38.1)
        centers_grid["蒙东"] = (120.4, 44.0)
        centers_grid["蒙西"] = (108.5, 40.0)
    else:
        province_list = PROVINCES
        centers_grid = CENTERS

    # ---- 2. 加载几何 ----
    all_geoms = {}
    for name in province_list:
        if grid and name in GRID_REPLACE:
            continue
        if grid and name in grid_regions:
            shp = os.path.join(SHP_GRID_DIR, name + ".shp")
        else:
            shp = os.path.join(SHP_DIR, name + ".shp")
        if not os.path.exists(shp):
            continue
        reader = shpreader.Reader(shp)
        geoms = list(reader.geometries())
        if geoms:
            all_geoms[name] = MAP_CRS.project_geometry(geoms[0], DATA_CRS)

    # ---- 3. 国界线 & 九段线 ----
    bou_reader = shpreader.Reader(os.path.join(SHP_DIR, "bou2_4l.shp"))
    bou_proj = MAP_CRS.project_geometry(list(bou_reader.geometries())[0], DATA_CRS)
    nine_proj = MAP_CRS.project_geometry(fshp.get_nine_line(), DATA_CRS)

    # ---- 4. 计算主图范围 ----
    xform, svg_w, svg_h, south_y = compute_bounds(all_geoms, bou_proj)
    print(f"Main SVG: {svg_w}x{svg_h}")

    def to_svg_xy(lon, lat):
        x, y = MAP_CRS.transform_point(lon, lat, DATA_CRS)
        min_x, min_y, dx, dy, _, _ = xform
        return ((x - min_x) / dx * svg_w), svg_h - (y - min_y) / dy * svg_h

    # ---- 5. 主图省份 ----
    main_provinces = {}
    for name in province_list:
        if name not in all_geoms:
            continue
        paths = polygon_to_proj_paths(all_geoms[name])
        svg_paths = proj_to_svg(paths, xform)
        if name in centers_grid:
            sx, sy = to_svg_xy(centers_grid[name][0], centers_grid[name][1])
        else:
            sx, sy = 0, 0
        main_provinces[name] = {"paths": svg_paths, "lx": round(sx, 1), "ly": round(sy, 1)}

    # ---- 6. 九段线 & 国界线 ----
    nine_svg = proj_to_svg(nine_to_proj_paths(nine_proj), xform)
    border_svg = proj_to_svg(line_to_proj_paths(bou_proj), xform)

    print(f"Main: {len(main_provinces)} regions, {len(nine_svg)} nine-dash, {len(border_svg)} border")

    # ---- 7. 副图 ----
    inset_w = 125
    corners = [MAP_CRS.transform_point(lon, lat, DATA_CRS) for lon, lat in [(106,2),(106,21),(118,2),(118,21)]]
    ixs, iys = [c[0] for c in corners], [c[1] for c in corners]
    imin_x, imax_x = min(ixs), max(ixs); imin_y, imax_y = min(iys), max(iys)
    idx = imax_x - imin_x; idy = imax_y - imin_y
    inset_h = 164
    ixform = (imin_x, imin_y, idx, idy, inset_w, inset_h)

    inset_provinces = {}
    for prov in ["广东", "广西", "海南"]:
        if prov in all_geoms:
            paths = polygon_to_proj_paths(all_geoms[prov])
            inset_provinces[prov] = {"paths": proj_to_svg(paths, ixform)}

    inset_nine = proj_to_svg(nine_to_proj_paths(nine_proj), ixform)
    inset_border = proj_to_svg(line_to_proj_paths(bou_proj), ixform)

    print(f"Inset: {inset_w}x{inset_h}, {len(inset_provinces)} provinces")

    # ---- 8. 输出 ----
    template = {
        "main": {
            "width": svg_w, "height": svg_h,
            "provinces": main_provinces,
            "nine_line": nine_svg,
            "border": border_svg,
            "colorbar_x": 120, "colorbar_y": 520, "colorbar_w": 20, "colorbar_h": 105,
        },
        "inset": {
            "width": inset_w, "height": inset_h,
            "provinces": inset_provinces,
            "nine_line": inset_nine,
            "border": inset_border,
        },
    }

    out_path = os.path.join(SKILL_DIR, "data", "map_template_grid.json" if grid else "map_template.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(template, f, ensure_ascii=False)

    size_kb = os.path.getsize(out_path) / 1024
    print(f"Done: {out_path} ({size_kb:.0f} KB)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--grid", action="store_true", help="电网模式：冀北/河北南网/蒙东/蒙西替换河北/内蒙古")
    args = p.parse_args()
    build(grid=args.grid)
