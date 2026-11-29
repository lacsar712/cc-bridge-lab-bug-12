"""bridge-bug-12 失败测甲：作废完成后锁定态字段不得停在已铸字样。

作废写这一层：作废行与锁定回态必须同源同事务，
重铸与回退都要读到作废后的回态（已证）。
"""
import pytest

from conftest import 夹具铸入, 登录, 锁定状态


@pytest.mark.asyncio
async def test_作废后锁定态回滚已证(app_client):
    client = await app_client()
    try:
        await 登录(client)
        锁定编号, 铸入编号 = await 夹具铸入(client, 序号=0)
        assert await 锁定状态(client, 锁定编号) == "已铸"
        r = await client.post("/api/mints/void", json={"编号": 铸入编号, "原因": "测甲作废"})
        assert r.status == 200, await r.text()
        mint = await r.json()
        assert mint["状态"] == "作废"
        # 失败测甲：作废完成后锁定态字段仍停在已铸字样
        assert await 锁定状态(client, 锁定编号) == "已证"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_作废后可重新铸入(app_client):
    client = await app_client()
    try:
        await 登录(client)
        锁定编号, 铸入编号 = await 夹具铸入(client, 序号=0)
        r = await client.post("/api/mints/void", json={"编号": 铸入编号, "原因": "测甲重铸"})
        assert r.status == 200, await r.text()
        # 重铸读作废后的回态：已证可再铸
        import uuid
        r = await client.post("/api/mints", json={
            "锁定编号": 锁定编号,
            "目标交易哈希": "0x" + uuid.uuid4().hex,
        })
        assert r.status == 200, await r.text()
        assert await 锁定状态(client, 锁定编号) == "已铸"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_作废后可入回退匣(app_client):
    client = await app_client()
    try:
        await 登录(client)
        锁定编号, 铸入编号 = await 夹具铸入(client, 序号=0)
        r = await client.post("/api/mints/void", json={"编号": 铸入编号, "原因": "测甲回退"})
        assert r.status == 200, await r.text()
        # 回退读作废后的回态：已证可入匣
        r = await client.post("/api/refunds/manual", json={"锁定编号": 锁定编号, "原因": "作废后回退"})
        assert r.status == 200, await r.text()
        assert await 锁定状态(client, 锁定编号) == "超时回退"
    finally:
        await client.close()
