"""Testler için sahte OpenAI uyumlu sağlayıcı."""
import json

import httpx

from app.config import Ayarlar
from app.llm import LLMIstemcisi


def ayar(**kw) -> Ayarlar:
    temel = dict(llm_api_key="test-anahtar", llm_model_guclu="guclu-m", llm_model_ucuz="ucuz-m",
                 llm_base_url="https://sahte/v1", max_paralel_cagri=3)
    temel.update(kw)
    return Ayarlar(_env_file=None, **temel)


def mesaj(icerik=None, tool_calls=None) -> httpx.Response:
    m = {"role": "assistant", "content": icerik}
    if tool_calls:
        m["tool_calls"] = tool_calls
    return httpx.Response(200, json={"choices": [{"message": m}]})


def json_mesaj(veri) -> httpx.Response:
    return mesaj(json.dumps(veri, ensure_ascii=False))


def istemci(isleyici, **kw) -> LLMIstemcisi:
    return LLMIstemcisi(ayar(**kw), transport=httpx.MockTransport(isleyici), taban_bekleme=0.001)


def govde(istek: httpx.Request) -> dict:
    return json.loads(istek.content)


class Olaylar(list):
    async def __call__(self, olay):
        self.append(olay)
