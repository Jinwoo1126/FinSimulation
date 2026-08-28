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
        if not cls.LLM_API_KEY:
            errors.append("LLM_API_KEY가 설정되지 않았습니다.")
        if not cls.ZEP_API_KEY:
            errors.append("ZEP_API_KEY가 설정되지 않았습니다.")
        return errors
