"""온톨로지 정의 영속 저장소.

Zep은 온톨로지를 그래프에 저장하지만 되읽는 API가 없고, Graphiti는 아예
호출 인자로만 받는다. 두 백엔드가 같게 동작하도록 정의 원본(JSON)을 여기서
보관하고, 추가/검색 시점에 다시 꺼내 쓴다.

호출자 입장에서는 ``set_ontology`` 한 번으로 끝나는 Zep의 동작이 유지된다.
"""

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_DEFAULT_DIR = Path(__file__).resolve().parents[3] / "uploads" / "graph_ontologies"


class OntologyStore:
    """graph_id별 온톨로지 JSON 저장소."""

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = Path(
            base_dir or os.environ.get("GRAPH_ONTOLOGY_DIR") or _DEFAULT_DIR
        )
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, graph_id: str) -> Path:
        # graph_id는 내부 생성값이지만 경로 조작을 막기 위해 파일명만 취한다.
        safe_id = Path(graph_id).name
        return self.base_dir / f"{safe_id}.json"

    def save(self, graph_id: str, ontology: Dict[str, Any]) -> None:
        path = self._path(graph_id)
        # 쓰다 만 파일이 남지 않도록 임시 파일에 쓰고 교체한다.
        fd, tmp_path = tempfile.mkstemp(dir=str(self.base_dir), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(ontology, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
        except Exception:
            Path(tmp_path).unlink(missing_ok=True)
            raise

    def load(self, graph_id: str) -> Optional[Dict[str, Any]]:
        path = self._path(graph_id)
        if not path.exists():
            return None
        try:
            with path.open(encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            logger.warning(f"온톨로지를 읽지 못했습니다 ({graph_id}): {e}")
            return None

    def delete(self, graph_id: str) -> None:
        self._path(graph_id).unlink(missing_ok=True)
