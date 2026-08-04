"""시뮬레이션 스크립트용 camel 모델 생성 헬퍼.

시뮬레이션은 백엔드 API와 별개의 프로세스로 돌고, LLM 호출도
app.utils.llm_client 가 아니라 camel 의 ModelFactory 를 직접 쓴다.
그래서 API 쪽에 적용한 설정이 시뮬레이션에는 전혀 반영되지 않는다.
같은 설정을 여기에서 한 번에 적용한다.

여기서 다루는 문제는 두 가지다.

1) 죽은 keep-alive 커넥션 재사용
   로컬 추론 서버(oMLX 등)는 유휴 커넥션을 서버 쪽에서 닫는다. 클라이언트가
   그 사실을 모른 채 재사용하면 요청이 유실되고, 응답이 오지 않아 타임아웃까지
   매달린 뒤 재시도를 반복한다. 실제로 시뮬레이션이 이 문제로 라운드 중간에
   수십 분씩 멈춘 적이 있다. 유휴 커넥션을 서버보다 먼저 정리해 재사용을 막는다.

2) 추론 모델의 thinking
   thinking 이 켜져 있으면 토큰을 사고 과정에 쓰느라 느려지고, 심하면 본문을
   비운 채 응답한다. 끄는 방식은 백엔드마다 다르며 둘 다 요청 파라미터라
   서버 설정 없이 호출하는 쪽에서 제어할 수 있다.
     - reasoning_effort                    : Ollama 가 인식
     - chat_template_kwargs.enable_thinking : oMLX 가 인식
   인식하지 못하는 쪽은 조용히 무시하므로 함께 보내도 무방하다.

app.config.Config 와 같은 환경변수를 읽으므로 .env 한 곳에서 함께 관리된다.
"""

import os
from typing import Any, Dict, Optional

import httpx
from camel.models import ModelFactory
from camel.configs import ChatGPTConfig
from camel.types import ModelPlatformType


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def build_model_config() -> Dict[str, Any]:
    """camel 에 넘길 요청 파라미터를 만든다.

    camel 은 model_config_dict 가 None 이면 ChatGPTConfig 기본값을 쓴다.
    기존 동작을 그대로 유지하기 위해 그 기본값에서 출발해 필요한 것만 덧붙인다.
    """
    config: Dict[str, Any] = ChatGPTConfig().as_dict()

    max_tokens = _env_int("LLM_MAX_TOKENS", 0)
    if max_tokens > 0:
        config["max_tokens"] = max_tokens

    reasoning_effort = os.environ.get("LLM_REASONING_EFFORT", "").strip()
    if reasoning_effort:
        config["reasoning_effort"] = reasoning_effort

    if _env_bool("LLM_DISABLE_THINKING", True):
        extra_body = dict(config.get("extra_body") or {})
        chat_template_kwargs = dict(extra_body.get("chat_template_kwargs") or {})
        chat_template_kwargs["enable_thinking"] = False
        extra_body["chat_template_kwargs"] = chat_template_kwargs
        config["extra_body"] = extra_body

    return config


def build_limits() -> httpx.Limits:
    """유휴 커넥션을 짧게 끊는 커넥션 풀 설정."""
    max_connections = _env_int("LLM_MAX_CONNECTIONS", 8)
    return httpx.Limits(
        max_connections=max_connections,
        max_keepalive_connections=max_connections,
        keepalive_expiry=_env_float("LLM_KEEPALIVE_EXPIRY", 15.0),
    )


def create_chat_model(
    model_type: str,
    api_key: Optional[str] = None,
    url: Optional[str] = None,
):
    """공통 설정이 적용된 camel 모델 백엔드를 만든다."""
    model = ModelFactory.create(
        model_platform=ModelPlatformType.OPENAI,
        model_type=model_type,
        model_config_dict=build_model_config(),
        api_key=api_key,
        url=url,
        # camel 기본 타임아웃은 180초라 로컬 추론에는 너무 짧다.
        timeout=_env_float("LLM_READ_TIMEOUT", 1800.0),
        max_retries=_env_int("LLM_MAX_RETRIES", 2),
    )

    # camel 은 동기/비동기 클라이언트를 같은 kwargs 로 함께 만들기 때문에
    # http_client 를 생성 인자로 넘길 수 없다(동기용 httpx.Client 를 비동기
    # 클라이언트가 거부한다). 만들어진 뒤에 각각 맞는 타입으로 교체한다.
    from openai import AsyncOpenAI, OpenAI

    # max_retries 는 ModelFactory 가 camel 모델로 전달하지 않아 기본값 3이 남는다.
    # 재시도는 지연 시간에 그대로 곱해지므로 환경변수 값을 직접 쓴다.
    limits = build_limits()
    common = dict(
        base_url=model._url,
        api_key=model._api_key,
        timeout=model._timeout,
        max_retries=_env_int("LLM_MAX_RETRIES", 2),
    )
    model._client = OpenAI(http_client=httpx.Client(limits=limits), **common)
    model._async_client = AsyncOpenAI(
        http_client=httpx.AsyncClient(limits=limits), **common
    )
    return model
