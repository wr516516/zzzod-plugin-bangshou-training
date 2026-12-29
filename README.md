# zzzod-plugin-bangshou-training

绝区零一条龙插件：自动领取「集训收益」+ 高压测试「每日速通」。

## 功能

- 从大世界打开「快捷手册 → 目标」，检查「集训效率」卡片是否显示「集训收益已满」。
- 收益已满：点卡片底部「前往」，进入「邦手」等级页，点「领取收益」，点奖励弹窗底部「确认」（无 ESC 返回，只能点确认），再回到目标页。
- 收益未满：默认跳过（配置项 `claim_only_when_full`，默认 `true`），避免把没攒满的收益提前领走。
- 高压测试：目标页右卡显示「今日未速通」或「今日已速通 0/1」时，点卡片「前往」，进入高压测试页后 OCR 定位并点击「每日速通」，点弹窗「确认」，完成后返回大世界；已速通（1/1）则跳过。可用 `auto_high_pressure_rush` 关闭。
- 默认加入一条龙每日任务（`DEFAULT_GROUP = True`），按游戏日记录完成状态；每天只需执行一次。

## 目录

```
bangshou_training/
├── plugin.json
├── const.py                  # APP_ID / APP_NAME / DEFAULT_GROUP / NEED_NOTIFY
├── config.py                 # 配置：claim_only_when_full / auto_high_pressure_rush
├── factory.py                # 插件工厂
├── app.py                    # 流程节点
├── screen.py                 # 1920x1080 坐标/关键词/等待时间标定值
└── screen_info/
    └── bangshou_training_level.yml   # 插件自带画面「邦手等级」
```

## 本地开发版安装

复制 `bangshou_training/` 到一条龙运行目录的 `plugins/.dev/bangshou_training/`，刷新应用列表即可加载（开发版插件目录名必须等于 `APP_ID`）。

## 风险声明

- automation：模拟鼠标点击游戏界面
- ocr：本地 OCR 识别界面文字

## 开发与调试

见 [docs/DEV_GUIDE.md](docs/DEV_GUIDE.md)，调试脚本 `scripts/zzzdev.py`（后端截图 / OCR / 触发运行，无需手动截图）。
