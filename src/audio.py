import re
import subprocess
import wave

import numpy as np

from timing import ASSETS, BUILD, CHUNKS, DURATION

RATE = 48000
VOICE_LUFS = -19
MUSIC_LUFS = -36
FADE = 3.4
VOICE = BUILD / "voice.wav"
MIX = BUILD / "mix.wav"


def decode(path):
    mono = ["-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"]
    command = ["ffmpeg", "-loglevel", "error", "-i", path, *mono]
    samples = subprocess.run(command, capture_output=True, check=True).stdout
    return np.frombuffer(samples, np.int16) / 32768


def loudness(path, seconds):
    measure = ["-af", "ebur128", "-f", "null", "-"]
    command = ["ffmpeg", "-hide_banner", "-nostats", "-t", str(seconds), "-i", path, *measure]
    report = subprocess.run(command, capture_output=True, text=True, check=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+)", report)[-1])


def place_voice():
    recording = decode(ASSETS / "voice.mp3")
    film = np.zeros(int(DURATION * RATE))
    fade = int(0.012 * RATE)
    for chunk in CHUNKS:
        cut_in, cut_out = chunk["cut"]
        clip = recording[int(cut_in * RATE) : int(cut_out * RATE)].copy()
        clip[:fade] *= np.linspace(0, 1, fade)
        clip[-fade * 2 :] *= np.linspace(1, 0, fade * 2)
        start = int((chunk["film_start"] - (chunk["words"][0][1] - cut_in)) * RATE)
        film[start : start + len(clip)] += clip
    with wave.open(str(VOICE), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((film * 32767).astype(np.int16).tobytes())


def mix_music():
    music = ASSETS / "first-snow.mp3"
    voice_gain = VOICE_LUFS - loudness(VOICE, DURATION)
    music_gain = MUSIC_LUFS - loudness(music, DURATION)
    filters = (
        f"[0]volume={voice_gain:.1f}dB,aresample=192000,"
        "alimiter=limit=0.80:attack=4:release=60:level=0,"
        f"aresample={RATE},pan=stereo|c0=c0|c1=c0[voice];"
        f"[1]atrim=0:{DURATION:.6f},aresample={RATE},volume={music_gain:.1f}dB,"
        f"afade=t=in:d=1.5,afade=t=out:st={DURATION - FADE - 0.1:.6f}:d={FADE}[music];"
        "[voice][music]amix=inputs=2:normalize=0:duration=first"
    )
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", VOICE, "-i", music]
    subprocess.run([*command, "-filter_complex", filters, "-c:a", "pcm_s16le", MIX], check=True)


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    place_voice()
    mix_music()
