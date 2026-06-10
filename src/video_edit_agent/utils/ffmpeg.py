"""FFmpeg 工具封装"""

import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


def run_ffmpeg(
    args: list[str],
    ffmpeg_path: str = "ffmpeg",
    capture_output: bool = True,
    check: bool = True,
) -> subprocess.CompletedProcess:
    """运行 FFmpeg 命令"""
    cmd = [ffmpeg_path, "-y"] + args
    logger.debug(f"Running: {' '.join(cmd)}")
    result = subprocess.run(
        cmd,
        capture_output=capture_output,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        logger.error(f"FFmpeg failed: {result.stderr}")
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)
    return result


def run_ffprobe(
    args: list[str],
    ffprobe_path: str = "ffprobe",
) -> dict[str, Any]:
    """运行 ffprobe 并返回 JSON 结果"""
    cmd = [ffprobe_path, "-v", "quiet", "-print_format", "json"] + args
    logger.debug(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def get_video_info(video_path: str | Path, ffprobe_path: str = "ffprobe") -> dict[str, Any]:
    """获取视频信息"""
    return run_ffprobe(
        ["-show_format", "-show_streams", str(video_path)],
        ffprobe_path,
    )


class FFmpegUtils:
    """FFmpeg 工具类"""

    def __init__(self, ffmpeg_path: str = "ffmpeg", ffprobe_path: str = "ffprobe"):
        self.ffmpeg = ffmpeg_path
        self.ffprobe = ffprobe_path

    def get_duration(self, video_path: str | Path) -> float:
        """获取视频时长(秒)"""
        info = get_video_info(video_path, self.ffprobe)
        return float(info["format"]["duration"])

    def get_resolution(self, video_path: str | Path) -> tuple[int, int]:
        """获取视频分辨率"""
        info = get_video_info(video_path, self.ffprobe)
        for stream in info["streams"]:
            if stream["codec_type"] == "video":
                return stream["width"], stream["height"]
        raise ValueError("No video stream found")

    def get_fps(self, video_path: str | Path) -> float:
        """获取视频帧率"""
        info = get_video_info(video_path, self.ffprobe)
        for stream in info["streams"]:
            if stream["codec_type"] == "video":
                fps_str = stream.get("r_frame_rate", "30/1")
                num, den = fps_str.split("/")
                return float(num) / float(den)
        return 30.0

    def extract_audio(
        self,
        video_path: str | Path,
        output_path: str | Path,
        sample_rate: int = 16000,
        channels: int = 1,
    ) -> Path:
        """提取音频为 WAV 格式"""
        output_path = Path(output_path)
        run_ffmpeg(
            [
                "-i", str(video_path),
                "-vn",
                "-acodec", "pcm_s16le",
                "-ar", str(sample_rate),
                "-ac", str(channels),
                str(output_path),
            ],
            self.ffmpeg,
        )
        return output_path

    def extract_frames(
        self,
        video_path: str | Path,
        output_dir: str | Path,
        fps: Optional[float] = None,
        scale: Optional[str] = None,
    ) -> list[Path]:
        """提取视频帧为图片"""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        args = ["-i", str(video_path), "-vf"]
        vf_filters = []
        if scale:
            vf_filters.append(f"scale={scale}")
        if fps:
            vf_filters.append(f"fps={fps}")
        if vf_filters:
            args.append(",".join(vf_filters))
        else:
            args.append("fps=1")

        args.append(str(output_dir / "frame_%06d.jpg"))
        run_ffmpeg(args, self.ffmpeg)

        return sorted(output_dir.glob("frame_*.jpg"))

    def cut_segment(
        self,
        video_path: str | Path,
        output_path: str | Path,
        start_time: float,
        end_time: float,
        copy_codec: bool = True,
    ) -> Path:
        """剪切视频片段"""
        output_path = Path(output_path)
        args = ["-ss", str(start_time), "-to", str(end_time), "-i", str(video_path)]
        if copy_codec:
            args.extend(["-c", "copy"])
        args.append(str(output_path))
        run_ffmpeg(args, self.ffmpeg)
        return output_path

    def concat_videos(
        self,
        video_paths: list[str | Path],
        output_path: str | Path,
        add_transition: bool = False,
        transition_duration: float = 0.3,
    ) -> Path:
        """合并多个视频"""
        output_path = Path(output_path)

        if not add_transition:
            # 简单合并：使用 concat demuxer
            with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
                for path in video_paths:
                    f.write(f"file '{Path(path).resolve()}'\n")
                concat_file = f.name

            run_ffmpeg(
                ["-f", "concat", "-safe", "0", "-i", concat_file, "-c", "copy", str(output_path)],
                self.ffmpeg,
            )
            Path(concat_file).unlink()
        else:
            # 带转场的复杂合并（使用 xfade 滤镜）
            self._concat_with_transitions(video_paths, output_path, transition_duration)

        return output_path

    def _concat_with_transitions(
        self,
        video_paths: list[str | Path],
        output_path: str | Path,
        transition_duration: float = 0.3,
        transition_type: str = "fade",
    ) -> None:
        """使用转场效果合并视频"""
        # 简化实现：先生成中间文件，再使用 complex filter
        # 完整实现需要计算精确的 offset 和 filter graph
        temp_dir = Path(tempfile.mkdtemp())
        segments = []

        for i, path in enumerate(video_paths):
            seg_path = temp_dir / f"seg_{i:04d}.mp4"
            run_ffmpeg(
                ["-i", str(path), "-c:v", "libx264", "-preset", "fast", "-crf", "23", str(seg_path)],
                self.ffmpeg,
            )
            segments.append(seg_path)

        # 使用 concat demuxer 简单合并（转场版本需要更复杂的 filter）
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            for seg in segments:
                f.write(f"file '{seg.resolve()}'\n")
            concat_file = f.name

        run_ffmpeg(
            ["-f", "concat", "-safe", "0", "-i", concat_file, "-c", "copy", str(output_path)],
            self.ffmpeg,
        )

        # 清理临时文件
        Path(concat_file).unlink()
        for seg in segments:
            seg.unlink()
        temp_dir.rmdir()

    def add_subtitles(
        self,
        video_path: str | Path,
        subtitle_path: str | Path,
        output_path: str | Path,
        style: Optional[dict[str, Any]] = None,
    ) -> Path:
        """添加字幕到视频"""
        output_path = Path(output_path)

        # 构建 ASS 样式
        if style is None:
            style = {
                "FontName": "Noto Sans CJK SC",
                "FontSize": 24,
                "PrimaryColour": "&H00FFFFFF",
                "OutlineColour": "&H00000000",
                "Outline": 2,
                "Alignment": 2,  # 底部居中
            }

        # 使用 subtitles filter
        run_ffmpeg(
            [
                "-i", str(video_path),
                "-vf", f"subtitles={subtitle_path}",
                "-c:a", "copy",
                str(output_path),
            ],
            self.ffmpeg,
        )
        return output_path

    def adjust_speed(
        self,
        video_path: str | Path,
        output_path: str | Path,
        speed: float = 1.0,
    ) -> Path:
        """调整视频播放速度"""
        output_path = Path(output_path)
        # setpts 用于视频，atempo 用于音频
        video_filter = f"setpts={1/speed}*PTS"
        # atempo 只支持 0.5-2.0，需要链式处理
        audio_filter = self._build_atempo_filter(speed)

        filters = [f"[0:v]{video_filter}[v]"]
        if audio_filter:
            filters.append(f"[0:a]{audio_filter}[a]")

        filter_complex = ";".join(filters)
        args = [
            "-i", str(video_path),
            "-filter_complex", filter_complex,
            "-map", "[v]",
        ]
        if audio_filter:
            args.extend(["-map", "[a]"])
        args.append(str(output_path))

        run_ffmpeg(args, self.ffmpeg)
        return output_path

    def _build_atempo_filter(self, speed: float) -> Optional[str]:
        """构建 atempo filter chain"""
        if abs(speed - 1.0) < 0.001:
            return None

        tempos = []
        remaining = speed
        while remaining > 2.0:
            tempos.append("atempo=2.0")
            remaining /= 2.0
        while remaining < 0.5:
            tempos.append("atempo=0.5")
            remaining /= 0.5
        if 0.5 <= remaining <= 2.0:
            tempos.append(f"atempo={remaining:.3f}")

        return ",".join(tempos) if tempos else None

    def apply_filter(
        self,
        video_path: str | Path,
        output_path: str | Path,
        video_filter: str,
        audio_filter: Optional[str] = None,
    ) -> Path:
        """应用 FFmpeg 滤镜"""
        output_path = Path(output_path)
        args = ["-i", str(video_path), "-vf", video_filter]
        if audio_filter:
            args.extend(["-af", audio_filter])
        args.append(str(output_path))
        run_ffmpeg(args, self.ffmpeg)
        return output_path

    def normalize_audio(
        self,
        video_path: str | Path,
        output_path: str | Path,
        target_level: float = -14.0,
    ) -> Path:
        """音频归一化"""
        output_path = Path(output_path)
        loudnorm_filter = f"loudnorm=I={target_level}:TP=-1.5:LRA=11"
        run_ffmpeg(
            [
                "-i", str(video_path),
                "-af", loudnorm_filter,
                "-c:v", "copy",
                str(output_path),
            ],
            self.ffmpeg,
        )
        return output_path

    def add_fade(
        self,
        video_path: str | Path,
        output_path: str | Path,
        fade_in: float = 0.0,
        fade_out: float = 0.0,
    ) -> Path:
        """添加淡入淡出效果"""
        output_path = Path(output_path)
        duration = self.get_duration(video_path)

        filters = []
        if fade_in > 0:
            filters.append(f"fade=t=in:st=0:d={fade_in}")
        if fade_out > 0:
            filters.append(f"fade=t=out:st={duration - fade_out}:d={fade_out}")

        # 音频淡入淡出
        afilters = []
        if fade_in > 0:
            afilters.append(f"afade=t=in:st=0:d={fade_in}")
        if fade_out > 0:
            afilters.append(f"afade=t=out:st={duration - fade_out}:d={fade_out}")

        args = ["-i", str(video_path)]
        if filters:
            args.extend(["-vf", ",".join(filters)])
        if afilters:
            args.extend(["-af", ",".join(afilters)])
        args.append(str(output_path))

        run_ffmpeg(args, self.ffmpeg)
        return output_path
