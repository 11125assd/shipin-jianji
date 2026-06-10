"""视频编辑器 - 负责执行具体的视频编辑操作"""

import json
import logging
import tempfile
from pathlib import Path
from typing import Any, Optional

from .config import Config, EditConfig
from .models.clip import AudioSegment, EditDecision, Scene, SubtitleEntry, VideoClip
from .utils.ffmpeg import FFmpegUtils

logger = logging.getLogger(__name__)


class VideoEditor:
    """视频编辑器

    提供视频编辑功能，包括：
    - 片段剪切和拼接
    - 转场效果
    - 字幕添加
    - 音频处理
    - 滤镜效果
    """

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.ffmpeg = FFmpegUtils(self.config.ffmpeg_path, self.config.ffprobe_path)
        self.temp_dir = Path(self.config.temp_dir)
        self.temp_dir.mkdir(exist_ok=True)

    def edit(self, video_path: str | Path, output_path: str | Path, script: str | dict) -> Path:
        """根据脚本执行编辑

        Args:
            video_path: 输入视频路径
            output_path: 输出视频路径
            script: 编辑脚本（自然语言描述或结构化指令）

        Returns:
            输出视频路径
        """
        video_path = Path(video_path)
        output_path = Path(output_path)
        logger.info(f"Editing video: {video_path} -> {output_path}")

        # 解析编辑脚本
        if isinstance(script, str):
            instructions = self._parse_natural_language(script)
        else:
            instructions = script

        # 获取视频信息
        video_info = VideoClip(
            source_path=video_path,
            duration=self.ffmpeg.get_duration(video_path),
            resolution=self.ffmpeg.get_resolution(video_path),
            fps=self.ffmpeg.get_fps(video_path),
        )

        # 执行编辑
        current_video = video_path
        temp_files = []

        for i, instruction in enumerate(instructions):
            operation = instruction.get("operation", "cut")
            temp_output = self.temp_dir / f"step_{i:04d}.mp4"
            temp_files.append(temp_output)

            if operation == "cut":
                current_video = self._cut(
                    current_video,
                    temp_output,
                    instruction,
                )
            elif operation == "remove_silence":
                current_video = self._remove_silence(
                    current_video,
                    temp_output,
                    instruction,
                )
            elif operation == "trim":
                current_video = self._trim(
                    current_video,
                    temp_output,
                    instruction,
                )
            elif operation == "speed":
                current_video = self._change_speed(
                    current_video,
                    temp_output,
                    instruction,
                )
            elif operation == "add_subtitles":
                current_video = self._add_subtitles(
                    current_video,
                    temp_output,
                    instruction,
                )
            elif operation == "add_fade":
                current_video = self._add_fade(
                    current_video,
                    temp_output,
                    instruction,
                )
            elif operation == "normalize_audio":
                current_video = self._normalize_audio(
                    current_video,
                    temp_output,
                    instruction,
                )
            elif operation == "concat":
                current_video = self._concat(
                    current_video,
                    temp_output,
                    instruction,
                )
            else:
                logger.warning(f"Unknown operation: {operation}, skipping")

        # 最终输出
        self.ffmpeg.cut_segment(
            current_video,
            output_path,
            0.0,
            self.ffmpeg.get_duration(current_video),
            copy_codec=False,
        )

        # 清理临时文件
        for temp_file in temp_files:
            if temp_file.exists():
                temp_file.unlink()

        logger.info(f"Editing complete: {output_path}")
        return output_path

    def _parse_natural_language(self, script: str) -> list[dict[str, Any]]:
        """将自然语言描述解析为编辑指令

        简单规则匹配，未来可以接入 LLM 进行更精确的解析。
        """
        instructions = []
        script_lower = script.lower()

        # 去除静音
        if any(kw in script_lower for kw in ["去除静音", "删除静音", "剪掉静音", "remove silence"]):
            instructions.append({"operation": "remove_silence"})

        # 剪辑片段
        if "剪辑" in script or "cut" in script_lower:
            # 尝试提取时间范围
            import re
            time_pattern = r'(\d+):(\d+):(\d+)'
            times = re.findall(time_pattern, script)
            if len(times) >= 2:
                instructions.append({
                    "operation": "trim",
                    "start": f"{times[0][0]}:{times[0][1]}:{times[0][2]}",
                    "end": f"{times[1][0]}:{times[1][1]}:{times[1][2]}",
                })

        # 添加字幕
        if any(kw in script_lower for kw in ["添加字幕", "加字幕", "字幕", "subtitles"]):
            instructions.append({"operation": "add_subtitles"})

        # 调整速度
        speed_match = re.search(r'(\d+(?:\.\d+)?)\s*倍速', script_lower)
        if speed_match:
            instructions.append({
                "operation": "speed",
                "factor": float(speed_match.group(1)),
            })

        # 淡入淡出
        if any(kw in script_lower for kw in ["淡入", "淡出", "fade"]):
            fade_in = "淡入" in script or "fade in" in script_lower
            fade_out = "淡出" in script or "fade out" in script_lower
            instructions.append({
                "operation": "add_fade",
                "fade_in": 1.0 if fade_in else 0.0,
                "fade_out": 1.0 if fade_out else 0.0,
            })

        # 音频归一化
        if any(kw in script_lower for kw in ["音频归一化", "音量统一", "normalize"]):
            instructions.append({"operation": "normalize_audio"})

        if not instructions:
            logger.warning("No operations parsed from script, returning as-is")
            instructions.append({"operation": "cut"})

        return instructions

    def _cut(self, video_path: Path, output_path: Path, instruction: dict) -> Path:
        """剪切操作（保留指定时间段）"""
        segments = instruction.get("segments", [])
        if not segments:
            return video_path

        temp_segments = []
        for i, seg in enumerate(segments):
            temp_seg = self.temp_dir / f"cut_seg_{i:04d}.mp4"
            self.ffmpeg.cut_segment(
                video_path,
                temp_seg,
                seg["start"],
                seg["end"],
                copy_codec=True,
            )
            temp_segments.append(temp_seg)

        self.ffmpeg.concat_videos(
            temp_segments,
            output_path,
            add_transition=self.config.edit.add_transitions,
            transition_duration=self.config.edit.transition_duration,
        )

        for seg in temp_segments:
            seg.unlink()

        return output_path

    def _remove_silence(self, video_path: Path, output_path: Path, instruction: dict) -> Path:
        """去除静音段落"""
        from .utils.audio import AudioAnalyzer

        analyzer = AudioAnalyzer(self.config.ffmpeg_path)
        silence_segments = analyzer.detect_silence(
            video_path,
            threshold_db=instruction.get("threshold", self.config.analysis.silence_threshold),
            min_duration=instruction.get("min_duration", self.config.analysis.min_silence_duration),
        )

        if not silence_segments:
            logger.info("No silence detected")
            return video_path

        duration = self.ffmpeg.get_duration(video_path)
        # 构建保留的时间段（静音的补集）
        keep_segments = []
        current_pos = 0.0

        for silence in silence_segments:
            if silence["start"] > current_pos:
                keep_segments.append({
                    "start": current_pos,
                    "end": silence["start"],
                })
            current_pos = silence["end"]

        if current_pos < duration:
            keep_segments.append({
                "start": current_pos,
                "end": duration,
            })

        return self._cut(video_path, output_path, {"segments": keep_segments})

    def _trim(self, video_path: Path, output_path: Path, instruction: dict) -> Path:
        """裁剪视频到指定时间段"""
        start = self._parse_time(instruction.get("start", "0:0:0"))
        end = self._parse_time(instruction.get("end", "99:59:59"))

        self.ffmpeg.cut_segment(
            video_path,
            output_path,
            start,
            end,
            copy_codec=False,
        )
        return output_path

    def _change_speed(self, video_path: Path, output_path: Path, instruction: dict) -> Path:
        """调整播放速度"""
        factor = instruction.get("factor", 1.0)
        self.ffmpeg.adjust_speed(video_path, output_path, factor)
        return output_path

    def _add_subtitles(self, video_path: Path, output_path: Path, instruction: dict) -> Path:
        """添加字幕"""
        from .analyzer import VideoAnalyzer

        analyzer = VideoAnalyzer(self.config)
        audio_segments = analyzer.transcribe_audio(video_path)

        if not audio_segments:
            logger.warning("No transcription available, skipping subtitles")
            return video_path

        # 生成 SRT 字幕文件
        subtitle_path = self.temp_dir / "subtitles.srt"
        self._write_srt(subtitle_path, audio_segments)

        self.ffmpeg.add_subtitles(
            video_path,
            subtitle_path,
            output_path,
            style=instruction.get("style"),
        )

        subtitle_path.unlink()
        return output_path

    def _write_srt(self, path: Path, segments: list[AudioSegment]) -> None:
        """写入 SRT 字幕文件"""
        with open(path, "w", encoding="utf-8") as f:
            for i, seg in enumerate(segments):
                f.write(f"{i + 1}\n")
                f.write(f"{self._format_srt_time(seg.start_time)} --> {self._format_srt_time(seg.end_time)}\n")
                f.write(f"{seg.text or ''}\n\n")

    def _format_srt_time(self, seconds: float) -> str:
        """格式化 SRT 时间"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def _add_fade(self, video_path: Path, output_path: Path, instruction: dict) -> Path:
        """添加淡入淡出"""
        fade_in = instruction.get("fade_in", 0.0)
        fade_out = instruction.get("fade_out", 0.0)
        self.ffmpeg.add_fade(video_path, output_path, fade_in, fade_out)
        return output_path

    def _normalize_audio(self, video_path: Path, output_path: Path, instruction: dict) -> Path:
        """音频归一化"""
        target = instruction.get("target_level", -14.0)
        self.ffmpeg.normalize_audio(video_path, output_path, target)
        return output_path

    def _concat(self, video_path: Path, output_path: Path, instruction: dict) -> Path:
        """合并多个视频"""
        videos = instruction.get("videos", [])
        if not videos:
            return video_path

        all_videos = [video_path] + [Path(v) for v in videos]
        self.ffmpeg.concat_videos(
            all_videos,
            output_path,
            add_transition=self.config.edit.add_transitions,
            transition_duration=self.config.edit.transition_duration,
        )
        return output_path

    def apply_edit_decisions(
        self,
        video_path: str | Path,
        output_path: str | Path,
        decisions: list[EditDecision],
    ) -> Path:
        """应用一系列编辑决策"""
        video_path = Path(video_path)
        output_path = Path(output_path)

        # 按目标时间排序
        decisions.sort(key=lambda d: d.target_start)

        temp_segments = []
        for i, decision in enumerate(decisions):
            temp_seg = self.temp_dir / f"edit_seg_{i:04d}.mp4"
            self.ffmpeg.cut_segment(
                decision.source_clip.source_path,
                temp_seg,
                decision.source_clip.start_time,
                decision.source_clip.end_time,
                copy_codec=False,
            )
            temp_segments.append(temp_seg)

        self.ffmpeg.concat_videos(
            temp_segments,
            output_path,
            add_transition=self.config.edit.add_transitions,
        )

        for seg in temp_segments:
            seg.unlink()

        return output_path

    def _parse_time(self, time_str: str | float) -> float:
        """解析时间字符串为秒数"""
        if isinstance(time_str, (int, float)):
            return float(time_str)

        parts = str(time_str).split(":")
        if len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        elif len(parts) == 2:
            return float(parts[0]) * 60 + float(parts[1])
        else:
            return float(parts[0])
