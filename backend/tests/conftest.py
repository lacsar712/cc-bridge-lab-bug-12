import os
import tempfile
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "fixtures"

作废夹具名 = "锁定样例_作废看锁定态.json"


@pytest.fixture()
def app_client(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("数据目录", str(data))
    monkeypatch.setenv("夹具目录", str(FIX))
    # reload db paths
    import app.db as db
    db.数据目录 = data
    db.夹具目录 = FIX
    db.库路径 = data / "桥索.db"
    from app.main import 创建应用
    from aiohttp.test_utils import TestClient, TestServer

    application = 创建应用()

    async def _make():
        server = TestServer(application)
        client = TestClient(server)
        await client.start_server()
        return client

    return _make


@pytest.fixture()
def 净库(tmp_path, monkeypatch):
    """服务级测试用净库：独立数据目录 + 种子。"""
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("数据目录", str(data))
    monkeypatch.setenv("夹具目录", str(FIX))
    import app.db as db
    db.数据目录 = data
    db.夹具目录 = FIX
    db.库路径 = data / "桥索.db"
    from app.seed import 确保种子
    确保种子()
    return db


async def 登录(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


async def 夹具铸入(client, 序号: int = 0):
    """夹具键作废看锁定态：夹具装载 → 证明 → 铸入，返回 (锁定编号, 铸入编号)。"""
    r = await client.post("/api/locks/fixture", json={"走廊编号": "CR-ETH-BSC", "夹具名": 作废夹具名})
    assert r.status == 200, await r.text()
    data = await r.json()
    锁定编号 = data["新建"][序号]
    r = await client.post("/api/proofs/verify", json={
        "锁定编号": 锁定编号,
        "默克尔根": "0x" + uuid.uuid4().hex,
        "见证摘要": "witness-" + uuid.uuid4().hex,
        "通过": True,
    })
    assert r.status == 200, await r.text()
    r = await client.post("/api/mints", json={
        "锁定编号": 锁定编号,
        "目标交易哈希": "0x" + uuid.uuid4().hex,
    })
    assert r.status == 200, await r.text()
    mint = await r.json()
    return 锁定编号, mint["编号"]


async def 锁定状态(client, 锁定编号: str) -> str:
    r = await client.get("/api/locks")
    assert r.status == 200
    for row in (await r.json())["列表"]:
        if row["编号"] == 锁定编号:
            return row["状态"]
    raise AssertionError(f"锁定 {锁定编号} 不在名册")
