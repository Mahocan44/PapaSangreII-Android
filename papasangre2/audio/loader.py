"""Decode the original ``.m4a`` assets straight from the game bundle.

The port ships the iOS audio untouched (see PORTING_STATUS.md, Phase B) and
decodes it with PyAV, which bundles FFmpeg's AAC decoder.  Output is verified
bit-identical to the FFmpeg command line decoder.
"""

from __future__ import annotations

import io
import os
import wave
from dataclasses import dataclass
from typing import Callable

import numpy as np

from ..assets import pack

#: Optional platform decoder callback: ``(raw_bytes, path) -> (pcm_bytes, sample_rate, channels)``
_ANDROID_DECODER: Callable[[bytes, str], tuple[bytes, int, int]] | None = None
#: Optional platform duration probe: ``(raw_bytes, path) -> float``
_ANDROID_PROBER: Callable[[bytes, str], float] | None = None


def set_android_decoder(
    decoder: Callable[[bytes, str], tuple[bytes, int, int]] | None,
    prober: Callable[[bytes, str], float] | None = None,
) -> None:
    """Register Android MediaCodec audio decoder so PyAV/FFmpeg is not needed."""
    global _ANDROID_DECODER, _ANDROID_PROBER
    _ANDROID_DECODER = decoder
    _ANDROID_PROBER = prober


@dataclass
class Pcm:
    """Decoded audio ready to hand to OpenAL."""
    samples: np.ndarray          # int16, shape (frames, channels)
    sample_rate: int

    @property
    def channels(self) -> int:
        return int(self.samples.shape[1])

    @property
    def frames(self) -> int:
        return int(self.samples.shape[0])

    @property
    def duration(self) -> float:
        return self.frames / float(self.sample_rate)

    def tobytes(self) -> bytes:
        return self.samples.tobytes()


def to_mono(pcm: Pcm, policy: str = 'average') -> Pcm:
    """Collapse a multi-channel clip to one channel.

    A positioned sound *must* be mono: an HRTF renders one stream into two ears,
    and a stereo buffer bypasses spatialisation entirely.  Most of the original's
    positioned assets ship as stereo, so this runs on 69 of the 88 sounds the
    playlists mark ``spatialized``.

    ``policy`` is ``'average'`` (keeps the content of both channels; 49 of those
    69 are effectively dual-mono so it changes nothing, and the worst measured
    level change on the rest is -3.7 dB) or ``'first'`` (takes channel 0, which
    can never cancel but discards the other channel).  See PORTING_STATUS.md,
    open question 11.
    """
    if pcm.channels == 1:
        return pcm
    if policy == 'first':
        out = pcm.samples[:, :1]
    else:
        acc = pcm.samples.astype(np.int32).mean(axis=1)
        out = np.rint(acc).clip(-32768, 32767).astype(np.int16).reshape(-1, 1)
    return Pcm(np.ascontiguousarray(out), pcm.sample_rate)


def _decode_wav_bytes(raw: bytes) -> Pcm | None:
    """Fast pure-Python decoder for standard 16-bit PCM WAV files."""
    if len(raw) < 12 or raw[:4] != b'RIFF' or raw[8:12] != b'WAVE':
        return None
    try:
        with wave.open(io.BytesIO(raw), 'rb') as wf:
            nch = wf.getnchannels()
            width = wf.getsampwidth()
            rate = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
    except wave.Error:
        return None
    if width == 2:
        flat = np.frombuffer(frames, dtype='<i2').copy()
    elif width == 1:
        u8 = np.frombuffer(frames, dtype=np.uint8).astype(np.int16)
        flat = (u8 - 128) * 256
    else:
        return None
    if flat.size % nch:
        flat = flat[:flat.size - (flat.size % nch)]
    return Pcm(flat.reshape(-1, nch), rate)


def decode(path: str, mono: bool = False, mono_policy: str = 'average') -> Pcm:
    """Decode any supported audio asset to interleaved int16.

    Set ``mono`` for sounds that will be spatialised.  A path inside the
    game data pack is decrypted into memory and decoded from there.
    """
    if _ANDROID_DECODER is not None:
        raw = pack.read_bytes(path)
        pcm = _decode_wav_bytes(raw)
        if pcm is None:
            pcm_bytes, rate, nch = _ANDROID_DECODER(raw, path)
            flat = np.frombuffer(bytes(pcm_bytes), dtype='<i2').copy()
            nch = max(1, int(nch))
            if flat.size % nch:
                flat = flat[:flat.size - (flat.size % nch)]
            pcm = Pcm(flat.reshape(-1, nch), int(rate))
        return to_mono(pcm, mono_policy) if mono else pcm

    try:
        import av                                                # noqa: PLC0415
    except ImportError:
        raw = pack.read_bytes(path)
        pcm = _decode_wav_bytes(raw)
        if pcm is not None:
            return to_mono(pcm, mono_policy) if mono else pcm
        raise

    container = av.open(pack.open_binary(path))
    try:
        stream = container.streams.audio[0]
        ctx = stream.codec_context
        layout = ctx.layout
        rate = ctx.sample_rate
        resampler = av.audio.resampler.AudioResampler(
            format='s16', layout=layout, rate=rate)
        parts: list[np.ndarray] = []
        for frame in container.decode(audio=0):
            for out in resampler.resample(frame):
                parts.append(out.to_ndarray().reshape(-1))
        # flush
        for out in resampler.resample(None):
            parts.append(out.to_ndarray().reshape(-1))
    finally:
        container.close()

    nch = layout.nb_channels
    flat = np.concatenate(parts) if parts else np.zeros(0, dtype=np.int16)
    if flat.size % nch:
        flat = flat[:flat.size - (flat.size % nch)]
    pcm = Pcm(flat.reshape(-1, nch), rate)
    return to_mono(pcm, mono_policy) if mono else pcm


def probe_duration(path: str) -> float:
    if _ANDROID_PROBER is not None:
        raw = pack.read_bytes(path)
        wav = _decode_wav_bytes(raw)
        if wav is not None:
            return wav.duration
        return float(_ANDROID_PROBER(raw, path))
    if _ANDROID_DECODER is not None:
        return decode(path).duration
    import av                                                    # noqa: PLC0415
    container = av.open(pack.open_binary(path))
    try:
        s = container.streams.audio[0]
        if s.duration is not None and s.time_base is not None:
            return float(s.duration * s.time_base)
        if container.duration is not None:
            return container.duration / 1_000_000.0
    finally:
        container.close()
    return 0.0
