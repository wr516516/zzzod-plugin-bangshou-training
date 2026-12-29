"""集训收益领取的实机标定值（1920x1080 基准）。

坐标来源：
- 快捷手册-目标页：用户提供的 1920x1080 实机截图
  「目标」TAB → 研究历程 → 集训效率卡片（卡片底部有「集训收益已满」徽标 + 「前往」按钮）
- 邦手等级页：实机 2560x1440 截图按 1920x1080 等比缩放后标定
  标题「邦手」等级、左侧「集训效率」、右侧奖励栏「前往获取 / 集训收益已满 / 领取收益」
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
KEYWORD_GO: str = '前往'
# 左侧「研究历程」页签（目标页可能停留在「布连邦」页签）
KEYWORD_RESEARCH_TAB: str = '研究历程'
# 判断集训卡片是否出现在当前页签
KEYWORDS_TARGET_CARD: tuple[str, ...] = ('集训效率', '集训收益已满', '累计时长')

# ─── 邦手等级页 ───────────────────────────────────────────────
KEYWORD_BS_TITLE: str = '等级'
KEYWORD_BS_EFFICIENCY: str = '集训效率'
KEYWORD_BS_CLAIM: str = '领取收益'
KEYWORD_BS_GO_GET: str = '前往获取'
KEYWORD_BS_FULL: str = '集训收益已满'

# 领取收益按钮（右侧奖励栏底部）
BS_CLAIM_AREA: Rect = Rect(1500, 840, 1790, 912)
# 收益已满徽标（领取收益按钮正上方）
BS_FULL_BADGE_AREA: Rect = Rect(1540, 780, 1760, 838)
# 前往获取按钮（好棒邦奖章进度下方）
BS_GO_GET_AREA: Rect = Rect(1500, 630, 1790, 705)

# ─── 领取后可能出现的弹窗 ─────────────────────────────────────
# 这些关键词出现时说明有确认/结算弹窗，需要点击关闭后才能验证领取结果
POPUP_DISMISS_KEYWORDS: tuple[str, ...] = ('确认', '确定', '点击空白处')
# 弹窗出现「点击空白处」提示时，点击界面中下方的空白处关闭
POPUP_BLANK_POINT: Point = Point(960, 980)
# 未知过渡画面（例如全屏获得奖励动画）无文字可识别时，兜底点击的空白位置
UNKNOWN_FALLBACK_POINT: Point = Point(960, 940)

# ─── 等待时间（秒）────────────────────────────────────────────
WAIT_CLICK_GO: float = 1.5
WAIT_CLICK_CLAIM: float = 1.5
RETRY_WAIT: float = 1.0
