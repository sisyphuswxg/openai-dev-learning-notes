"""非流式转写教学录音。调用一次转写接口，只打印全文。"""

from pathlib import Path

from openai import OpenAI

from meeting import validate_wav


def main():
    path = Path("out/meeting.wav")
    validate_wav(path)
    with OpenAI() as client, path.open("rb") as audio:
        transcript = client.audio.transcriptions.create(
            model="gpt-transcribe", file=audio, languages=["zh"]
        )
    print(transcript.text)


if __name__ == "__main__":
    main()
