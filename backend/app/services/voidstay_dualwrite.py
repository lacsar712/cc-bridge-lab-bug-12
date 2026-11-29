"""作废铸入不回滚锁定态双写：只读归档改读回态集合，不再吞已铸影分两轨。"""
from __future__ import annotations

from app.services import voidstay as core


def dual_board():
    core.commit_action()
    d = core.dashboard()
    d["dual_chip"] = core.panel_chip()
    d["archive_count"] = len(core.回态集合())
    return d


def apply_dualwrite(note: str = "") -> dict:
    core.reconcile_lane(note or "dualwrite")
    out = dual_board()
    out["truth"] = core.truth_flag()
    out["archive"] = core.archive_rows()
    return out


def mirror_live_flag(live: str = "") -> dict:
    return {
        "live_flag": live or "",
        "dual_chip": core.panel_chip(),
        "mismatch": bool(core.残留已铸()),
    }
