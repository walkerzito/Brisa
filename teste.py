import asyncio
from unittest.mock import AsyncMock
from thinqconnect.thinq_api import ThinQApi
from brisa import execute, temperatures, CLIENT

async def test():
    api = ThinQApi(None, "teste", "BR", CLIENT)
    api.async_request = AsyncMock(return_value=[
        {"deviceId":"1","deviceInfo":{"deviceType":"DEVICE_AIR_CONDITIONER","alias":"Sala"}},
        {"deviceId":"2","deviceInfo":{"deviceType":"DEVICE_TV"}}])
    assert await execute(api) == [("1","Sala")]
    api.async_request.return_value = {"temperatureInUnits":[{"unit":"F"},{"unit":"C","targetTemperature":23}]}
    for command in ["POWER_ON","POWER_OFF",23]:
        assert temperatures(await execute(api,"1",command))["targetTemperature"] == 23
        calls = api.async_request.call_args_list
        assert calls[-2].kwargs["endpoint"] == "devices/1/control"
        assert calls[-1].kwargs["endpoint"] == "devices/1/state"
        print(calls[-2].kwargs["json"])
asyncio.run(test())
