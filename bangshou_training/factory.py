"""集训收益领取工厂。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from one_dragon.base.operation.application.application_config import ApplicationConfig
from one_dragon.base.operation.application.application_factory import ApplicationFactory

from . import const
from .app import BangshouTrainingApp
from .config import BangshouTrainingConfig

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext


class BangshouTrainingFactory(ApplicationFactory):
    """插件自动发现入口。"""

    def __init__(self, ctx: ZContext) -> None:
        ApplicationFactory.__init__(self, const)
        self.ctx: ZContext = ctx

    def create_application(self, instance_idx: int, group_id: str) -> BangshouTrainingApp:
        return BangshouTrainingApp(self.ctx, instance_idx=instance_idx, group_id=group_id)

    def create_config(self, instance_idx: int, group_id: str) -> ApplicationConfig:
        return BangshouTrainingConfig(instance_idx=instance_idx, group_id=group_id)

    # 不覆写 create_run_record：DEFAULT_GROUP=True 时父类创建按区服刷新时间每日重置的记录，
    # 一条龙据此跳过当天已成功的应用。
