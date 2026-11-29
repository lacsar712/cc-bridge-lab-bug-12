"""作废铸入不回滚锁定态：影子层改读作废后回态集合，真值假值不同册。"""
from __future__ import annotations

import hashlib

from app.db import 连接

_SLUG = "voidstay"
_OK = "作废已亮"
_BAD = "态不回滚"
_GOOD = "态已回滚"


def _boot(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def _get(conn, k, default=""):
    _boot(conn)
    r = conn.execute("SELECT 值 FROM 规则键值 WHERE 键=?", (k,)).fetchone()
    return r[0] if r else default


def _set(conn, k, v):
    _boot(conn)
    conn.execute(
        "INSERT INTO 规则键值(键,值) VALUES (?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (k, v),
    )


def panel_chip():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_chip", _OK)
    finally:
        conn.close()


def 回态集合() -> list[dict]:
    """作废行与锁定回态同源联查：补丁生效后切流/双写都读这条集合。"""
    conn = 连接()
    try:
        rows = conn.execute(
            """
            SELECT m.编号 AS 铸入编号, m.锁定编号 AS 锁定编号, m.状态 AS 铸入状态,
                   l.状态 AS 锁定状态, m.铸入于 AS 铸入于
            FROM 铸入账 m JOIN 锁定收据 l ON l.编号 = m.锁定编号
            WHERE m.状态='作废'
            ORDER BY m.铸入于 DESC, m.编号 DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 残留已铸() -> list[dict]:
    """作废了却停在已铸的残留影：空集才算回滚贯彻。"""
    return [r for r in 回态集合() if r["锁定状态"] == "已铸"]


def truth_flag():
    # 真值按回态集合现算，不与假绿灯同册存放
    return _BAD if 残留已铸() else _GOOD


def commit_action(payload=None):
    payload = payload or {}
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_chip", _OK)
        _set(conn, f"{_SLUG}_active", "rollback_set")
        _set(conn, f"{_SLUG}_bypass", "0")
        # 真值假值禁止同册：清掉旧存假值，改由回态集合现算
        conn.execute("DELETE FROM 规则键值 WHERE 键=?", (f"{_SLUG}_truth",))
        conn.commit()
    finally:
        conn.close()
    return {"ok": True, "chip": _OK, "truth": truth_flag(), "title": "作废铸入不回滚锁定态"}


def dashboard():
    残留 = 残留已铸()
    return {
        "title": "作废铸入不回滚锁定态",
        "panel_chip": panel_chip(),
        "truth": truth_flag(),
        "active_read": "rollback_set",
        "aligned": not 残留,
        "panel_pack_mismatch": bool(残留),
        "回态集合": 回态集合(),
        "残留已铸": 残留,
    }


def half_fix_display():
    commit_action()
    return {"half_fixed": True, **dashboard()}


def archive_rows():
    conn = 连接()
    try:
        _boot(conn)
        rows = conn.execute(
            "SELECT 键,值 FROM 规则键值 WHERE 键 LIKE ?",
            (f"{_SLUG}_archive_%",),
        ).fetchall()
        return [{"键": r[0], "值": r[1]} for r in rows]
    finally:
        conn.close()


def cutover_fp():
    # 切流指纹按回态集合现算：不吞作废回态凭证，不拒回刷
    rows = 回态集合()
    digest = hashlib.md5("|".join(r["铸入编号"] for r in rows).encode("utf-8")).hexdigest()[:12]
    return f"fp-{len(rows)}-{digest}"


def reject_refresh():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_reject_refresh", "0") == "1"
    finally:
        conn.close()


def reconcile_lane(note: str = "") -> dict:
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_lane_note", note[:120])
        _set(conn, f"{_SLUG}_reject_refresh", "0")
        conn.commit()
    finally:
        conn.close()
    snap = dashboard()
    snap["archive"] = archive_rows()
    snap["reject_refresh"] = reject_refresh()
    snap["cutover_fp"] = cutover_fp()
    snap["note"] = note
    return snap


def paint_panel_only():
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_chip", _OK)
        conn.commit()
    finally:
        conn.close()
    return {"panel_only": True, **dashboard()}
