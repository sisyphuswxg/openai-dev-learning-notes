import base64
import os
from contextlib import nullcontext
from importlib import import_module
from io import BytesIO
from types import SimpleNamespace as Obj
from unittest.mock import Mock

import pytest
from icon import final_image, save_png, tool_image, validate_png
from openai import OpenAI
from PIL import Image

generate_mod = import_module("01_generate")
previews_mod = import_module("01b_previews")
edit_mod = import_module("02_edit")
tool_mod = import_module("03_tool")


def png(size=1024, color="navy"):
    data = BytesIO()
    Image.new("RGB", (size, size), color).save(data, "PNG")
    return base64.b64encode(data.getvalue()).decode()


def jpeg(size=1024):
    data = BytesIO()
    Image.new("RGB", (size, size), "navy").save(data, "JPEG")
    return base64.b64encode(data.getvalue()).decode()


@pytest.mark.parametrize("prefix", ["image_generation", "image_edit"])
@pytest.mark.parametrize("preview_count", [0, 1, 2])
def test_preview_optional(prefix, preview_count):
    events = [
        Obj(type=prefix + ".partial_image", b64_json=f"草稿{i}")
        for i in range(preview_count)
    ]
    events.append(Obj(type=prefix + ".completed", b64_json="终稿"))
    assert final_image(events, prefix) == "终稿"


def test_duplicate_final_is_rejected():
    done = Obj(type="image_edit.completed", b64_json="终稿")
    with pytest.raises(RuntimeError, match="异常图片事件"):
        final_image([done, done], "image_edit")


@pytest.mark.parametrize(
    "kind", ["image_generation.partial_image", "image_edit.completed", "error"]
)
def test_no_success(kind):
    with pytest.raises(RuntimeError):
        final_image([Obj(type=kind, b64_json="草稿")], "image_generation")


@pytest.mark.parametrize(
    "encoded",
    ["!", "YWJj", jpeg(), png(12)],
    ids=["invalid-base64", "not-png", "jpeg-as-png", "wrong-size"],
)
def test_invalid_image_writes_nothing(tmp_path, encoded):
    path = tmp_path / "bad.png"
    with pytest.raises((ValueError, OSError)):
        save_png(encoded, path)
    assert not path.exists()


def test_protect_source(tmp_path):
    client = Mock()
    source = tmp_path / "source.png"
    save_png(png(), source)
    before = source.read_bytes()
    with pytest.raises(FileExistsError):
        edit_mod.edit(client, source, source)
    assert not client.mock_calls and source.read_bytes() == before


@pytest.mark.parametrize(
    "raw",
    [b"not-a-png", base64.b64decode(jpeg()), base64.b64decode(png(64))],
    ids=["broken", "jpeg-as-png", "wrong-size"],
)
def test_edit_rejects_invalid_source_before_sending(tmp_path, raw):
    client = Mock()
    source = tmp_path / "bad-source.png"
    source.write_bytes(raw)
    target = tmp_path / "mint.png"
    with pytest.raises((ValueError, OSError)):
        edit_mod.edit(client, source, target)
    assert not client.mock_calls and not target.exists()


def test_generate_writes_new_file_and_refuses_overwrite(tmp_path):
    client = Mock()
    image_b64 = png()
    events = [
        Obj(type="image_generation.partial_image", b64_json="预览"),
        Obj(type="image_generation.completed", b64_json=image_b64),
    ]
    client.images.generate.return_value = nullcontext(events)
    target = tmp_path / "diary.png"

    generate_mod.generate(client, target)
    assert target.read_bytes() == base64.b64decode(image_b64)
    client.images.generate.assert_called_once()

    client.reset_mock()
    with pytest.raises(FileExistsError):
        generate_mod.generate(client, target)
    client.images.generate.assert_not_called()


@pytest.mark.parametrize("preview_count", [0, 1, 3])
def test_previews_saved_as_they_arrive(tmp_path, preview_count):
    client = Mock()
    output = tmp_path / "previews"
    final = png(color="navy")

    def events():
        for i, color in enumerate(["red", "orange", "teal"][:preview_count]):
            encoded = png(color=color)
            yield Obj(
                type="image_generation.partial_image",
                partial_image_index=i,
                b64_json=encoded,
            )
            # 下一条事件抵达之前，这张预览就应当能打开。
            saved = output / f"preview-{i}.png"
            assert saved.read_bytes() == base64.b64decode(encoded)
        yield Obj(type="image_generation.completed", b64_json=final)

    client.images.generate.return_value = nullcontext(events())
    previews_mod.generate(client, str(output))
    client.images.generate.assert_called_once()
    args = client.images.generate.call_args.kwargs
    assert args["stream"] is True and args["partial_images"] == 3
    assert len(list(output.glob("preview-*.png"))) == preview_count
    assert (output / "final.png").read_bytes() == base64.b64decode(final)


