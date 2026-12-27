import json
import os
import wave
from contextlib import nullcontext
from importlib import import_module
from types import SimpleNamespace as Obj
from unittest.mock import Mock

import pytest
from openai import OpenAI

from meeting import Notes, extract, read_stream, transcribe, verify_sample
from question_02_deadline_evidence import check_deadline


def test_use_done_once():
    preview = []
    events = [
        Obj(type="transcript.text.delta", delta="周五"),
        Obj(type="transcript.text.done", text="周五复测。"),
    ]
    assert read_stream(events, preview.append) == "周五复测。"
    assert preview == ["周五"]


@pytest.mark.parametrize(
    "end", [[], [Obj(type="error")], [Obj(type="transcript.text.done", text=" ")]]
)
def test_no_transcript_from_preview(end):
    with pytest.raises(RuntimeError):
        read_stream([Obj(type="transcript.text.delta", delta="半句"), *end], print)


def test_no_audio_frames(tmp_path):
    path = tmp_path / "empty.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
    client = Mock()
    with pytest.raises(ValueError):
        transcribe(client, path, print)
    assert not client.mock_calls


def test_empty_synthesis_does_not_block_retry(tmp_path, monkeypatch):
    script = import_module("01_make_audio")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(script.shutil, "which", lambda name: "say")

    def write_empty_audio(args, check):
        with wave.open(args[args.index("-o") + 1], "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))

    monkeypatch.setattr(script.subprocess, "run", write_empty_audio)
    with pytest.raises(ValueError, match="没有音频帧"):
        script.main()
    assert not (tmp_path / "out" / "meeting.wav").exists()


def test_blank_input():
    client = Mock()
    with pytest.raises(ValueError):
        extract(client, " ")
    assert not client.mock_calls


@pytest.mark.parametrize("number", ["403", "17", None])
def test_misheard_ticket(number):
    notes = Notes(ticket_number=number, code_text="403", task=None, owner=None)
    with pytest.raises(ValueError, match="工单号"):
        verify_sample("工单时期，登录失败的错误码是403", notes)


@pytest.mark.parametrize(
    "phrase",
    ["第十七号工单", "第 17 号工单", "工单十七", "工单编号是 17"],
    ids=["ordinal", "spaces", "after-label", "number-label"],
)
def test_complete_ticket_number(phrase):
    notes = Notes(ticket_number="17", code_text="401", task=None, owner=None)
    verify_sample(f"{phrase}，错误码是401。", notes)


@pytest.mark.parametrize(
    "phrase",
    [
        "第一千零十七号工单",
        "第 1017 号工单",
        "工单十七万",
        "工单170",
        "第十七号工单和第七十一号工单",
    ],
    ids=["chinese-suffix", "suffix", "chinese-prefix", "prefix", "two-tickets"],
)
def test_reject_partial_or_ambiguous_number(phrase):
    notes = Notes(ticket_number="17", code_text="401", task=None, owner=None)
    with pytest.raises(ValueError, match="工单号无法核实"):
        verify_sample(f"{phrase}，错误码是401。", notes)


@pytest.mark.parametrize("owner", ["小王", ""], ids=["invented", "blank"])
def test_unsupported_owner(owner):
    client = Mock()
    notes = Notes(ticket_number="17", code_text="403", task="周五前复测", owner=owner)
    client.responses.parse.return_value = Obj(
        status="completed", output=[], output_parsed=notes
    )
    with pytest.raises(ValueError):
        extract(client, "工单17，403，周五前复测。")


@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or os.getenv("SKIP_LIVE_TESTS") == "1",
    reason="跳过联调",
)
def test_live_notes():
    notes = extract(OpenAI(), "工单十七，错误码四零三。周五前复测。负责人未确定。")
    assert (
        notes.owner is None
        and notes.code_text == "四零三"
        and notes.ticket_number == "17"
    )


def test_local_transcripts_distinguish_ticket_number(capsys):
    import_module("00_check_transcript").main()
    output = capsys.readouterr().out
    assert output.count("请回听录音") == 1
    assert output.count("找到了工单号 17 的依据") == 1


def test_stream_events_demo(capsys):
    import_module("02b_stream_events").main()
    assert capsys.readouterr().out.splitlines() == ["['周五']", "周五前复测。"]


def test_transcribe_once_prints_without_saving(tmp_path, monkeypatch, capsys):
    script = import_module("01b_transcribe_once")
    monkeypatch.chdir(tmp_path)
    audio = tmp_path / "out" / "meeting.wav"
    audio.parent.mkdir()
    with wave.open(str(audio), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        wav.writeframes(b"\x00\x00" * 160)

    client = Mock()
    create = client.audio.transcriptions.create
    create.return_value = Obj(text="第十七号工单，周五前复测登录。")
    monkeypatch.setattr(script, "OpenAI", lambda: nullcontext(client))
    script.main()

    create.assert_called_once()
    args = create.call_args.kwargs
    assert args["model"] == "gpt-transcribe"
    assert args["languages"] == ["zh"]
    assert not args.get("stream")
    assert os.path.samefile(args["file"].name, audio)
    assert capsys.readouterr().out == "第十七号工单，周五前复测登录。\n"
    assert not (audio.parent / "transcript.txt").exists()


def test_deadline_demo_uses_shared_sample(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    import_module("03b_check_deadline").main([])
    assert capsys.readouterr().out.splitlines() == ["复测登录", "True", "False", "None"]


@pytest.mark.parametrize(
    ("task", "found"), [("周五前复测登录", "True"), (None, "False")], ids=["kept", "null"]
)
def test_deadline_demo_custom_input(tmp_path, task, found, capsys):
    path = tmp_path / "meeting.json"
    notes = Notes(ticket_number="17", code_text="403", task=task, owner=None)
    data = {
        "transcript": "工单17，错误码是403，周五前复测登录。",
        "notes": notes.model_dump(),
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    import_module("03b_check_deadline").main(["--input", str(path)])
    assert capsys.readouterr().out.splitlines() == [str(task), "True", found, "None"]


def test_ticket_number_demo(capsys):
    import_module("03c_check_ticket_number").main()
    assert capsys.readouterr().out.splitlines() == [
        "工单时期 工单号无法核实，请回听录音",
        "第十七号工单 工单号核对通过",
        "第一千零十七号工单 工单号无法核实，请回听录音",
    ]


@pytest.mark.parametrize(
    ("text", "deadline", "expected"),
    [
        ("周五前复测登录", "周五前", True),
        ("复测登录", None, True),
        ("复测登录", "周五前", False),
        ("复测登录", "", False),
        ("复测 登录", " ", False),
    ],
    ids=["literal", "missing", "invented", "empty", "blank"],
)
def test_deadline_evidence(text, deadline, expected):
    assert check_deadline(text, deadline) is expected
