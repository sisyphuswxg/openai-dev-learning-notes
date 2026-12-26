import base64
import os
from importlib import import_module
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace as Obj
from unittest.mock import Mock

import pytest
from openai import OpenAI
from PIL import Image
from vision import Screen, data_url, inspect_screen

screens = import_module("01_make_screens")
read_crop_mod = import_module("01a_read_crop")
inspect_local_mod = import_module("01b_inspect_local")
compare = import_module("02_compare")


def sample(hide=False):
    buf = BytesIO()
    screens.draw_screen(hide_code=hide).crop(screens.PANEL).save(buf, "PNG")
    return buf.getvalue()


def jpeg_sample():
    buf = BytesIO()
    screens.draw_screen().crop(screens.PANEL).save(buf, "JPEG")
    return buf.getvalue()


def test_cut_and_round_trip():
    raw = sample()
    assert Image.open(BytesIO(raw)).size == (640, 384)
    prefix, value = data_url(raw).split(",")
    assert prefix == "data:image/png;base64"
    assert base64.b64decode(value) == raw and sample(True) != raw


@pytest.mark.parametrize(
    "raw",
    [b"broken", sample()[:50], jpeg_sample()],
    ids=["broken", "truncated-png", "jpeg-as-png"],
)
def test_reject_before_sending(raw):
    client = Mock()
    with pytest.raises((OSError, SyntaxError, ValueError)):
        inspect_screen(client, raw, "high")
    assert not client.mock_calls


def test_read_crop_sends_data_url_with_auto_detail(tmp_path):
    crop_path = tmp_path / "crop.png"
    raw = sample()
    crop_path.write_bytes(raw)
    client = Mock()
    reply = client.responses.create.return_value
    reply.status = "completed"
    reply.output = []
    reply.output_text = "401\n"

    assert read_crop_mod.read_crop(client, crop_path) == "401"
    kwargs = client.responses.create.call_args.kwargs
    assert kwargs["model"] == "gpt-5.4-mini"
    assert kwargs["store"] is False
    image_block = kwargs["input"][0]["content"][1]
    assert image_block["type"] == "input_image"
    assert image_block["detail"] == "auto"
    assert image_block["image_url"].startswith("data:image/png;base64,")


@pytest.mark.parametrize("kind", ["incomplete", "refusal", "blank"])
def test_read_crop_rejects_invalid_reply(tmp_path, kind):
    crop_path = tmp_path / "crop.png"
    crop_path.write_bytes(sample())
    client = Mock()
    reply = client.responses.create.return_value
    reply.status = "incomplete" if kind == "incomplete" else "completed"
    reply.incomplete_details = "max_output_tokens"
    reply.error = None
    reply.output = (
        [Obj(type="message", content=[Obj(type="refusal")])]
        if kind == "refusal"
        else []
    )
    reply.output_text = "   " if kind == "blank" else "401"

    expected = ValueError if kind == "blank" else RuntimeError
    with pytest.raises(expected):
        read_crop_mod.read_crop(client, crop_path)


def test_inspect_local_runs_offline(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    screens.main()
    capsys.readouterr()

    inspect_local_mod.main()
    output = capsys.readouterr().out
    assert "Data URL 前缀: data:image/png;base64" in output
    assert "往返还原完全一致: True" in output
    assert "截断 PNG 本地拦截:" in output
    assert "图片块类型与 detail: input_image high" in output
    assert "原始切块 1920x1440: 2700 块" in output
    assert "原始切块 640x384: 240 块" in output


def test_same_request_and_null():
    client = Mock()
    response = client.responses.create.return_value
    response.status = "completed"
    response.output = []
    response.output_text = '{"ticket":"APP-17","message":"Login failed","code":null}'
    assert inspect_screen(client, sample(True), "high")[2].code is None
    checked = client.responses.input_tokens.count.call_args.kwargs
    client.responses.create.assert_called_once_with(
        **checked, max_output_tokens=256, store=False
    )


@pytest.mark.parametrize("status", ["incomplete", "failed", "refusal"])
def test_invalid_response(status):
    client = Mock()
    response = client.responses.create.return_value
    response.status = "completed" if status == "refusal" else status
    response.output = [Obj(type="message", content=[Obj(type="refusal")])]
    with pytest.raises(RuntimeError):
        inspect_screen(client, sample(), "high")


@pytest.mark.parametrize(
    ("output_text", "usage"),
    [
        ("   ", Obj(input_tokens=400, output_tokens=23)),
        ('{"ticket":"APP-17","message":"Login failed","code":"401"}', None),
    ],
    ids=["blank-text", "missing-usage"],
)
def test_missing_text_or_usage(output_text, usage):
    client = Mock()
    response = client.responses.create.return_value
    response.status = "completed"
    response.output = []
    response.output_text = output_text
    response.usage = usage
    with pytest.raises(ValueError, match="缺少正文或用量"):
        inspect_screen(client, sample(), "high")


@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="跳过联调",
)
def test_live_crop_and_hidden():
    for hidden in [False, True]:
        count, usage, screen = inspect_screen(OpenAI(), sample(hidden), "high")
        assert count == usage.input_tokens > 0
        assert screen == Screen(
            ticket="APP-17", message="Login failed", code=None if hidden else "401"
        )