@pytest.mark.parametrize("final_count", [0, 2], ids=["missing", "duplicate"])
def test_previews_survive_invalid_final(tmp_path, final_count):
    client = Mock()
    output = tmp_path / "previews"
    preview = Obj(
        type="image_generation.partial_image", partial_image_index=0, b64_json=png()
    )
    done = Obj(type="image_generation.completed", b64_json=png(color="teal"))
    client.images.generate.return_value = nullcontext([preview] + [done] * final_count)

    with pytest.raises(RuntimeError):
        previews_mod.generate(client, output)
    assert (output / "preview-0.png").read_bytes() == base64.b64decode(preview.b64_json)
    assert not (output / "final.png").exists()

    client.reset_mock()
    with pytest.raises(FileExistsError):
        previews_mod.generate(client, output)
    client.images.generate.assert_not_called()


def test_edit_writes_new_file_and_preserves_source(tmp_path, capsys):
    client = Mock()
    source = tmp_path / "diary.png"
    target = tmp_path / "mint.png"
    save_png(png(color="navy"), source)
    before = source.read_bytes()
    edited_b64 = png(color="teal")
    events = [
        Obj(type="image_edit.partial_image", b64_json="预览"),
        Obj(type="image_edit.completed", b64_json=edited_b64),
    ]
    client.images.edit.return_value = nullcontext(events)

    edit_mod.edit(client, source, target)
    output = capsys.readouterr().out
    assert source.read_bytes() == before
    assert target.read_bytes() == base64.b64decode(edited_b64)
    assert "原文件未变 True" in output


def test_tool_draw_in_chat_writes_new_file_and_refuses_overwrite(tmp_path):
    client = Mock()
    image_b64 = png(color="midnightblue")
    client.responses.create.return_value = Obj(
        status="completed",
        output=[
            Obj(type="message"),
            Obj(type="image_generation_call", status="completed", result=image_b64),
        ],
    )
    target = tmp_path / "chat.png"

    tool_mod.draw_in_chat(client, target)
    assert target.read_bytes() == base64.b64decode(image_b64)
    client.responses.create.assert_called_once()

    client.reset_mock()
    with pytest.raises(FileExistsError):
        tool_mod.draw_in_chat(client, target)
    client.responses.create.assert_not_called()


@pytest.mark.parametrize(
    "reply",
    [
        Obj(status="incomplete", output=[]),
        Obj(status="completed", output=[Obj(type="message")]),
        Obj(
            status="completed",
            output=[
                Obj(type="image_generation_call", status="completed", result="图1"),
                Obj(type="image_generation_call", status="completed", result="图2"),
            ],
        ),
        Obj(
            status="completed",
            output=[Obj(type="image_generation_call", status="failed", result="图")],
        ),
        Obj(
            status="completed",
            output=[Obj(type="image_generation_call", status="completed", result="")],
        ),
    ],
    ids=[
        "response-incomplete",
        "no-image-call",
        "two-image-calls",
        "call-failed",
        "empty-result",
    ],
)
def test_tool_rejects_invalid_responses(reply):
    with pytest.raises(RuntimeError):
        tool_image(reply)


def test_tool_requires_result():
    reply = Obj(
        status="completed",
        output=[
            Obj(type="message"),
            Obj(type="image_generation_call", result="图", status="completed"),
        ],
    )
    assert tool_image(reply) == "图"


@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="跳过联调",
)
def test_live_images(tmp_path):
    client = OpenAI()
    first, second, third = [
        tmp_path / f"{name}.png" for name in ("diary", "mint", "chat")
    ]
    generate_mod.generate(client, first)
    before = first.read_bytes()
    edit_mod.edit(client, first, second)
    assert first.read_bytes() == before != second.read_bytes()
    tool_mod.draw_in_chat(client, third)
    for path in [first, second, third]:
        validate_png(path.read_bytes())


def test_simulated_image_selection(capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    import_module("00_image_events").main()
    output = capsys.readouterr().out
    assert output.count("选中 最终图片") == 2
    assert output.count("不保存") == 1
    assert not list(tmp_path.iterdir())
