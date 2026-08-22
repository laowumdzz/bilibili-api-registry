# bilibili-api-collect JSON 注册表

从 [/opt/bilibili-api-collect](../bilibili-api-collect) 文档批量抽取的 API 注册表（独立产物，与 bili-api-workbench 无关）。

## 结构

- `schema.json` — 条目 schema 定义
- `<category>/<subtopic>.json` — 按类别/子主题分文件，与源 repo `docs/` 结构对应
- `scripts/extract.py` — 抽取器
- `scripts/run_category.sh <category>` — 批量跑一个类别
- `scripts/validate.py ['glob']` — 校验 + 统计

## 条目字段

见 `schema.json`。要点：

- `method`: GET/POST/.../WS/GRPC/OTHER
- `endpoint_type`: rest | grpc | websocket
- `doc_source`: 源文档路径 + 标题锚点，可回溯
- `params[]`: name/type/required/description[/note/default]；嵌套最多拍平两级；类型映射到 str/num/bool/array/object/unknown
- 文档缺失必要性时默认 `required: false`
- 纯枚举/说明型文档（如 video_zone 分区表）不产出端点，属正常

## 已知边界

- 同一 `##` 节内多个 URL 会分流出多条同名条目（新旧接口并存场景）
- `##`（动作组）与 `###`（端点变体）同级平铺
- gRPC / WebSocket 尚未全量覆盖（grpc_api 目录单独处理）

## 纯枚举文档（跳过，不产出 JSON）

- `video/attribute_data.md` — attribute 位标志枚举
- `video/video_zone.md` / `video_zone_v2.md` — 分区枚举
