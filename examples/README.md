# 示例说明

## test_map.png

测试地图，演示如何用 dict 方式画分省数据。

```bash
E:/ChatGLM2/envs/chatglm/python.exe scripts/draw_china_map.py \
  --dict '{"北京": 0.12, "上海": 0.08, "广东": 0.15, "新疆": 0.20, "内蒙古": 0.18, "西藏": 0.05, "四川": 0.10, "云南": 0.07}' \
  --title "测试地图" \
  --value-format percent \
  --output examples/test_map.png
```

## 真实数据示例

参考 `C:/Users/WIN10/Desktop/地图/map.py` 中的用法：

```bash
E:/ChatGLM2/envs/chatglm/python.exe scripts/draw_china_map.py \
  --data "C:/Users/WIN10/Desktop/地图/分省投标边界条件取值表_第二季度报告.xlsx" \
  --sheet 风电 \
  --province-col 省份 \
  --value-col IRR \
  --title "风电内部投资收益率" \
  --value-format percent \
  --output 风电收益率.png
```

## 适用场景

- 季度报告：分省投标边界条件分布、各省资源条件
- 投资地图：分省收益率、分省装机分布
- 风险地图：分省风险等级、分省政策风险
- 市场分布：分省市场规模、分省竞争格局