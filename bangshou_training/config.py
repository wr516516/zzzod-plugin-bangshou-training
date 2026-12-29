"""集训收益领取配置。"""

from __future__ import annotations

from one_dragon.base.operation.application.application_config import ApplicationConfig

from . import const


class BangshouTrainingConfig(ApplicationConfig):
    """集训收益领取配置。

    只有真正需要玩家决定的项放在这里，坐标与等待时间属于实机标定值，放在 screen.py。
    """

    def __init__(self, instance_idx: int, group_id: str) -> None:
        ApplicationConfig.__init__(
            self,
            app_id=const.APP_ID,
            instance_idx=instance_idx,
            group_id=group_id,
        )

    @property
    def claim_only_when_full(self) -> bool:
        """仅在集训收益已满时领取。默认开启，避免收益没攒满就被提前收走。"""
        return bool(self.get('claim_only_when_full', True))

    @claim_only_when_full.setter
    def claim_only_when_full(self, new_value: bool) -> None:
        self.update('claim_only_when_full', bool(new_value))

    @property
    def auto_high_pressure_rush(self) -> bool:
        """领完集训收益后，目标页「高压测试」显示今日未速通时自动点「每日速通」。默认开启。"""
        return bool(self.get('auto_high_pressure_rush', True))

    @auto_high_pressure_rush.setter
    def auto_high_pressure_rush(self, new_value: bool) -> None:
        self.update('auto_high_pressure_rush', bool(new_value))
