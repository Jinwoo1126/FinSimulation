"""로컬 개발용 진입점 - 페이퍼 트레이딩 API만 실행합니다.

`run.py`는 레거시 블루프린트(simulation/report/graph)까지 등록하기 때문에
Zep·OASIS 계열 무거운 의존성이 모두 필요합니다. finverse가 호출하는 것은
`/api/paper-trading/*` 뿐이므로, 로컬에서는 이 진입점으로 가볍게 띄웁니다.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.config import Config


class LocalPaperConfig(Config):
    """페이퍼 트레이딩 전용 설정. LLM/Zep 키 검증을 요구하지 않습니다."""

    DEBUG = os.environ.get("FLASK_DEBUG", "True").lower() == "true"
    REGISTER_LEGACY_BLUEPRINTS = False


def main():
    app = create_app(LocalPaperConfig)
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", 5055))
    app.run(host=host, port=port, debug=LocalPaperConfig.DEBUG, threaded=True)


if __name__ == "__main__":
    main()
