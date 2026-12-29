"""集训收益领取 + 高压测试每日速通的实机标定值（1920x1080 基准）。

坐标来源：
- 快捷手册-目标页：实机 2560x1440 截图按 1920x1080 等比缩放后标定
  「目标」TAB → 研究历程 → 左卡「集训效率」、右卡「高压测试」
- 邦手等级页：实机截图标定
  标题「邦手」等级、左侧「集训效率」、右侧奖励栏「前往获取 / 集训收益已满 / 领取收益」
- 领取弹窗：实机截图标定，标题「获得」+ 道具「天才的完美特调」+ 底部「确认」按钮（文字中心约 979,727）
"""

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect

# ─── 画面名称 ─────────────────────────────────────────────────
SCREEN_NAME_LEVEL: str = '邦手等级'
SCREEN_NAME_COMPENDIUM_TARGET: str = '快捷手册-目标'

# ─── 快捷手册-目标：集训效率卡片 ──────────────────────────────
# 卡片整体范围（用于识别「集训收益已满」徽标）
TARGET_CARD_RECT: Rect = Rect(497, 483, 905, 930)
# 卡片底部「前往」按钮范围（避免点到顶部「运算中枢修复计划」或右侧两卡的「前往」）
TARGET_GO_BTN_RECT: Rect = Rect(520, 845, 830, 910)
TARGET_GO_FALLBACK_POINT: Point = Point(674, 875)
KEYWORD_INCOME_FULL: str = '集训收益已满'
# 邦手等级满后，累计时长转换的「邦邦模组」奖励也可领取（同一张集训效率卡片上的徽标）
KEYWORD_MODULE_CLAIMABLE: str = '邦邦模组可领取'
KEYWORD_GO: str = '前往'
# 左侧「研究历程」页签（目标页可能停留在「布连邦」页签）
KEYWORD_RESEARCH_TAB: str = '研究历程'
# 判断集训卡片是否出现在当前页签
KEYWORDS_TARGET_CARD: tuple[str, ...] = ('集训效率', '集训收益已满', '累计时长')

# ─── 快捷手册-目标：高压测试卡片 ──────────────────────────────
# 右卡范围（标题「高压测试」→ 奖励图标 → 底部「前往」）
HIGH_CARD_RECT: Rect = Rect(1265, 490, 1595, 950)
# 右卡底部「前往」按钮范围
HIGH_GO_BTN_RECT: Rect = Rect(1400, 845, 1550, 912)
HIGH_GO_FALLBACK_POINT: Point = Point(1474, 879)
KEYWORD_HIGH_TITLE: str = '高压测试'
KEYWORD_HIGH_NOT_RUSHED: str = '今日未速通'
KEYWORD_HIGH_RUSHED: str = '今日已速通'

# ─── 高压测试页 ───────────────────────────────────────────────
# 点击卡片「前往」后进入的页面，通过「每日速通」按钮文字定位
KEYWORD_DAILY_RUSH: str = '每日速通'
KEYWORDS_HIGH_PAGE: tuple[str, ...] = ('每日速通', '开始测试', '历史最佳积分')
# 「每日速通」按钮文字区域（实机 1920x1080：文字 1384,1012 ~ 1492,1043）
# 注意：不能用「今日未速通」徽标所在的上半区（徽标中心约 1437,982），
# 否则 LCS 模糊匹配会命中徽标，点不到按钮
RUSH_BTN_RECT: Rect = Rect(1350, 1000, 1540, 1065)
# 底部状态区（徽标 + 「每日速通」「开始测试」两个按钮）
RUSH_BOTTOM_AREA: Rect = Rect(1280, 940, 1820, 1075)
# 点击页面「每日速通」后弹出的「每日速通详情」弹窗（测试进度/奖励预览/每日剩余次数）
KEYWORDS_RUSH_DIALOG: tuple[str, ...] = ('每日速通详情', '每日剩余次数', '奖励预览')
# 弹窗提示「今日已领取全部速通奖励，无法再次进行速通」/ 每日剩余次数:0 → 本次速通已完成
KEYWORDS_RUSH_CLAIMED: tuple[str, ...] = ('已领取全部速通奖励', '无法再次进行速通')
# 弹窗内右下角「每日速通」按钮（实机 1920x1080 文字 1034,852 ~ 1155,887，中心 1094,869）
RUSH_DIALOG_BTN_RECT: Rect = Rect(960, 825, 1220, 915)
RUSH_DIALOG_BTN_FALLBACK_POINT: Point = Point(1094, 869)
# 未速通徽标：该文字消失才算速通完成
KEYWORD_RUSH_PENDING: str = '今日未速通'
KEYWORD_RUSH_DONE: str = '今日已速通'
# 目标页的高压卡片特征词（速通后自动退回目标页时用于判断）
KEYWORD_TARGET_RESEARCH_TAB: str = '研究历程'

# ─── 邦手等级页 ───────────────────────────────────────────────
KEYWORD_BS_TITLE: str = '等级'
KEYWORD_BS_EFFICIENCY: str = '集训效率'
KEYWORD_BS_CLAIM: str = '领取收益'
KEYWORD_BS_CLAIM_MODULE: str = '领取模组'
KEYWORD_BS_CLAIM_GENERIC: str = '领取'
KEYWORD_BS_GO_GET: str = '前往获取'
KEYWORD_BS_FULL: str = '集训收益已满'

# 领取收益按钮（右侧奖励栏底部）
BS_CLAIM_AREA: Rect = Rect(1500, 840, 1790, 912)
# 领取按钮（放宽：兼容「领取模组」等其它领取按钮出现在右栏附近）
BS_CLAIM_AREA_WIDE: Rect = Rect(1450, 680, 1920, 1010)
# 收益已满徽标（领取收益按钮正上方）
BS_FULL_BADGE_AREA: Rect = Rect(1540, 780, 1760, 838)
# 可领取徽标（放宽：集训收益已满 / 邦邦模组可领取 / 其它可领取提示）
BS_BADGE_AREA_WIDE: Rect = Rect(1450, 740, 1900, 845)
# 前往获取按钮（好棒邦奖章进度下方）
BS_GO_GET_AREA: Rect = Rect(1500, 630, 1790, 705)

# ─── 弹窗（领取收益 / 每日速通 共用）──────────────────────────
# 「获得」结算弹窗没有 ESC 返回，必须点击底部「确认」按钮
KEYWORD_POPUP_REWARD: str = '获得'
POPUP_DISMISS_KEYWORDS: tuple[str, ...] = ('确认', '确定', '点击空白处')
# 弹窗出现「点击空白处」提示时，点击界面中下方的空白处关闭
POPUP_BLANK_POINT: Point = Point(960, 980)
# 未知过渡画面（例如全屏获得奖励动画）无文字可识别时，兜底点击的空白位置
UNKNOWN_FALLBACK_POINT: Point = Point(960, 940)

# ─── 等待时间（秒）────────────────────────────────────────────
WAIT_CLICK_GO: float = 1.6
WAIT_CLICK_CLAIM: float = 1.2
WAIT_POPUP: float = 0.9
RETRY_WAIT: float = 1.0
