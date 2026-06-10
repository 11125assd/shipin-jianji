"""视频编辑智能体主模块

这是整个系统的入口，提供高级抽象接口，
支持自然语言驱动的视频编辑。
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional

from .analyzer import VideoAnalyzer
from .config import Config
from .editor import VideoEditor
from .pipeline import Pipeline

logger = logging.getLogger(__name__)


class VideoEditAgent:
    """视频编辑智能体

    一个基于 AI 的智能视频剪辑工具，支持：
    - 自然语言指令驱动的视频编辑
    - 自动视频内容分析
    - 智能剪辑建议
    - 批量视频处理
    - 可扩展的插件系统

    Usage:
        agent = VideoEditAgent()

        # 简单编辑
        agent.edit("input.mp4", "output.mp4", "去除静音并添加字幕")

        # 完整分析后编辑
        agent.run("input.mp4", "output.mp4", script="分析内容并剪辑精彩片段")

        # 批量处理
        agent.batch_process(
            ["video1.mp4", "video2.mp4"],
            "output_dir/",
            script="统一格式，添加片头",
        )
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Args:
            config: 配置对象，如果为 None 则使用默认配置
        """
        self.config = config or Config()
        self.analyzer = VideoAnalyzer(self.config)
        self.editor = VideoEditor(self.config)

        # 设置日志
        self._setup_logging()

    def _setup_logging(self) -> None:
        """配置日志"""
        level = getattr(logging, self.config.log_level.upper(), logging.INFO)
        logging.basicConfig(
            level=level,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )

    def analyze(self, video_path: str | Path) -> dict[str, Any]:
        """分析视频内容

        Args:
            video_path: 视频文件路径

        Returns:
            包含视频分析结果的字典
        """
        return self.analyzer.analyze(video_path)

    def edit(
        self,
        video_path: str | Path,
        output_path: str | Path,
        script: str | dict[str, Any],
    ) -> Path:
        """编辑视频

        Args:
            video_path: 输入视频路径
            output_path: 输出视频路径
            script: 编辑脚本（自然语言描述或结构化指令）

        Returns:
            输出视频路径
        """
        return self.editor.edit(video_path, output_path, script)

    def run(
        self,
        video_path: str | Path,
        output_path: str | Path,
        script: str | dict[str, Any],
        analyze_first: bool = True,
    ) -> Path:
        """运行完整的分析+编辑流程

        Args:
            video_path: 输入视频路径
            output_path: 输出视频路径
            script: 编辑脚本
            analyze_first: 是否先进行分析

        Returns:
            输出视频路径
        """
        video_path = Path(video_path)
        output_path = Path(output_path)

        logger.info(f"Agent starting: {video_path.name} -> {output_path.name}")

        # 分析阶段
        analysis_result = None
        if analyze_first:
            analysis_result = self.analyze(video_path)
            logger.info(f"Analysis complete: {len(analysis_result.get('scenes', []))} scenes detected")

        # 如果脚本是自然语言，先用分析结果增强
        if isinstance(script, str) and analysis_result:
            script = self._enhance_script(script, analysis_result)

        # 编辑阶段
        result = self.edit(video_path, output_path, script)
        logger.info(f"Edit complete: {result}")

        return result

    def batch_process(
        self,
        video_paths: list[str | Path],
        output_dir: str | Path,
        script: str | dict[str, Any],
        output_pattern: str = "{stem}_edited{ext}",
    ) -> list[Path]:
        """批量处理多个视频

        Args:
            video_paths: 输入视频路径列表
            output_dir: 输出目录
            script: 编辑脚本
            output_pattern: 输出文件名模板

        Returns:
            输出视频路径列表
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        results = []
        for video_path in video_paths:
            video_path = Path(video_path)
            output_name = output_pattern.format(
                stem=video_path.stem,
                ext=video_path.suffix,
            )
            output_path = output_dir / output_name

            try:
                result = self.run(video_path, output_path, script)
                results.append(result)
                logger.info(f"Processed: {video_path.name}")
            except Exception as e:
                logger.error(f"Failed to process {video_path.name}: {e}")
                results.append(None)

        logger.info(f"Batch processing complete: {sum(1 for r in results if r is not None)}/{len(video_paths)} succeeded")
        return results

    def suggest_edits(self, video_path: str | Path) -> list[dict[str, Any]]:
        """为视频生成编辑建议

        基于视频内容分析，生成智能编辑建议。

        Args:
            video_path: 视频文件路径

        Returns:
            编辑建议列表
        """
        analysis = self.analyze(video_path)
        suggestions = []

        # 基于静音检测的建议
        silence_segments = analysis.get("silence_segments", [])
        total_silence = sum(s["duration"] for s in silence_segments)
        video_duration = analysis["video_info"].duration

        if total_silence > video_duration * 0.1:  # 静音超过 10%
            suggestions.append({
                "type": "remove_silence",
                "confidence": min(total_silence / video_duration, 0.95),
                "description": f"检测到 {len(silence_segments)} 段静音，共 {total_silence:.1f} 秒，建议去除",
                "estimated_savings": f"{total_silence:.1f} 秒",
            })

        # 基于场景检测的建议
        scenes = analysis.get("scenes", [])
        if len(scenes) > 3:
            # 找出过短的场景
            short_scenes = [s for s in scenes if s.duration < 1.0]
            if short_scenes:
                suggestions.append({
                    "type": "merge_short_scenes",
                    "confidence": 0.7,
                    "description": f"检测到 {len(short_scenes)} 个短于 1 秒的场景，建议合并",
                })

        # 基于 AI 分析的建议
        ai_analysis = analysis.get("ai_analysis", {})
        if "suggested_edits" in ai_analysis:
            for edit in ai_analysis["suggested_edits"]:
                suggestions.append({
                    "type": edit.get("type", "cut"),
                    "confidence": 0.8,
                    "description": edit.get("reason", ""),
                    "time_range": (edit.get("start", 0), edit.get("end", 0)),
                })

        return suggestions

    def generate_thumbnail(
        self,
        video_path: str | Path,
        output_path: str | Path,
        time: Optional[float] = None,
    ) -> Path:
        """生成视频缩略图

        Args:
            video_path: 视频文件路径
            output_path: 输出图片路径
            time: 截取时间点，None 则自动选择

        Returns:
            缩略图路径
        """
        video_path = Path(video_path)
        output_path = Path(output_path)

        if time is None:
            # 分析视频，选择最佳缩略图时间点
            analysis = self.analyze(video_path)
            scenes = analysis.get("scenes", [])
            if scenes:
                # 选择第一个非片头场景的中间帧
                for scene in scenes:
                    if scene.duration > 2.0:
                        time = scene.start_time + scene.duration / 2
                        break
            if time is None:
                time = self.editor.ffmpeg.get_duration(video_path) / 2

        self.editor.ffmpeg.extract_frames(
            video_path,
            output_path.parent,
            fps=1 / (time + 1) if time > 0 else 1,
            scale="1280:-1",
        )

        # 重命名提取的帧
        frames = sorted(output_path.parent.glob("frame_*.jpg"))
        if frames:
            import shutil
            shutil.move(frames[0], output_path)
            for f in frames[1:]:
                f.unlink()

        return output_path

    def _enhance_script(self, script: str, analysis: dict[str, Any]) -> str:
        """用分析结果增强自然语言脚本"""
        # 这里可以接入 LLM 进行脚本理解和增强
        # 简单版本：直接返回原脚本
        return script

    def export_project(
        self,
        video_path: str | Path,
        output_dir: str | Path,
        script: str | dict[str, Any],
    ) -> Path:
        """导出项目文件（包含分析结果和编辑脚本）

        Args:
            video_path: 视频文件路径
            output_dir: 输出目录
            script: 编辑脚本

        Returns:
            项目文件路径
        """
        video_path = Path(video_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        analysis = self.analyze(video_path)

        project = {
            "version": "1.0",
            "video_path": str(video_path.resolve()),
            "analysis": self._serialize_analysis(analysis),
            "script": script if isinstance(script, dict) else {"description": script},
            "config": self.config.to_dict(),
        }

        project_path = output_dir / f"{video_path.stem}.vea.json"
        with open(project_path, "w", encoding="utf-8") as f:
            json.dump(project, f, indent=2, ensure_ascii=False)

        logger.info(f"Project exported: {project_path}")
        return project_path

    def _serialize_analysis(self, analysis: dict[str, Any]) -> dict[str, Any]:
        """序列化分析结果"""
        result = {}
        for key, value in analysis.items():
            if key == "video_info":
                result[key] = {
                    "source_path": str(value.source_path),
                    "duration": value.duration,
                    "resolution": value.resolution,
                    "fps": value.fps,
                    "has_audio": value.has_audio,
                    "metadata": value.metadata,
                }
            elif key in ("scenes", "audio_segments"):
                result[key] = [
                    {
                        "start_time": item.start_time,
                        "end_time": item.end_time,
                        "duration": item.duration,
                        "type": item.scene_type.value if hasattr(item, "scene_type") else item.segment_type.value,
                    }
                    for item in value
                ]
            else:
                result[key] = value
        return result
