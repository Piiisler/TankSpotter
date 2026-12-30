import json

from custom_components.tankspotter.const import DOMAIN


async def ws(client, **msg):
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def test_card(hass, manual, hass_ws_client):
    c = await hass_ws_client(hass)
    assert (await ws(c, type="tankspotter/subscribe"))["success"]
    d = (await c.receive_json())["event"]
    assert d["name"] == "Tank" and d["manual"] and 0 < d["percent"] < 80 and d["fills"][0]["id"] == "start"
    assert d["curve"][0][1] == 80 and d["path"][-1][1] <= 30 and list(d["months"]) == ["2031-01"]
    json.dumps(d, allow_nan=False)

    async def do(**msg):
        """Answer and news arrive in any order."""
        await c.send_json_auto_id(msg)
        first = await c.receive_json()
        if first["type"] == "result" and not first["success"]:
            return first["error"]["code"], None
        second = await c.receive_json()
        return "ok", (first if first["type"] == "event" else second)["event"]

    ok, d = await do(type="tankspotter/fill", time="2031-01-18 09:00:00", liters=300, percent=85, cost=210)
    assert ok == "ok" and len(d["fills"]) == 2 and not d["fills"][0]["read"] and 1000 < d["fills"][0]["meter"] < 1100
    new = d["fills"][0]["id"]
    ok, d = await do(type="tankspotter/fill", fill_id=new, time="2031-01-18 09:00:00", liters=310, percent=85)
    assert d["fills"][0]["liters"] == 310 and len(d["fills"]) == 2
    assert (await do(type="tankspotter/meter", value=5))[0] == "meter_order"
    ok, d = await do(type="tankspotter/meter", value=1101.5)
    assert d["meter"][1] == 1101.5
    ok, d = await do(type="tankspotter/costs", prices={"2031-01-01": 0.1}, extras={"2031": {"power": 100}})
    assert d["price"] == 0.1 and d["months"]["2031-01"]["cost"] > 0
    assert (await do(type="tankspotter/costs", prices={"x": 1}, extras={}))[0] == "invalid_format"
    ok, d = await do(type="tankspotter/delete", fill_id=new)
    assert len(d["fills"]) == 1
    assert (await do(type="tankspotter/delete", fill_id="start"))[0] == "last_fill"


async def test_only_admins_may_write(hass, manual, hass_ws_client, hass_read_only_access_token):
    c = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await ws(c, type="tankspotter/subscribe"))["success"]
    await c.receive_json()
    assert (await ws(c, type="tankspotter/meter", value=1200))["error"]["code"] == "unauthorized"


async def test_not_ready(hass, manual, hass_ws_client):
    await hass.config_entries.async_unload(manual.entry_id)
    c = await hass_ws_client(hass)
    assert (await ws(c, type="tankspotter/subscribe"))["error"]["code"] == "not_loaded"
    assert DOMAIN in hass.data
