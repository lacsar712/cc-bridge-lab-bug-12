"""bridge-bug-12 失败测乙：锁定粉饰层不得把残留已铸影刷成已证绿。

已铸残留这一层：回态字段与作废行同源，展示即真值；
影子归档必须可单独打开，真值假值禁止同册。
"""
import pytest

from conftest import 夹具铸入, 登录


def test_粉饰层不刷残留已铸(净库):
    from app.services import 锁定 as 锁定服
    out = 锁定服.已铸粉饰("已铸")
    # 失败测乙：残留已铸影不得被刷成已证绿
    assert out["展示"] == "已铸"
    assert out["粉饰"] is False
    assert 锁定服.已铸粉饰("已证")["展示"] == "已证"


@pytest.mark.asyncio
async def test_作废后总览卡片无已铸残留(app_client):
    client = await app_client()
    try:
        await 登录(client)
        g0 = (await (await client.get("/api/overview")).json())["概览"]
        锁定编号, 铸入编号 = await 夹具铸入(client, 序号=0)
        g1 = (await (await client.get("/api/overview")).json())["概览"]
        assert g1["锁定已铸"] == g0["锁定已铸"] + 1
        r = await client.post("/api/mints/void", json={"编号": 铸入编号, "原因": "测乙卡片"})
        assert r.status == 200, await r.text()
        g2 = (await (await client.get("/api/overview")).json())["概览"]
        # 卡片列表详情可见：已铸残留清掉，已证回升
        assert g2["锁定已铸"] == g0["锁定已铸"]
        assert g2["锁定已证"] == g0["锁定已证"] + 1
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_影子归档可单独打开且真值对齐(app_client):
    client = await app_client()
    try:
        await 登录(client)
        # 影子归档必须可单独打开
        r = await client.get("/api/voidstay/看板")
        assert r.status == 200, await r.text()
        r = await client.get("/api/voidstay/归档")
        assert r.status == 200, await r.text()
        锁定编号, 铸入编号 = await 夹具铸入(client, 序号=2)
        r = await client.post("/api/mints/void", json={"编号": 铸入编号, "原因": "测乙影子"})
        assert r.status == 200, await r.text()
        # 补丁生效后真值假值禁止同册：无残留即对齐
        board = await (await client.get("/api/voidstay/看板")).json()
        assert board["aligned"] is True
        assert board["panel_pack_mismatch"] is False
        assert board["truth"] == "态已回滚"
        # 归档改读作废后回态集合
        arch = await (await client.get("/api/voidstay/归档")).json()
        assert any(row["锁定编号"] == 锁定编号 for row in arch["回态集合"])
        assert not any(row["锁定编号"] == 锁定编号 for row in arch["残留已铸"])
    finally:
        await client.close()
