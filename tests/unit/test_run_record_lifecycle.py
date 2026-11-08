import json
import runpy
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_navigation_failure_is_recorded(tmp_path, monkeypatch):
    project_root = Path(__file__).resolve().parents[2]
    source_file = (
        project_root / "tests" / "e2e" / "test_real_file_task.py"
    )

    namespace = runpy.run_path(str(source_file))
    run_test = namespace["test_real_model_creates_utf8_file"]

    # 将真实函数计算出的报告目录放到临时工作区
    monkeypatch.setitem(
        run_test.__globals__,
        "__file__",
        str(tmp_path / "tests" / "e2e" / "test_real_file_task.py"),
    )

    events = []

    def fail_navigation(*args, **kwargs):
        raise RuntimeError("离线模拟：页面无法打开")

    fake_page = SimpleNamespace(
        goto=fail_navigation,
        screenshot=lambda **kwargs: events.append("screenshot"),
    )

    fake_context = SimpleNamespace(
        tracing=SimpleNamespace(
            start=lambda **kwargs: None,
            stop=lambda **kwargs: events.append("trace_stopped"),
        ),
        new_page=lambda: fake_page,
    )

    fake_browser = SimpleNamespace(
        new_context=lambda: fake_context,
        close=lambda: events.append("browser_closed"),
    )

    fake_playwright = SimpleNamespace(
        chromium=SimpleNamespace(
            launch=lambda **kwargs: fake_browser,
        )
    )

    fake_api = SimpleNamespace(
        sync_playwright=lambda: nullcontext(fake_playwright),
    )

    # 让真实测试函数取得假 API，而不是实际 Playwright
    monkeypatch.setattr(
        namespace["pytest"],
        "importorskip",
        lambda *args, **kwargs: fake_api,
    )

    with pytest.raises(
        RuntimeError,
        match="离线模拟：页面无法打开",
    ):
        run_test()

    record_files = list(
        (tmp_path / "reports" / "e2e").glob("*/result.json")
    )
    assert len(record_files) == 1

    record = json.loads(
        record_files[0].read_text(encoding="utf-8")
    )

    assert record["status"] == "failed"
    assert record["error"] == {
        "type": "RuntimeError",
        "message": "离线模拟：页面无法打开",
    }
    assert record["content_matches"] is None
    assert record["duration_seconds"] >= 0
    assert record["cleanup_errors"] == []

    assert "trace_stopped" in events
    assert "browser_closed" in events


def test_success_is_recorded(tmp_path, monkeypatch):
    project_root = Path(__file__).resolve().parents[2]
    source_file = (
        project_root / "tests" / "e2e" / "test_real_file_task.py"
    )

    namespace = runpy.run_path(str(source_file))
    run_test = namespace["test_real_model_creates_utf8_file"]

    monkeypatch.setitem(
        run_test.__globals__,
        "__file__",
        str(tmp_path / "tests" / "e2e" / "test_real_file_task.py"),
    )

    events = []
    submitted = {}

    def fill_task(text):
        submitted["task"] = text

    def submit_task(key):
        assert key == "Enter"

        lines = submitted["task"].splitlines()
        target = Path(lines[0].removeprefix("请仅创建文件："))
        expected_content = lines[2]

        target.write_text(expected_content, encoding="utf-8")
        events.append("submitted")

    fake_input = SimpleNamespace(
        fill=fill_task,
        press=submit_task,
    )

    fake_page = SimpleNamespace(
        goto=lambda *args, **kwargs: None,
        get_by_placeholder=lambda *args, **kwargs: fake_input,
        locator=lambda *args, **kwargs: object(),
        screenshot=lambda **kwargs: events.append("screenshot"),
    )

    fake_context = SimpleNamespace(
        tracing=SimpleNamespace(
            start=lambda **kwargs: None,
            stop=lambda **kwargs: events.append("trace_stopped"),
        ),
        new_page=lambda: fake_page,
    )

    fake_browser = SimpleNamespace(
        new_context=lambda: fake_context,
        close=lambda: events.append("browser_closed"),
    )

    fake_playwright = SimpleNamespace(
        chromium=SimpleNamespace(
            launch=lambda **kwargs: fake_browser,
        )
    )

    # 本次只验证记录流程，不验证网页等待机制
    fake_expectation = SimpleNamespace(
        to_be_editable=lambda **kwargs: None,
        to_be_visible=lambda **kwargs: None,
        to_be_hidden=lambda **kwargs: None,
    )

    fake_api = SimpleNamespace(
        sync_playwright=lambda: nullcontext(fake_playwright),
        expect=lambda locator: fake_expectation,
    )

    monkeypatch.setattr(
        namespace["pytest"],
        "importorskip",
        lambda *args, **kwargs: fake_api,
    )

    run_test()

    record_files = list(
        (tmp_path / "reports" / "e2e").glob("*/result.json")
    )
    assert len(record_files) == 1

    record = json.loads(
        record_files[0].read_text(encoding="utf-8")
    )

    assert record["status"] == "passed"
    assert record["content_matches"] is True
    assert record["error"] is None
    assert record["cleanup_errors"] == []
    assert record["duration_seconds"] >= 0

    assert events == [
        "submitted",
        "screenshot",
        "trace_stopped",
        "browser_closed",
    ]