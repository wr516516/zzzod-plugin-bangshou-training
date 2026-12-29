# 开发与调试指南（免手动截图）

给后续开发/加功能的自己看：**不要让用户截图或手动点游戏**，全部通过一条龙后端自测。

## 为什么之前费劲

| 坑 | 结论 |
|---|---|
| 自己写脚本点游戏没反应 | 游戏与一条龙是 High 完整性，普通权限进程被 UIPI 拦截，无法注入输入 |
| 用 GUI 自动化切屏截图 | 抢焦点、干扰用户、还点不到；放弃 |
| 让用户截图报坐标 | 慢且易错；后端 `/game/capture` + `/game/analyze` 直接给同权限截图与带坐标 OCR |

## 标准闭环（每轮 5 步）

1. **起后端**（管理员终端，`app` 目录）
   ```bash
   PYTHONPATH=src PYTHONUNBUFFERED=1 ./.venv/Scripts/python.exe -m zzz_od.backend.entry.server
   # 日志：app/.debug/zzz_od_mcp/main_server.log
   ```
2. **看现场**：`python scripts/zzzdev.py analyze out.png`
   - 输出 `screens`（画面识别）、每个 OCR 文本的 `rect` 与 `center`；
   - 详情弹窗/小徽标全屏 OCR 可能漏，用 `ctx.ocr_service.get_ocr_result_list(img, rect=Rect(...), crop_first=True)` 裁剪识别（注意 BGR→RGB）。
3. **标定**：坐标一律 1920×1080 基准；新按钮写进 `screen.py` 的 Rect/坐标常量，点击用 OCR 中心 + 常量兜底。
4. **改代码 → 同步 → 生效**：`cp -r bangshou_training .../app/plugins/.dev/`；**重启后端**（或 GUI 插件管理页「刷新」）才会加载新代码。
5. **实跑验证**：`python scripts/zzzdev.py run bangshou_training` → 轮询 `status` 到 `success/fail`；看日志 `app.py` 打印的 OCR 列表与 `app/.debug/images/` 失败截图。

## 避坑清单

- **禁用模糊匹配定位按钮**：`str_utils.find_by_lcs('每日速通','今日未速通')` 相似度 0.8 会点错徽标。改用精确子串 `_find_text_center_exact`。
- **按钮与状态徽标相邻时**：给按钮单独裁剪区域（如 `RUSH_BTN_RECT`），徽标区域单独判断。
- **每次点击都可能出新弹窗**：点「每日速通」→「每日速通详情」弹窗 → 再点弹窗内「每日速通」→「获得」确认 → 按钮变「已领取全部速通奖励」。按状态逐分支处理，别假设一步到位。
- **成功判定用页面稳定文案**，不要靠 `sleep` 猜：如「暂无收益」「今日已速通:1/1」「已领取全部速通奖励」。
- **改完不生效**先怀疑进程没重载，而不是逻辑错。
- **返回兜底**：子系统返回节点若依赖 `screen_info` 画面匹配，补一个固定「返回」坐标点击兜底。
- **日志位置**：后端 `.debug/zzz_od_mcp/main_server.log`；GUI `app/.log/log.txt`；调试截图 `app/.debug/images/`。
- **不要重复起后端**：端口 23001 已占用时新进程会退出，先 `zzzdev.py status`。

## 后端 API 速查

| 接口 | 用途 |
|---|---|
| `GET /health` | `ready:true` 才可用 |
| `GET /game/status` | 当前/最近运行状态（`state`/`current_node`/`failed_node`） |
| `GET /game/capture` | PNG 截图（1920×1080） |
| `GET /game/analyze` | `screens` + `ocr_texts[{text,x,y,width,height}]` |
| `POST /game/run/standalone?app_id=<id>&block=false` | 触发插件运行 |
| `POST /game/stop` | 停止当前运行 |

均可由 `scripts/zzzdev.py` 一行调用。

## 发布流程

1. 递增 `plugin.json` 的 `version` 与 `versionCode`；同步 `.dev` 版本。
2. `ruff check` → `git commit` → `git tag vX.Y.Z`。
3. `git push origin main --tags`；`gh release create vX.Y.Z --notes ...`。
4. 仓库：`https://github.com/wr516516/zzzod-plugin-bangshou-training`。
