import ga
import pytest

def test_read_utf8_file_without_modifying_source(tmp_path, monkeypatch):
    # 隔离产品函数使用的已读目录缓存
    monkeypatch.setattr(ga, "_read_dirs", set())

    # 准备两行 UTF-8 正文，末尾带换行
    source = tmp_path / "中文样本.txt"
    source.write_bytes(
        "第一行：你好\n第二行：ABC123\n".encode("utf-8")
    )
    before = source.read_bytes()

    # 调用真实产品函数
    result = ga.file_read(
        str(source),
        show_linenos=False,
    )

    # 检查读取准确
    assert result == "第一行：你好\n第二行：ABC123"

    # 检查源文件字节没有变化
    assert source.read_bytes() == before

@pytest.mark.parametrize(
    "start, expected_line",
    [
        pytest.param(1, "1|第一行", id="first-line"),
        pytest.param(2, "2|第二行", id="middle-line"),
        pytest.param(3, "3|第三行", id="last-line"),
    ],
)
def test_read_one_line_from_requested_position(
    tmp_path,
    monkeypatch,
    start,
    expected_line,
):
    monkeypatch.setattr(ga, "_read_dirs", set())

    source = tmp_path / "three-lines.txt"
    source.write_bytes(
        "第一行\n第二行\n第三行\n".encode("utf-8")
    )
    before = source.read_bytes()

    result = ga.file_read(
        str(source),
        start=start,
        count=1,
        show_linenos=True,
    )

    expected_header = (
        "[FILE] 3 lines"
        " | PARTIAL showing 1; assess need for more\n"
    )

    assert result == expected_header + expected_line
    assert source.read_bytes() == before

@pytest.mark.parametrize(
    "show_linenos, expected",
    [
        pytest.param(False, "", id="without-line-numbers"),
        pytest.param(
            True,
            "[FILE] 0 lines\n",
            id="with-line-numbers",
        ),
    ],
)
def test_read_empty_file(
    tmp_path,
    monkeypatch,
    show_linenos,
    expected,
):
    monkeypatch.setattr(ga, "_read_dirs", set())

    source = tmp_path / "empty.txt"
    source.write_bytes(b"")

    result = ga.file_read(
        str(source),
        show_linenos=show_linenos,
    )

    assert result == expected
    assert source.read_bytes() == b""


def test_read_missing_file_returns_error_without_creating_file(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(ga, "_read_dirs", set())

    # 缺失文件会触发候选文件搜索。
    # 本场景只验证没有候选结果时的错误反馈。
    monkeypatch.setattr(
        ga,
        "_scan_files",
        lambda directory: iter(()),
    )

    source = tmp_path / "missing.txt"
    assert not source.exists()

    result = ga.file_read(
        str(source),
        show_linenos=False,
    )

    assert result == f"Error: File not found: {source}"
    assert not source.exists()