def test_local_screens_match_the_comparison(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    sample_module = import_module("01_make_screens")
    sample_module.main()
    with (
        Image.open("out/full.png") as full,
        Image.open("out/crop.png") as crop,
        Image.open("out/hidden.png") as hidden,
    ):
        assert crop.size == hidden.size == (640, 384)
        assert full.crop(sample_module.PANEL).tobytes() == crop.tobytes()
        assert crop.tobytes() != hidden.tobytes()


@pytest.mark.parametrize(
    "hidden_code", [None, "401"], ids=["all-match", "other-mismatch"]
)
def test_compare_exports_crop_and_warns_on_other_mismatch(
    tmp_path, monkeypatch, capsys, hidden_code
):
    monkeypatch.chdir(tmp_path)
    screens.main()
    capsys.readouterr()

    results = iter(
        [
            (
                3352,
                Obj(input_tokens=3352, output_tokens=23),
                Screen(ticket="APP-17", message="Login failed", code="401"),
            ),
            (
                3053,
                Obj(input_tokens=3053, output_tokens=23),
                Screen(ticket="APP-17", message="Login failed", code="401"),
            ),
            (
                400,
                Obj(input_tokens=400, output_tokens=23),
                Screen(ticket="APP-17", message="Login failed", code="401"),
            ),
            (
                400,
                Obj(input_tokens=400, output_tokens=23),
                Screen(ticket="APP-17", message="Login failed", code=hidden_code),
            ),
        ]
    )
    monkeypatch.setattr(compare, "OpenAI", Mock)
    monkeypatch.setattr(
        compare, "inspect_screen", lambda client, raw, detail: next(results)
    )

    compare.main()
    output = capsys.readouterr().out
    saved = Screen.model_validate_json(
        Path("out/screen.json").read_text(encoding="utf-8")
    )
    assert saved == Screen(ticket="APP-17", message="Login failed", code="401")
    if hidden_code is None:
        assert "其他组存在误读" not in output
    else:
        assert "其他组存在误读" in output


def test_compare_refuses_export_when_crop_mismatch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    screens.main()

    results = iter(
        [
            (
                3352,
                Obj(input_tokens=3352, output_tokens=23),
                Screen(ticket="APP-17", message="Login failed", code="401"),
            ),
            (
                3053,
                Obj(input_tokens=3053, output_tokens=23),
                Screen(ticket="APP-17", message="Login failed", code="401"),
            ),
            (
                400,
                Obj(input_tokens=400, output_tokens=23),
                Screen(ticket="APP-71", message="Login failed", code="401"),
            ),
            (
                400,
                Obj(input_tokens=400, output_tokens=23),
                Screen(ticket="APP-17", message="Login failed", code=None),
            ),
        ]
    )
    monkeypatch.setattr(compare, "OpenAI", Mock)
    monkeypatch.setattr(
        compare, "inspect_screen", lambda client, raw, detail: next(results)
    )

    with pytest.raises(ValueError, match="不导出"):
        compare.main()
    assert not Path("out/screen.json").exists()
