"""
설정 관리
프로젝트 루트의 `.env` 파일에서 설정을 통합 로드합니다.
"""

import os
from dotenv import load_dotenv

# 프로젝트 루트의 `.env` 파일 로드
# 경로: MiroFish/.env (backend/app/config.py 기준 상대 경로)
project_root_env = os.path.join(os.path.dirname(__file__), '../../.env')

if os.path.exists(project_root_env):
    load_dotenv(project_root_env, override=True)
else:
    # 루트에 `.env`가 없으면 시스템 환경 변수를 사용(운영 환경용)
    load_dotenv(override=True)


class Config:
    """Flask 설정 클래스"""
    
    # Flask 설정
    SECRET_KEY = os.environ.get('SECRET_KEY', 'mirofish-secret-key')
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    REGISTER_LEGACY_BLUEPRINTS = True
    
    # JSON 설정 - ASCII 이스케이프 비활성화(문자가 `\\uXXXX` 대신 그대로 표시)
    JSON_AS_ASCII = False
    
    # LLM 설정(OpenAI 형식으로 통일)
    LLM_API_KEY = os.environ.get('LLM_API_KEY')
    LLM_BASE_URL = os.environ.get('LLM_BASE_URL', 'https://api.openai.com/v1')
    LLM_MODEL_NAME = os.environ.get('LLM_MODEL_NAME', 'gpt-4o-mini')
    LLM_MAX_TOKENS = int(os.environ.get('LLM_MAX_TOKENS', 131072))
    # 추론 모델용. 값이 있을 때만 요청에 실어 보낸다.
    # 로컬 Ollama의 qwen3.6 등은 'none'으로 thinking을 꺼야 max_tokens를
    # 사고 과정에 전부 소진하고 content를 비워 보내는 일을 막을 수 있다.
    LLM_REASONING_EFFORT = os.environ.get('LLM_REASONING_EFFORT', '')
    # oMLX처럼 reasoning_effort를 무시하는 백엔드용. 채팅 템플릿 인자로
    # thinking을 꺼서, 모델이 사고 과정에만 토큰을 쓰고 본문을 비워 보내는 것을 막는다.
    LLM_DISABLE_THINKING = os.environ.get(
        'LLM_DISABLE_THINKING', 'true'
    ).strip().lower() in ('1', 'true', 'yes', 'on')

    # HTTP 커넥션 설정. 로컬 추론 서버가 유휴 커넥션을 닫아버리는 탓에
    # keep-alive 재사용이 요청 유실로 이어지는 것을 막기 위한 값들이다.
    # keepalive_expiry는 서버의 유휴 종료 시간보다 짧아야 한다.
    LLM_KEEPALIVE_EXPIRY = float(os.environ.get('LLM_KEEPALIVE_EXPIRY', 15.0))
    LLM_MAX_CONNECTIONS = int(os.environ.get('LLM_MAX_CONNECTIONS', 8))
    # 단건 생성이 200초를 넘긴 사례가 있어 넉넉히 잡되 무한 대기는 막는다.
    LLM_READ_TIMEOUT = float(os.environ.get('LLM_READ_TIMEOUT', 1800.0))
    LLM_MAX_RETRIES = int(os.environ.get('LLM_MAX_RETRIES', 2))

    # OpenRouter 설정
    # OPENROUTER_API_KEY가 있으면 로컬 추론 서버(oMLX/Ollama) 대신 OpenRouter를
    # 사용한다. finverse와 같은 키·모델을 공유하기 위한 경로다.
    OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY', '').strip()
    OPENROUTER_BASE_URL = os.environ.get(
        'OPENROUTER_BASE_URL', 'https://openrouter.ai/api/v1'
    ).strip()
    # finverse는 MiroFish용 모델을 MIROFISH_LLM_MODEL로도 지정한다.
    OPENROUTER_MODEL = (
        os.environ.get('OPENROUTER_MODEL', '').strip()
        or os.environ.get('MIROFISH_LLM_MODEL', '').strip()
    )
    # 앞 모델이 실패하면(레이트리밋, 빈 응답 등) 순서대로 재시도한다.
    OPENROUTER_FALLBACK_MODELS = [
        name.strip()
        for name in os.environ.get('OPENROUTER_FALLBACK_MODELS', '').split(',')
        if name.strip()
    ]
    # 원격 모델은 컨텍스트 한도가 로컬보다 훨씬 작다. LLM_MAX_TOKENS(131072)를
    # 그대로 보내면 대부분의 모델이 400으로 거절한다.
    # OpenRouter는 같은 모델도 여러 프로바이더에 분산 라우팅한다. 기본 라우팅은
    # 처리량 편차가 극심해서(측정: OpenInference 11.7 tok/s ↔ Baidu 204.7 tok/s)
    # 같은 요청이 6초에 끝나기도, 340초가 걸리기도 한다. 처리량 기준으로 고정한다.
    # 빈 문자열을 넣으면 OpenRouter 기본 라우팅을 사용한다.
    OPENROUTER_PROVIDER_SORT = os.environ.get('OPENROUTER_PROVIDER_SORT', 'throughput').strip()
    OPENROUTER_MAX_TOKENS = int(os.environ.get('OPENROUTER_MAX_TOKENS', 8192))
    OPENROUTER_READ_TIMEOUT = float(os.environ.get('OPENROUTER_READ_TIMEOUT', 180.0))
    OPENROUTER_MAX_RETRIES = int(os.environ.get('OPENROUTER_MAX_RETRIES', 2))
    # OpenRouter 대시보드 노출용 식별 헤더(선택).
    OPENROUTER_APP_URL = os.environ.get('OPENROUTER_APP_URL', 'https://finverse.local').strip()
    OPENROUTER_APP_TITLE = os.environ.get('OPENROUTER_APP_TITLE', 'FINVERSE Simulation').strip()

    @classmethod
    def use_openrouter(cls) -> bool:
        """OpenRouter 경로를 사용할지 여부."""
        return bool(cls.OPENROUTER_API_KEY)

    # Zep 설정
    ZEP_API_KEY = os.environ.get('ZEP_API_KEY')
    
    # 파일 업로드 설정
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '../uploads')
    ALLOWED_EXTENSIONS = {'pdf', 'md', 'txt', 'markdown'}
    
    # 텍스트 처리 설정
    DEFAULT_CHUNK_SIZE = 500  # 기본 청크 크기
    DEFAULT_CHUNK_OVERLAP = 50  # 기본 청크 겹침 크기
    
    # OASIS 시뮬레이션 설정
    OASIS_DEFAULT_MAX_ROUNDS = int(os.environ.get('OASIS_DEFAULT_MAX_ROUNDS', '10'))
    OASIS_SIMULATION_DATA_DIR = os.path.join(os.path.dirname(__file__), '../uploads/simulations')
    PAPER_TRADING_DATA_DIR = os.path.join(os.path.dirname(__file__), '../uploads/paper_games')
    FINVERSE_DATABASE_URL = os.environ.get('FINVERSE_DATABASE_URL', '')
    
    # OASIS 플랫폼별 사용 가능 액션
    OASIS_TWITTER_ACTIONS = [
        'CREATE_POST', 'LIKE_POST', 'REPOST', 'FOLLOW', 'DO_NOTHING', 'QUOTE_POST'
    ]
    OASIS_REDDIT_ACTIONS = [
        'LIKE_POST', 'DISLIKE_POST', 'CREATE_POST', 'CREATE_COMMENT',
        'LIKE_COMMENT', 'DISLIKE_COMMENT', 'SEARCH_POSTS', 'SEARCH_USER',
        'TREND', 'REFRESH', 'DO_NOTHING', 'FOLLOW', 'MUTE'
    ]
    
    # Report Agent 설정
    REPORT_AGENT_MAX_TOOL_CALLS = int(os.environ.get('REPORT_AGENT_MAX_TOOL_CALLS', '5'))
    REPORT_AGENT_MAX_REFLECTION_ROUNDS = int(os.environ.get('REPORT_AGENT_MAX_REFLECTION_ROUNDS', '2'))
    REPORT_AGENT_TEMPERATURE = float(os.environ.get('REPORT_AGENT_TEMPERATURE', '0.5'))
    
    @classmethod
    def validate(cls):
        """필수 설정 검증"""
        errors = []
        # OpenRouter를 쓰는 경우 로컬 추론용 LLM_API_KEY는 필요 없다.
        if not cls.OPENROUTER_API_KEY and not cls.LLM_API_KEY:
            errors.append("OPENROUTER_API_KEY 또는 LLM_API_KEY가 설정되지 않았습니다.")
        if cls.OPENROUTER_API_KEY and not cls.OPENROUTER_MODEL:
            errors.append("OPENROUTER_MODEL(또는 MIROFISH_LLM_MODEL)이 설정되지 않았습니다.")
        if not cls.ZEP_API_KEY:
            errors.append("ZEP_API_KEY가 설정되지 않았습니다.")
        return errors
