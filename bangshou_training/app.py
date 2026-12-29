"""集训收益领取 + 高压测试每日速通。

流程：
1. 回到大世界 → 快捷手册-目标 → 检查「集训效率」卡片是否显示「集训收益已满」
2. 已满：点卡片底部「前往」→ 进入「邦手等级」页 → 点「领取收益」→ 弹出「获得」窗口后点「确认」
   → 返回快捷手册-目标
3. 检查「高压测试」卡片：显示「今日未速通」/「今日已速通 0/1」时点「前往」→ 高压测试页
   → 点「每日速通」→ 弹出「获得」窗口后点「确认」
4. 返回大世界

收益未满时默认跳过（配置 claim_only_when_full），避免把没攒满的收益提前领走。
高压测试每日速通默认执行（配置 auto_high_pressure_rush）。
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import str_utils
from one_dragon.utils.log_utils import log
from zzz_od.application.zzz_application import ZApplication
from zzz_od.operation.back_to_normal_world import BackToNormalWorld

from . import const
from . import screen as sc
from .config import BangshouTrainingConfig

if TYPE_CHECKING:
    from numpy import ndarray

    from zzz_od.context.zzz_context import ZContext


class BangshouTrainingApp(ZApplication):
    """自动领取集训收益，并完成高压测试每日速通。"""

    def __init__(self, ctx: ZContext, instance_idx: int | None = None, group_id: str | None = None) -> None:
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=const.APP_ID,
            op_name=const.APP_NAME,
        )
        self._instance_idx: int | None = instance_idx
        self._group_id: str | None = group_id
        self.config: BangshouTrainingConfig | None = None
        # 领取流程状态
        self._claim_clicked: bool = False
        self._claim_clicked_at: float = 0.0
        self._claim_click_count: int = 0
        self._fallback_click_count: int = 0
        self._research_tab_clicks: int = 0
        # 高压速通状态
        self._daily_rush_clicked: bool = False
        self._daily_rush_clicked_at: float = 0.0
        self._daily_rush_click_count: int = 0
        self._rush_dialog_click_count: int = 0
        self._rush_dialog_clicked_at: float = 0.0
        self._rush_claimed: bool = False
        self._rush_close_count: int = 0
        self._rush_popup_dismissed: bool = False
        self._rush_popup_clicked_at: float = 0.0
        self._rush_fallback_click_count: int = 0

    def handle_init(self) -> None:
        ZApplication.handle_init(self)
        idx = self._instance_idx if self._instance_idx is not None else self.ctx.current_instance_idx
        from one_dragon.base.operation.application import application_const
        group_id = self._group_id or application_const.DEFAULT_GROUP_ID
        if self.config is None:
            self.config = self.ctx.run_context.get_config(
                app_id=const.APP_ID,
                instance_idx=idx,
                group_id=group_id,
            )
        self._reset_state()

    def _reset_state(self) -> None:
        self._claim_clicked = False
        self._claim_clicked_at = 0.0
        self._claim_click_count = 0
        self._fallback_click_count = 0
        self._research_tab_clicks = 0
        self._daily_rush_clicked = False
        self._daily_rush_clicked_at = 0.0
        self._daily_rush_click_count = 0
        self._rush_dialog_click_count = 0
        self._rush_dialog_clicked_at = 0.0
        self._rush_claimed = False
        self._rush_close_count = 0
        self._rush_popup_dismissed = False
        self._rush_popup_clicked_at = 0.0
        self._rush_fallback_click_count = 0

    # ─── OCR 小工具 ──────────────────────────────────────────

    def _ocr_list(self, screen: ndarray, rect=None) -> list:
        return self.ctx.ocr_service.get_ocr_result_list(
            screen, rect=rect, crop_first=rect is not None,
        )

    def _ocr_texts(self, screen: ndarray, rect=None) -> list[str]:
        return [item.data for item in self._ocr_list(screen, rect)]

    def _find_text_center(self, screen: ndarray, keyword: str, rect=None,
                          percent: float = 0.7) -> Point | None:
        for item in self._ocr_list(screen, rect):
            if str_utils.find_by_lcs(keyword, item.data, percent=percent):
                return item.center
        return None

    def _find_text_center_exact(self, screen: ndarray, keyword: str,
                                rect=None) -> Point | None:
        """精确子串匹配，避免「每日速通」被 LCS 判成「今日未速通」。"""
        for item in self._ocr_list(screen, rect):
            if keyword in item.data:
                return item.center
        return None

    def _try_dismiss_popup(self, screen: ndarray) -> str | None:
        """出现「获得」结算/确认弹窗时点掉它，返回命中的关键词。"""
        for word in sc.POPUP_DISMISS_KEYWORDS:
            point = self._find_text_center(screen, word, None, percent=0.75)
            if point is None:
                continue
            if word == '点击空白处':
                self.ctx.controller.click(sc.POPUP_BLANK_POINT)
            else:
                self.ctx.controller.click(point)
            return word
        return None

    def _claim_only_when_full(self) -> bool:
        if self.config is not None:
            return self.config.claim_only_when_full
        return True

    def _auto_high_pressure_rush(self) -> bool:
        if self.config is not None:
            return self.config.auto_high_pressure_rush
        return True

    def _find_bs_claim_point(self, screen: ndarray) -> Point | None:
        """邦手等级页右栏的领取按钮：领取收益 / 领取模组 / 其它「领取」按钮。

        只在右栏宽区域里找，避免命中左栏说明文字里的「领取收益」。
        """
        for keyword in (sc.KEYWORD_BS_CLAIM, sc.KEYWORD_BS_CLAIM_MODULE, sc.KEYWORD_BS_CLAIM_GENERIC):
            point = self._find_text_center_exact(screen, keyword, sc.BS_CLAIM_AREA_WIDE)
            if point is not None:
                return point
        return None

    def _bs_claimable_badge(self, screen: ndarray) -> bool:
        """右栏是否有可领取徽标（集训收益已满 / 邦邦模组可领取等）。"""
        texts = self._ocr_texts(screen, sc.BS_BADGE_AREA_WIDE)
        return any(('已满' in t or '可领取' in t or '邦邦模组' in t) for t in texts)

    def _is_level_screen_by_ocr(self, screen: ndarray) -> bool:
        """不依赖画面匹配，用邦手等级页的专属文案兜底判断。"""
        if self._find_bs_claim_point(screen) is not None:
            return True
        if self._bs_claimable_badge(screen):
            return True
        return self._find_text_center(screen, sc.KEYWORD_BS_GO_GET, sc.BS_GO_GET_AREA, percent=0.7) is not None

    def _switch_research_tab(self, screen: ndarray) -> bool:
        """目标页可能停留在左侧「布连邦」页签，切回「研究历程」。"""
        if self._research_tab_clicks >= 2:
            return False
        tab_point = self._find_text_center(screen, sc.KEYWORD_RESEARCH_TAB, None, percent=0.7)
        if tab_point is None:
            return False
        self._research_tab_clicks += 1
        self.ctx.controller.click(tab_point)
        return True

    # ─── 节点 ─────────────────────────────────────────────────

    @operation_node(name='识别初始画面', is_start_node=True)
    def check_initial(self) -> OperationRoundResult:
        self._reset_state()
        screen = self.last_screenshot
        if screen is not None:
            current = self.check_and_update_current_screen(
                screen, screen_name_list=[sc.SCREEN_NAME_LEVEL]
            )
            if current == sc.SCREEN_NAME_LEVEL:
                log.info('当前已在邦手等级页，直接领取')
                return self.round_success('已在邦手等级')

        op = BackToNormalWorld(self.ctx, ensure_normal_world=True)
        result = op.execute()
        if result.success:
            return self.round_success('已回到大世界')
        return self.round_fail(status=str(result.status))

    @node_from(from_name='识别初始画面', status='已回到大世界')
    @operation_node(name='打开快捷手册-目标', node_max_retry_times=30)
    def open_compendium_target(self) -> OperationRoundResult:
        return self.round_by_goto_screen(
            screen_name=sc.SCREEN_NAME_COMPENDIUM_TARGET,
            success_wait=1.0,
            retry_wait=sc.RETRY_WAIT,
        )

    @node_from(from_name='打开快捷手册-目标')
    @operation_node(name='检查集训收益', node_max_retry_times=5)
    def check_income(self) -> OperationRoundResult:
        screen = self.last_screenshot
        if screen is None:
            return self.round_retry('截图失败', wait=sc.RETRY_WAIT)

        texts = self._ocr_texts(screen, sc.TARGET_CARD_RECT)
        log.info(f'集训卡片 OCR：{texts}')
        card_visible = any(
            any(str_utils.find_by_lcs(kw, t, percent=0.7) for kw in sc.KEYWORDS_TARGET_CARD)
            for t in texts
        )
        if not card_visible and self._switch_research_tab(screen):
            return self.round_retry('切换到研究历程页签', wait=1.0)

        is_full = any(
            ('集训收益已满' in t or '邦邦模组' in t or '可领取' in t) for t in texts
        ) or self._find_text_center(
            screen, sc.KEYWORD_INCOME_FULL, sc.TARGET_CARD_RECT, percent=0.7
        ) is not None
        if is_full:
            return self.round_success('收益已满')

        if self._claim_only_when_full():
            log.info('集训收益未满，跳过本次领取')
            return self.round_success('收益未满')
        return self.round_success('前往领取')

    @node_from(from_name='检查集训收益', status='收益已满')
    @node_from(from_name='检查集训收益', status='前往领取')
    @operation_node(name='点击集训前往', node_max_retry_times=5)
    def click_training_go(self) -> OperationRoundResult:
        screen = self.last_screenshot
        point = self._find_text_center(
            screen, sc.KEYWORD_GO, sc.TARGET_GO_BTN_RECT, percent=0.7
        )
        if point is None:
            log.warning('未识别到集训卡片「前往」文字，使用标定坐标兜底')
            point = sc.TARGET_GO_FALLBACK_POINT
        self.ctx.controller.click(point)
        return self.round_success('已点击前往', wait=sc.WAIT_CLICK_GO)

    @node_from(from_name='点击集训前往')
    @operation_node(name='等待邦手等级', node_max_retry_times=25)
    def wait_level_screen(self) -> OperationRoundResult:
        screen = self.last_screenshot
        current = self.check_and_update_current_screen(
            screen, screen_name_list=[sc.SCREEN_NAME_LEVEL]
        )
        if current == sc.SCREEN_NAME_LEVEL or self._is_level_screen_by_ocr(screen):
            return self.round_success('已进入邦手等级', wait=0.5)

        # 快捷手册的「前往」可能弹「是否立即传送?」通用确认框
        result = self.round_by_find_and_click_area(
            screen, '快捷手册', '传送确认',
            pre_delay=0.2, success_wait=1.2,
        )
        if result.is_success:
            return self.round_retry('已点击传送确认', wait=1.2)

        return self.round_retry(f'等待进入邦手等级({current})', wait=sc.RETRY_WAIT)

    @node_from(from_name='识别初始画面', status='已在邦手等级')
    @node_from(from_name='等待邦手等级', status='已进入邦手等级')
    @operation_node(name='领取收益', node_max_retry_times=20)
    def claim_income(self) -> OperationRoundResult:
        screen = self.last_screenshot
        now = time.time()

        # 1. 领取后若出现「获得」弹窗，点「确认」关闭
        if self._claim_clicked:
            dismissed = self._try_dismiss_popup(screen)
            if dismissed is not None:
                log.info(f'关闭领取弹窗：{dismissed}')
                return self.round_retry(f'已点击{dismissed}', wait=sc.WAIT_POPUP)

        current = self.check_and_update_current_screen(
            screen, screen_name_list=[sc.SCREEN_NAME_LEVEL]
        )
        claim_point = self._find_bs_claim_point(screen)
        full = self._bs_claimable_badge(screen)
        on_level = (current == sc.SCREEN_NAME_LEVEL or claim_point is not None
                    or full or self._is_level_screen_by_ocr(screen))

        if on_level:
            joined_texts = ' '.join(self._ocr_texts(screen))
            # 奖励领完后页面会显示「累计时长：…（暂无收益）」且领取按钮置灰（按钮文字仍在）
            no_income = ('暂无收益' in joined_texts) or ('无可领取' in joined_texts)
            if not self._claim_clicked:
                if claim_point is None or no_income:
                    log.info(f'邦手等级页没有可领取的收益，右栏 OCR：{self._ocr_texts(screen, sc.BS_CLAIM_AREA_WIDE)} 徽标 OCR：{self._ocr_texts(screen, sc.BS_BADGE_AREA_WIDE)}')
                    return self.round_success('无可领取', wait=0.5)
                log.info(f'点击领取按钮：({claim_point.x}, {claim_point.y})')
                self.ctx.controller.click(claim_point)
                self._claim_clicked = True
                self._claim_clicked_at = now
                self._claim_click_count += 1
                return self.round_retry('已点击领取按钮', wait=sc.WAIT_CLICK_CLAIM)

            # 已点过领取：页面出现「暂无收益」说明奖励已领完（领取按钮会保留但已置灰）
            if no_income:
                return self.round_success('领取成功', wait=1.0)

            elapsed = now - self._claim_clicked_at
            if elapsed > 12:
                return self.round_fail('领取后仍显示可领取徽标/按钮')
            if self._claim_click_count < 3 and elapsed > 4:
                point = claim_point if claim_point is not None else sc.BS_CLAIM_AREA.center
                self.ctx.controller.click(point)
                self._claim_click_count += 1
                self._claim_clicked_at = now
                return self.round_retry('重新点击领取按钮', wait=sc.WAIT_CLICK_CLAIM)
            return self.round_retry('等待领取结果', wait=sc.RETRY_WAIT)

        # 2. 已点过领取但画面不是邦手等级：可能是全屏获得奖励动画/过渡画面
        if self._claim_clicked:
            if now - self._claim_clicked_at < 2:
                return self.round_retry('等待结算画面', wait=sc.RETRY_WAIT)
            if self._fallback_click_count < 3:
                self._fallback_click_count += 1
                self.ctx.controller.click(sc.UNKNOWN_FALLBACK_POINT)
                return self.round_retry('未识别画面，点击空白尝试关闭', wait=sc.RETRY_WAIT)
            return self.round_fail(f'领取后出现未识别画面：{current}')

        return self.round_retry(f'等待邦手等级画面({current})', wait=sc.RETRY_WAIT)

    @node_from(from_name='领取收益', status='领取成功')
    @node_from(from_name='领取收益', status='无可领取')
    @operation_node(name='返回快捷手册', node_max_retry_times=10)
    def back_to_compendium(self) -> OperationRoundResult:
        screen = self.last_screenshot
        current = self.check_and_update_current_screen(
            screen, screen_name_list=[sc.SCREEN_NAME_COMPENDIUM_TARGET]
        )
        if current == sc.SCREEN_NAME_COMPENDIUM_TARGET:
            return self.round_success('已在快捷手册')
        result = self.round_by_goto_screen(
            screen_name=sc.SCREEN_NAME_COMPENDIUM_TARGET,
            success_wait=1.0,
            retry_wait=sc.RETRY_WAIT,
        )
        if result.is_success:
            return result
        # 邦手等级页「返回」可能先到邦手 hub 页（未建档画面）：点通用返回按钮退到上一级再识别
        back = self.round_by_find_and_click_area(
            screen, '画面-通用', '返回',
            pre_delay=0.2, success_wait=1.2,
        )
        if back.is_success:
            return self.round_retry('已点击返回', wait=1.0)
        return result

    @node_from(from_name='检查集训收益', status='收益未满')
    @node_from(from_name='返回快捷手册', status='已在快捷手册')
    @operation_node(name='检查高压测试', node_max_retry_times=5)
    def check_high_pressure(self) -> OperationRoundResult:
        if not self._auto_high_pressure_rush():
            log.info('已关闭高压测试每日速通，跳过')
            return self.round_success('跳过高压')

        screen = self.last_screenshot
        if screen is None:
            return self.round_retry('截图失败', wait=sc.RETRY_WAIT)

        texts = self._ocr_texts(screen, sc.HIGH_CARD_RECT)
        log.info(f'高压测试卡片 OCR：{texts}')
        if not texts and self._switch_research_tab(screen):
            return self.round_retry('切换到研究历程页签', wait=1.0)

        joined = ' '.join(texts)
        need_rush = (sc.KEYWORD_HIGH_NOT_RUSHED in joined
                     or (sc.KEYWORD_HIGH_RUSHED in joined and '0/1' in joined))
        done = sc.KEYWORD_HIGH_RUSHED in joined and '1/1' in joined
        if need_rush:
            return self.round_success('需速通')
        if done:
            log.info('高压测试今日已速通，跳过')
            return self.round_success('已速通')
        log.warning(f'未识别到高压测试卡片状态，跳过：{texts}')
        return self.round_success('跳过高压')

    @node_from(from_name='检查高压测试', status='需速通')
    @operation_node(name='点击高压前往', node_max_retry_times=5)
    def click_high_go(self) -> OperationRoundResult:
        screen = self.last_screenshot
        point = self._find_text_center(
            screen, sc.KEYWORD_GO, sc.HIGH_GO_BTN_RECT, percent=0.7
        )
        if point is None:
            log.warning('未识别到高压测试卡片「前往」文字，使用标定坐标兜底')
            point = sc.HIGH_GO_FALLBACK_POINT
        self.ctx.controller.click(point)
        return self.round_success('已点击高压前往', wait=sc.WAIT_CLICK_GO)

    @node_from(from_name='点击高压前往')
    @operation_node(name='等待高压测试页', node_max_retry_times=25)
    def wait_high_screen(self) -> OperationRoundResult:
        screen = self.last_screenshot
        if self._find_text_center(screen, sc.KEYWORD_DAILY_RUSH, None, percent=0.75) is not None:
            return self.round_success('已进入高压测试', wait=0.4)

        result = self.round_by_find_and_click_area(
            screen, '快捷手册', '传送确认',
            pre_delay=0.2, success_wait=1.2,
        )
        if result.is_success:
            return self.round_retry('已点击传送确认', wait=1.2)

        return self.round_retry('等待进入高压测试页', wait=sc.RETRY_WAIT)

    @node_from(from_name='等待高压测试页', status='已进入高压测试')
    @operation_node(name='点击每日速通', node_max_retry_times=5)
    def click_daily_rush(self) -> OperationRoundResult:
        screen = self.last_screenshot
        # 精确匹配「每日速通」按钮文字；上方 1437,982 是「今日未速通」徽标，不能被模糊匹配到
        point = self._find_text_center_exact(screen, sc.KEYWORD_DAILY_RUSH, sc.RUSH_BTN_RECT)
        if point is None:
            point = self._find_text_center_exact(screen, sc.KEYWORD_DAILY_RUSH, None)
        if point is None:
            bottom = self._ocr_texts(screen, sc.RUSH_BOTTOM_AREA)
            log.warning(f'未识别到「每日速通」按钮，底部 OCR：{bottom}')
            return self.round_retry('未识别到「每日速通」按钮', wait=sc.RETRY_WAIT)
        log.info(f'点击每日速通：({point.x}, {point.y})')
        self.ctx.controller.click(point)
        self._daily_rush_clicked = True
        self._daily_rush_clicked_at = time.time()
        self._daily_rush_click_count += 1
        return self.round_success('已点击每日速通', wait=sc.WAIT_CLICK_CLAIM)

    @node_from(from_name='点击每日速通', status='已点击每日速通')
    @operation_node(name='处理每日速通结果', node_max_retry_times=40)
    def handle_rush_result(self) -> OperationRoundResult:
        screen = self.last_screenshot
        now = time.time()
        elapsed = now - self._daily_rush_clicked_at

        items = self._ocr_list(screen)
        texts = [it.data for it in items]
        joined = ' '.join(texts)
        # 底部区域必须用裁剪 OCR：全屏 OCR 经常漏掉小号「今日未速通」徽标
        bottom_texts = self._ocr_texts(screen, sc.RUSH_BOTTOM_AREA)
        log.info(f'每日速通后画面：底部={bottom_texts} 全屏={texts}')

        # 1. 「获得」/确认弹窗：点确认
        for word in sc.POPUP_DISMISS_KEYWORDS:
            hit = None
            for it in items:
                if str_utils.find_by_lcs(word, it.data, percent=0.75):
                    hit = it
                    break
            if hit is not None:
                if word == '点击空白处':
                    self.ctx.controller.click(sc.POPUP_BLANK_POINT)
                else:
                    self.ctx.controller.click(hit.center)
                self._rush_popup_dismissed = True
                self._rush_popup_clicked_at = now
                log.info(f'关闭高压速通弹窗：{word} @ ({hit.center.x}, {hit.center.y})')
                return self.round_retry(f'已点击{word}', wait=sc.WAIT_POPUP)

        # 1.5 「每日速通详情」弹窗（点击页面「每日速通」后弹出）：需再点弹窗右下角「每日速通」执行
        if any(kw in joined for kw in sc.KEYWORDS_RUSH_DIALOG):
            claimed = self._rush_claimed or any(kw in joined for kw in sc.KEYWORDS_RUSH_CLAIMED)
            if claimed:
                # 弹窗提示「今日已领取全部速通奖励」：撤销弹窗后判定完成
                self._rush_claimed = True
                self._rush_close_count += 1
                if self._rush_close_count <= 2:
                    log.info('每日速通详情提示已领取全部速通奖励，按 ESC 关闭弹窗')
                    self.ctx.controller.btn_press('esc', 0.05)
                    return self.round_retry('关闭已领取的详情弹窗', wait=sc.RETRY_WAIT)
                x_item = next(
                    (it for it in items if it.data.strip().upper() == 'X'), None
                )
                if x_item is not None:
                    self.ctx.controller.click(x_item.center)
                    return self.round_retry('点击 X 关闭已领取的详情弹窗', wait=sc.RETRY_WAIT)
                return self.round_fail('每日速通已领取但无法关闭详情弹窗')

            since_click = now - self._rush_dialog_clicked_at
            if self._rush_dialog_click_count >= 3 and since_click > 3.0:
                path = self.save_screenshot(prefix='rush_dialog')
                return self.round_fail(f'每日速通详情弹窗点击无响应，截图：{path}')
            if self._rush_dialog_click_count > 0 and since_click < 3.0:
                return self.round_retry('等待每日速通详情弹窗响应', wait=sc.RETRY_WAIT)
            point = self._find_text_center_exact(
                screen, sc.KEYWORD_DAILY_RUSH, sc.RUSH_DIALOG_BTN_RECT
            )
            if point is None:
                point = sc.RUSH_DIALOG_BTN_FALLBACK_POINT
            self.ctx.controller.click(point)
            self._rush_dialog_click_count += 1
            self._rush_dialog_clicked_at = now
            log.info(f'点击每日速通详情弹窗「每日速通」：({point.x}, {point.y})')
            return self.round_retry('已点击详情弹窗每日速通', wait=sc.WAIT_CLICK_CLAIM)

        # 详情弹窗已关闭且此前确认过「已领取全部速通奖励」→ 速通完成
        if self._rush_claimed:
            log.info('每日速通详情已确认今日领取完毕，判定速通完成')
            return self.round_success('每日速通完成', wait=0.5)

        on_rush_page = sc.KEYWORD_DAILY_RUSH in joined or '开始测试' in joined

        # 2. 高压测试页：以底部徽标判断是否已速通
        if on_rush_page:
            done = any(
                (sc.KEYWORD_RUSH_DONE in t or '已速通' in t) and '未速通' not in t
                for t in bottom_texts
            )
            if done:
                return self.round_success('每日速通完成', wait=0.5)

            pending = any(sc.KEYWORD_RUSH_PENDING in t for t in bottom_texts)
            if pending:
                # 徽标还在:可能点击没生效/弹窗未确认。6s 后重点击按钮，最多 3 次
                if elapsed >= 6.0 and self._daily_rush_click_count < 3:
                    point = self._find_text_center_exact(
                        screen, sc.KEYWORD_DAILY_RUSH, sc.RUSH_BTN_RECT
                    )
                    if point is not None:
                        log.info(f'再次点击每日速通：({point.x}, {point.y})')
                        self.ctx.controller.click(point)
                        self._daily_rush_click_count += 1
                        self._daily_rush_clicked_at = now
                        return self.round_retry('重新点击每日速通', wait=sc.WAIT_CLICK_CLAIM)
                if elapsed > 30:
                    path = self.save_screenshot(prefix='rush_pending')
                    return self.round_fail(f'点击每日速通后仍显示未速通，截图：{path}')
                return self.round_retry('等待每日速通处理', wait=sc.RETRY_WAIT)

            # 徽标不可见但也没看到"已速通":需确认过弹窗或已过过渡时间，避免误判完成
            if self._rush_popup_dismissed:
                if now - self._rush_popup_clicked_at >= 2.5:
                    return self.round_success('每日速通完成', wait=0.5)
                return self.round_retry('等待弹窗关闭返回', wait=sc.RETRY_WAIT)
            if elapsed >= 8.0:
                path = self.save_screenshot(prefix='rush_nobadge')
                log.warning(f'高压页徽标未识别且无弹窗，已保存截图：{path}')
                return self.round_retry('高压页状态未确认，等待', wait=sc.RETRY_WAIT)
            return self.round_retry('等待每日速通处理', wait=sc.RETRY_WAIT)
        # 3. 已回到快捷手册-目标（左侧「研究历程」页签可见）：用卡片计数判定
        if sc.KEYWORD_TARGET_RESEARCH_TAB in joined:
            if sc.KEYWORD_HIGH_RUSHED in joined and '1/1' in joined:
                return self.round_success('每日速通完成', wait=0.5)
            if elapsed > 4.0:
                log.warning('已回到目标页但高压测试仍未速通（今日已速通 0/1）')
                return self.round_fail('每日速通未生效，已回到目标页')
            return self.round_retry('等待每日速通结果', wait=sc.RETRY_WAIT)

        # 4. 未知画面：保存截图便于排查，再兜底点空白/点确认继续
        if self._rush_fallback_click_count == 0 and elapsed >= 2.0:
            path = self.save_screenshot(prefix='rush_unknown')
            log.warning(f'每日速通后未识别画面，已保存截图：{path}')
        if elapsed >= 4.0 and self._rush_fallback_click_count < 4:
            self._rush_fallback_click_count += 1
            self.ctx.controller.click(sc.POPUP_BLANK_POINT)
            return self.round_retry('未识别画面，点击空白尝试继续', wait=sc.RETRY_WAIT)
        if elapsed > 30:
            return self.round_fail('每日速通后出现未识别画面')
        return self.round_retry('等待每日速通画面', wait=sc.RETRY_WAIT)

    @node_from(from_name='检查高压测试', status='已速通')
    @node_from(from_name='检查高压测试', status='跳过高压')
    @node_from(from_name='处理每日速通结果', status='每日速通完成')
    @operation_node(name='返回大世界', node_max_retry_times=3)
    def back_to_world(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())
