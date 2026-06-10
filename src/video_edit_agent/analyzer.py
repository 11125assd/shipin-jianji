"""视频分析器 - 负责分析视频内容并提取结构化信息"""

import json
import logging
from pathlib import Path
from typing import Any, Optional

import numpy as np

from .config import Config
from .models.clip import AudioSegment, Scene, SegmentType, VideoClip
from .utils.audio import AudioAnalyzer
from .utils.ffmpeg import FFmpegUtils, get_video_info

logger = logging.getLogger(__name__)


class VideoAnalyzer:
    """视频分析器

    提供视频内容分析功能，包括：
    - 场景检测
    - 静音检测
    - 语音转文字（可选）
    - 人脸识别（可选）
    - AI 内容理解（可选）
    """

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.ffmpeg = FFmpegUtils(self.config.ffmpeg_path, self.config.ffprobe_path)
        self.audio_analyzer = AudioAnalyzer(self.config.ffmpeg_path)

    def analyze(self, video_path: str | Path) -> dict[str, Any]:
        """完整分析视频，返回结构化结果"""
        video_path = Path(video_path)
        logger.info(f"Analyzing video: {video_path}")

        result = {
            "video_info": self.get_video_info(video_path),
            "scenes": [],
            "silence_segments": [],
            "audio_segments": [],
            "highlights": [],
        }

        # 场景检测
        if self.config.analysis.enable_scene_detection:
            result["scenes"] = self.detect_scenes(video_path)

        # 静音检测
        if self.config.analysis.enable_silence_detection:
            result["silence_segments"] = self.detect_silence(video_path)

        # 音频分析
        result["audio_segments"] = self.analyze_audio(video_path)

        # AI 内容分析（如果配置了）
        if self.config.ai.provider != "none":
            result["ai_analysis"] = self.ai_analyze(video_path, result)

        logger.info("Video analysis complete")
        return result

    def get_video_info(self, video_path: str | Path) -> VideoClip:
        """获取视频基本信息"""
        info = get_video_info(video_path, self.config.ffprobe_path)
        fmt = info["format"]

        width, height = 1920, 1080
        fps = 30.0
        has_audio = False

        for stream in info["streams"]:
            if stream["codec_type"] == "video":
                width = stream.get("width", 1920)
                height = stream.get("height", 1080)
                fps_str = stream.get("r_frame_rate", "30/1")
                num, den = fps_str.split("/")
                fps = float(num) / float(den)
            elif stream["codec_type"] == "audio":
                has_audio = True

        return VideoClip(
            source_path=video_path,
            start_time=0.0,
            end_time=float(fmt.get("duration", 0)),
            duration=float(fmt.get("duration", 0)),
            resolution=(width, height),
            fps=fps,
            has_audio=has_audio,
            metadata={
                "format_name": fmt.get("format_name", ""),
                "bit_rate": int(fmt.get("bit_rate", 0)),
                "size": int(fmt.get("size", 0)),
                "streams": len(info["streams"]),
            },
        )

    def detect_scenes(self, video_path: str | Path) -> list[Scene]:
        """检测视频场景切换

        使用基于直方图差异的简单场景检测算法。
        如果安装了 scenedetect 库，则使用其更精确的算法。
        """
        logger.info("Detecting scenes...")

        try:
            # 尝试使用 scenedetect 库
            return self._detect_scenes_with_scenedetect(video_path)
        except ImportError:
            logger.warning("scenedetect not installed, using fallback method")
            return self._detect_scenes_fallback(video_path)

    def _detect_scenes_with_scenedetect(self, video_path: str | Path) -> list[Scene]:
        """使用 scenedetect 检测场景"""
        from scenedetect import open_video, SceneManager
        from scenedetect.detectors import ContentDetector

        video = open_video(str(video_path))
        scene_manager = SceneManager()
        scene_manager.add_detector(
            ContentDetector(threshold=self.config.analysis.scene_threshold)
        )
        scene_manager.detect_scenes(video)
        scene_list = scene_manager.get_scene_list()

        scenes = []
        for i, (start, end) in enumerate(scene_list):
            scenes.append(Scene(
                start_time=start.get_seconds(),
                end_time=end.get_seconds(),
                scene_type=SegmentType.SCENE,
                confidence=1.0,
                description=f"Scene {i + 1}",
            ))

        logger.info(f"Detected {len(scenes)} scenes")
        return scenes

    def _detect_scenes_fallback(self, video_path: str | Path) -> list[Scene]:
        """使用帧间差异检测场景（备用方法）"""
        import tempfile

        # 提取关键帧（每 N 秒一帧）
        temp_dir = Path(tempfile.mkdtemp())
        frames = self.ffmpeg.extract_frames(
            video_path,
            temp_dir,
            fps=1,  # 每秒一帧
            scale="320:-1",
        )

        if len(frames) < 2:
            # 视频太短，整个视频作为一个场景
            for f in frames:
                f.unlink()
            temp_dir.rmdir()
            duration = self.ffmpeg.get_duration(video_path)
            return [Scene(
                start_time=0.0,
                end_time=duration,
                scene_type=SegmentType.SCENE,
                confidence=1.0,
                description="Single scene (video too short)",
            )]

        # 计算相邻帧的直方图差异
        scenes = []
        scene_start = 0.0
        last_hist = None
        threshold = self.config.analysis.scene_threshold * 100  # 调整阈值

        for i, frame_path in enumerate(frames):
            current_time = float(i)
            hist = self._compute_histogram(frame_path)

            if last_hist is not None:
                diff = self._histogram_diff(last_hist, hist)
                if diff > threshold:
                    # 场景切换
                    scenes.append(Scene(
                        start_time=scene_start,
                        end_time=current_time,
                        scene_type=SegmentType.SCENE,
                        confidence=min(diff / (threshold * 2), 1.0),
                        keyframes=[scene_start, current_time],
                    ))
                    scene_start = current_time

            last_hist = hist

        # 添加最后一个场景
        duration = self.ffmpeg.get_duration(video_path)
        scenes.append(Scene(
            start_time=scene_start,
            end_time=duration,
            scene_type=SegmentType.SCENE,
            confidence=1.0,
            keyframes=[scene_start, duration],
        ))

        # 清理
        for f in frames:
            f.unlink()
        temp_dir.rmdir()

        logger.info(f"Detected {len(scenes)} scenes (fallback method)")
        return scenes

    def _compute_histogram(self, image_path: str | Path) -> np.ndarray:
        """计算图像的颜色直方图"""
        from PIL import Image
        img = Image.open(image_path).convert("RGB")
        img_array = np.array(img)

        # 计算每个通道的直方图
        hist = []
        for i in range(3):
            channel_hist, _ = np.histogram(
                img_array[:, :, i].flatten(),
                bins=16,
                range=(0, 256),
            )
            hist.extend(channel_hist)

        return np.array(hist, dtype=np.float32)

    def _histogram_diff(self, hist1: np.ndarray, hist2: np.ndarray) -> float:
        """计算两个直方图的差异"""
        # 归一化
        h1 = hist1 / (hist1.sum() + 1e-10)
        h2 = hist2 / (hist2.sum() + 1e-10)
        # 使用 Chi-Square 距离
        diff = np.sum((h1 - h2) ** 2 / (h1 + h2 + 1e-10))
        return float(diff * 1000)

    def detect_silence(self, video_path: str | Path) -> list[dict]:
        """检测静音段落"""
        return self.audio_analyzer.detect_silence(
            video_path,
            threshold_db=self.config.analysis.silence_threshold,
            min_duration=self.config.analysis.min_silence_duration,
        )

    def analyze_audio(self, video_path: str | Path) -> list[AudioSegment]:
        """分析音频内容"""
        logger.info("Analyzing audio...")

        segments = []
        type_results = self.audio_analyzer.detect_music_vs_speech(video_path)

        for result in type_results:
            seg_type = SegmentType.SPEECH if result["type"] == "speech" else SegmentType.MUSIC
            segments.append(AudioSegment(
                start_time=result["start"],
                end_time=result["end"],
                segment_type=seg_type,
                confidence=0.7,
            ))

        return segments

    def transcribe_audio(self, video_path: str | Path) -> list[AudioSegment]:
        """语音转文字（需要 whisper 库）"""
        logger.info("Transcribing audio...")

        try:
            import whisper
        except ImportError:
            logger.error("whisper not installed, skipping transcription")
            return []

        model = whisper.load_model("base")
        result = model.transcribe(str(video_path), language="zh")

        segments = []
        for seg in result["segments"]:
            segments.append(AudioSegment(
                start_time=seg["start"],
                end_time=seg["end"],
                segment_type=SegmentType.SPEECH,
                text=seg["text"].strip(),
                confidence=seg.get("avg_logprob", 0.0),
            ))

        logger.info(f"Transcribed {len(segments)} segments")
        return segments

    def ai_analyze(self, video_path: str | Path, analysis_result: dict[str, Any]) -> dict[str, Any]:
        """使用 AI 分析视频内容"""
        if self.config.ai.provider == "none":
            return {}

        logger.info("Running AI analysis...")

        # 构建分析提示
        video_info = analysis_result.get("video_info", {})
        scenes = analysis_result.get("scenes", [])
        audio = analysis_result.get("audio_segments", [])

        prompt = self._build_analysis_prompt(video_info, scenes, audio)

        try:
            ai_result = self._call_ai(prompt)
            return json.loads(ai_result)
        except Exception as e:
            logger.error(f"AI analysis failed: {e}")
            return {}

    def _build_analysis_prompt(
        self,
        video_info: VideoClip,
        scenes: list[Scene],
        audio: list[AudioSegment],
    ) -> str:
        """构建 AI 分析提示"""
        prompt = f"""请分析以下视频内容，并返回 JSON 格式的分析结果。

视频信息：
- 时长：{video_info.duration:.2f} 秒
- 分辨率：{video_info.resolution[0]}x{video_info.resolution[1]}
- 帧率：{video_info.fps} fps
- 有音频：{"是" if video_info.has_audio else "否"}

检测到 {len(scenes)} 个场景：
"""
        for i, scene in enumerate(scenes[:10]):  # 限制数量
            prompt += f"场景 {i+1}: {scene.start_time:.2f}s - {scene.end_time:.2f}s\n"

        prompt += f"\n音频片段：{len(audio)} 个\n"

        prompt += """
请返回以下格式的 JSON：
{
  "summary": "视频内容摘要",
  "mood": "视频整体氛围",
  "key_moments": [
    {"time": 10.5, "description": "关键时刻描述", "importance": 0.9}
  ],
  "suggested_edits": [
    {"type": "cut", "start": 5.0, "end": 10.0, "reason": "建议剪辑原因"}
  ],
  "content_tags": ["标签1", "标签2"]
}
"""
        return prompt

    def _call_ai(self, prompt: str) -> str:
        """调用 AI 服务"""
        if self.config.ai.provider == "openai":
            return self._call_openai(prompt)
        elif self.config.ai.provider == "local":
            return self._call_local_model(prompt)
        else:
            raise ValueError(f"Unknown AI provider: {self.config.ai.provider}")

    def _call_openai(self, prompt: str) -> str:
        """调用 OpenAI API"""
        import openai

        client = openai.OpenAI(
            api_key=self.config.ai.api_key,
            base_url=self.config.ai.api_base,
        )
        response = client.chat.completions.create(
            model=self.config.ai.model,
            messages=[
                {"role": "system", "content": "你是一个专业的视频内容分析师。"},
                {"role": "user", "content": prompt},
            ],
            temperature=self.config.ai.temperature,
            max_tokens=self.config.ai.max_tokens,
        )
        return response.choices[0].message.content

    def _call_local_model(self, prompt: str) -> str:
        """调用本地模型"""
        # 这里可以集成 transformers、llama.cpp 等
        logger.warning("Local model support not fully implemented")
        return "{}"
