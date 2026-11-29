"""作废铸入不回滚锁定态审计汇总。"""
from __future__ import annotations

from app.services import voidstay as core
from app.services import voidstay_cutover as cut
from app.services import voidstay_dualwrite as dual


def audit_summary():
    return {
        "core": core.dashboard(),
        "cutover": cut.board(),
        "dual": dual.dual_board(),
        "half": core.half_fix_display(),
        "回态集合": core.回态集合(),
    }
