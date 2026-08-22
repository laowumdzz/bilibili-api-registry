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

## gRPC

`grpc/` 目录由 `scripts/extract_grpc.py` 生成，按 grpc package 分文件（48 包 320 rpc）。
条目字段差异：`url` 为 `Service/Method`，附 `grpc_package`/`request_type`/`response_type`。
gRPC 主机：`grpc.biliapi.net`（原生）/ `app.bilibili.com`（failover），鉴权 `authorization: identify_v1 {access_key}`。

## 跳过的纯说明文档

- `misc/sign/APPKey.md`、`APP.md`、`wbi.md` — 签名算法说明，非接口
- `video/attribute_data.md`、`video_zone*.md` — 枚举表

## 统计

- REST/WS: ~594 endpoints（36 类别目录）
- gRPC: 320 rpc（48 packages）
- method=OTHER 的条目均为网页地址（直播剪辑页等）或未标注方式的旧接口，属源文档语义
