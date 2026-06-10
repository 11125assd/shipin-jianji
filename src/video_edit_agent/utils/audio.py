"""音频分析工具"""

import logging
import wave
from pathlib import Path
from typing import Optional

import numpy as np

from .ffmpeg import run_ffmpeg

logger = logging.getLogger(__name__)


class AudioAnalyzer:
    """音频分析器"""

    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        self.ffmpeg = ffmpeg_path

    def extract_audio_data(self, video_path: str | Path, sample_rate: int = 16000) -> tuple[np.ndarray, int]:
        """从视频中提取音频数据"""
        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_wav = f.name

        run_ffmpeg(
            [
                "-i", str(video_path),
                "-vn",
                "-acodec", "pcm_s16le",
                "-ar", str(sample_rate),
                "-ac", "1",
                temp_wav,
            ],
            self.ffmpeg,
        )

        with wave.open(temp_wav, "rb") as wav:
            n_channels = wav.getnchannels()
            n_frames = wav.getnframes()
            audio_data = np.frombuffer(wav.readframes(n_frames), dtype=np.int16)
            if n_channels > 1:
                audio_data = audio_data.reshape(-1, n_channels).mean(axis=1)
            sr = wav.getframerate()

        Path(temp_wav).unlink()
        return audio_data.astype(np.float32) / 32768.0, sr

    def detect_silence(
        self,
        video_path: str | Path,
        threshold_db: float = -50.0,
        min_duration: float = 0.5,
        sample_rate: int = 16000,
    ) -> list[dict]:
        """检测视频中的静音段落"""
        logger.info("Detecting silence segments...")
        audio_data, sr = self.extract_audio_data(video_path, sample_rate)

        # 转换为 dB
        frame_size = int(sr * 0.01)  # 10ms 帧
        frames = []
        for i in range(0, len(audio_data) - frame_size, frame_size):
            frame = audio_data[i:i + frame_size]
            rms = np.sqrt(np.mean(frame ** 2))
            db = 20 * np.log10(rms + 1e-10)
            frames.append(db)

        frames = np.array(frames)
        is_silence = frames < threshold_db

        # 合并连续的静音帧
        silence_segments = []
        in_silence = False
        start_frame = 0

        for i, silent in enumerate(is_silence):
            if silent and not in_silence:
                in_silence = True
                start_frame = i
            elif not silent and in_silence:
                in_silence = False
                duration = (i - start_frame) * 0.01
                if duration >= min_duration:
                    silence_segments.append({
                        "start": start_frame * 0.01,
                        "end": i * 0.01,
                        "duration": duration,
                    })

        # 处理尾部
        if in_silence:
            duration = (len(is_silence) - start_frame) * 0.01
            if duration >= min_duration:
                silence_segments.append({
                    "start": start_frame * 0.01,
                    "end": len(is_silence) * 0.01,
                    "duration": duration,
                })

        logger.info(f"Found {len(silence_segments)} silence segments")
        return silence_segments

    def get_volume_profile(
        self,
        video_path: str | Path,
        window_size: float = 0.1,
        sample_rate: int = 16000,
    ) -> tuple[np.ndarray, np.ndarray]:
        """获取音量随时间变化的曲线"""
        audio_data, sr = self.extract_audio_data(video_path, sample_rate)
        window_samples = int(sr * window_size)

        times = []
        volumes = []
        for i in range(0, len(audio_data) - window_samples, window_samples):
            window = audio_data[i:i + window_samples]
            rms = np.sqrt(np.mean(window ** 2))
            db = 20 * np.log10(rms + 1e-10)
            times.append(i / sr)
            volumes.append(db)

        return np.array(times), np.array(volumes)

    def detect_music_vs_speech(
        self,
        video_path: str | Path,
        segment_duration: float = 1.0,
        sample_rate: int = 16000,
    ) -> list[dict]:
        """简单区分音乐和语音（基于频谱特征）"""
        audio_data, sr = self.extract_audio_data(video_path, sample_rate)
        segment_samples = int(sr * segment_duration)

        results = []
        for i in range(0, len(audio_data) - segment_samples, segment_samples):
            segment = audio_data[i:i + segment_samples]

            # 简单启发式：语音通常有更多高频变化
            # 计算过零率（ZCR）和频谱质心
            zcr = np.mean(np.abs(np.diff(np.sign(segment)))) / 2

            # 频谱质心
            fft = np.abs(np.fft.rfft(segment))
            freqs = np.fft.rfftfreq(len(segment), 1 / sr)
            spectral_centroid = np.sum(freqs * fft) / np.sum(fft)

            # 简单分类
            is_speech = zcr > 0.05 and spectral_centroid > 2000

            results.append({
                "start": i / sr,
                "end": (i + segment_samples) / sr,
                "type": "speech" if is_speech else "music",
                "zcr": float(zcr),
                "spectral_centroid": float(spectral_centroid),
            })

        return results
