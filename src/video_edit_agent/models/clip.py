"""视频剪辑数据模型"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
from enum import Enum


class SegmentType(Enum):
    """片段类型"""
    SCENE = "scene"           # 场景
    SILENCE = "silence"       # 静音
    SPEECH = "speech"         # 语音
    MUSIC = "music"           # 音乐
    HIGHLIGHT = "highlight"   # 精彩片段
    INTRO = "intro"           # 片头
    OUTRO = "outro"           # 片尾


@dataclass
class VideoClip:
    """视频片段"""
    source_path: str | Path
    start_time: float = 0.0          # 起始时间(秒)
    end_time: float = 0.0            # 结束时间(秒)
    duration: float = 0.0            # 持续时间(秒)
    resolution: tuple[int, int] = field(default_factory=lambda: (1920, 1080))
    fps: float = 30.0
    has_audio: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.duration == 0.0 and self.end_time > self.start_time:
            self.duration = self.end_time - self.start_time


@dataclass
class Scene:
    """场景信息"""
    start_time: float
    end_time: float
    scene_type: SegmentType = SegmentType.SCENE
    confidence: float = 1.0          # 检测置信度
    thumbnail_path: Optional[str] = None
    description: Optional[str] = None  # AI 生成的场景描述
    keyframes: list[float] = field(default_factory=list)

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time


@dataclass
class AudioSegment:
    """音频片段"""
    start_time: float
    end_time: float
    segment_type: SegmentType = SegmentType.SPEECH
    text: Optional[str] = None       # 语音识别文本
    confidence: float = 1.0
    speaker_id: Optional[str] = None
    volume_db: float = 0.0

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time


@dataclass
class SubtitleEntry:
    """字幕条目"""
    index: int
    start_time: float
    end_time: float
    text: str
    style: dict[str, Any] = field(default_factory=dict)


@dataclass
class EditDecision:
    """编辑决策"""
    source_clip: VideoClip
    target_start: float              # 在输出视频中的起始位置
    target_end: float                # 在输出视频中的结束位置
    operation: str = "cut"           # cut, copy, speed_up, slow_down, transition
    operation_params: dict[str, Any] = field(default_factory=dict)
    transition_type: Optional[str] = None  # fade, dissolve, wipe, etc.
    priority: int = 0                # 优先级，用于冲突解决

    @property
    def target_duration(self) -> float:
        return self.target_end - self.target_start
