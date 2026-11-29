"""bridge-bug-12 争用失败测：两路作废请求不得把锁定态互相覆盖。

待办这一层：禁止双作废；作废写须原子，败者拒回刷。
双写对账联查影子：切流/双写分册都改读作废后回态集合。
"""
import asyncio
import threading
import uuid

import pytest

from conftest import 夹具铸入, 登录, 锁定状态


def _服务级铸入():
    from app.services import 铸入 as 铸入服
    from app.services import 证明 as 证明服
    from app.services import 锁定 as 锁定服
    lock = 锁定服.手工装载({
        "走廊编号": "CR-ETH-BSC",
        "源交易哈希": "0x" + uuid.uuid4().hex,
        "金额": 6.5,
        "锁定高度": 200301,
    })
    证明服.核验({
        "锁定编号": lock["编号"],
        "默克尔根": "0x" + uuid.uuid4().hex,
        "见证摘要": "witness-" + uuid.uuid4().hex,
        "通过": True,
    }, "争用测")
    mint = 铸入服.记账({"锁定编号": lock["编号"], "目标交易哈希": "0x" + uuid.uuid4().hex})
    return lock["编号"], mint["编号"]


def test_两路作废只有一路生效(净库, monkeypatch):
    from app.services import 铸入 as 铸入服
    from app.services import 锁定 as 锁定服
    锁定编号, 铸入编号 = _服务级铸入()
    闸 = threading.Barrier(2)
    原始取 = 铸入服.取

    def 同步取(编号):
        row = 原始取(编号)
        if 编号 == 铸入编号 and row["状态"] == "已铸入":
            # 两路都读到已铸入后才放行写，复现争用窗口
            闸.wait(timeout=10)
        return row

    monkeypatch.setattr(铸入服, "取", 同步取)
    结果 = []

    def 工人():
        try:
            铸入服.作废(铸入编号, "争用作废")
            结果.append("成")
        except ValueError:
            结果.append("败")

    ts = [threading.Thread(target=工人) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(15)
    assert all(not t.is_alive() for t in ts), "作废线程未收尾"
    # 争用失败测：禁止双作废，只有一路生效
    assert sorted(结果) == ["成", "败"]
    # 锁定态不被互相覆盖：回滚已证且只此一次
    assert 锁定服.取(锁定编号)["状态"] == "已证"
    assert 铸入服.取(铸入编号)["状态"] == "作废"


@pytest.mark.asyncio
async def test_开五页与并发双请求联查影子(app_client):
    client = await app_client()
    try:
        await 登录(client)
        # 开五页：总览、铸入账、走廊名册、回退匣、桥规
        for path in ("/", "/p/铸入账.html", "/p/走廊名册.html", "/p/回退匣.html", "/p/桥规.html"):
            r = await client.get(path)
            assert r.status == 200, path
        锁定编号, 铸入编号 = await 夹具铸入(client, 序号=1)
        # 并发双请求：两路作废只一路成交
        r1, r2 = await asyncio.gather(
            client.post("/api/mints/void", json={"编号": 铸入编号, "原因": "并发甲"}),
            client.post("/api/mints/void", json={"编号": 铸入编号, "原因": "并发乙"}),
        )
        assert sorted([r1.status, r2.status]) == [200, 400]
        assert await 锁定状态(client, 锁定编号) == "已证"
        # 双写对账联查影子：切流/双写分册都读作废后回态集合
        from app.services import voidstay_audit
        summary = voidstay_audit.audit_summary()
        assert summary["core"]["aligned"] is True
        assert summary["core"]["truth"] == "态已回滚"
        assert summary["core"]["panel_pack_mismatch"] is False
        assert summary["dual"]["archive_count"] >= 1
        assert summary["dual"]["panel_pack_mismatch"] is False
        assert summary["cutover"]["cutover_fp"] not in ("stale", "stale-fp")
        assert summary["cutover"]["reject_refresh"] is False
    finally:
        await client.close()
