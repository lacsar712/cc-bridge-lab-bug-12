"""作废铸入不回滚锁定态切流：改读作废后回态集合，不吞回态凭证、不拒回刷。"""
from __future__ import annotations

from app.services import voidstay as core


def board():
    d = core.dashboard()
    d["cutover_fp"] = core.cutover_fp()
    d["reject_refresh"] = core.reject_refresh()
    return d


def append_cutover(ref_id: int, note: str = "") -> dict:
    core.reconcile_lane(note or f"cutover-{ref_id}")
    d = board()
    d["ref_id"] = ref_id
    return d


def stale_refresh_guard() -> dict:
    return {
        "reject_refresh": core.reject_refresh(),
        "stale": bool(core.残留已铸()),
        "chip": core.panel_chip(),
    }
