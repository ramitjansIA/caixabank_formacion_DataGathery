"""Reproduce la figura científica a partir del WAV de la sesión."""

from pathlib import Path
import wave

from faster_whisper.feature_extractor import FeatureExtractor
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


folder = Path(__file__).resolve().parent
with wave.open(str(folder / "CALL-001.wav"), "rb") as wav:
    rate = wav.getframerate()
    assert (rate, wav.getnchannels(), wav.getsampwidth()) == (16000, 1, 2)
    samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")

duration = len(samples) / rate
waveform = samples.astype(np.float32) / 32768
extractor = FeatureExtractor(feature_size=80, sampling_rate=rate)
features = extractor(waveform, padding=0)

fig, (signal, spectrum) = plt.subplots(
    2, 1, figsize=(11.5, 4.1), sharex=True, layout="constrained",
    gridspec_kw={"height_ratios": [1, 1.65]},
)
signal.plot(np.arange(len(samples)) / rate, waveform, color="#086d78", linewidth=0.55)
signal.set(ylabel="Amplitud", title="Forma de onda del WAV")
heat = spectrum.imshow(
    features, aspect="auto", origin="lower", cmap="magma",
    extent=(0, features.shape[1] * extractor.hop_length / rate, 0, 80),
)
spectrum.set(xlim=(0, duration), xlabel="Tiempo (s)", ylabel="Bandas Mel",
             title="Representación log-Mel que recibe Whisper")
for axis in (signal, spectrum):
    axis.spines[["top", "right"]].set_visible(False)
    axis.set_xticks(np.arange(0, duration, 2))
    for boundary in (5, 11, 14):
        axis.axvline(boundary, color="#00636b" if axis is signal else "#fff6df",
                     linestyle="--", linewidth=0.8, alpha=0.8)
fig.colorbar(heat, ax=[signal, spectrum], label="Energía log-Mel normalizada", pad=0.02)
fig.savefig(folder / "call-001_logmel.png", dpi=180, facecolor="white")
