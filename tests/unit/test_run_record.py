import json
import runpy
from pathlib import Path

import pytest


@pytest.fixture
def save_record():
    project_root = Path(__file__).resolve().parents[2]
    source_file = (
        project_root / "tests" / "e2e" / "test_real_file_task.py"
    )

    # 加载文件中的定义，不执行测试函数
    namespace = runpy.run_path(str(source_file))
    return namespace["save_run_record"]


@pytest.mark.parametrize(
    "status, content_matches, error",
    [
        pytest.param(
            "passed",
            True,
            None,
            id="success-record",
        ),
        pytest.param(
            "failed",
            False,
            {
                "type": "AssertionError",
                "message": "文件内容不一致",
            },
            id="failure-record",
        ),
    ],
)
def test_save_run_record(
    tmp_path,
    save_record,
    status,
    content_matches,
    error,
):
    record = {
        "run_id": "offline-demo",
        "status": status,
        "content_matches": content_matches,
        "error": error,
    }

    record_path = save_record(tmp_path, record)

    assert record_path == tmp_path / "result.json"
    assert record_path.is_file()

    saved_text = record_path.read_text(encoding="utf-8")
    loaded = json.loads(saved_text)

    assert loaded == record

    if error is not None:
        assert "文件内容不一致" in saved_text