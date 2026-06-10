"""配置管理模块"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
import json
import yaml


@dataclass
class AnalysisConfig:
    """视频分析配置"""
    enable_scene_detection: bool = True
    enable_silence_detection: bool = True
    enable_face_detection: bool = False
    enable_ocr: bool = False
    scene_threshold: float = 27.0  # 场景检测阈值
    silence_threshold: float = -50.0  # 静音阈值(dB)
    min_silence_duration: float = 0.5  # 最小静音持续时间(秒)


@dataclass
class EditConfig:
    """视频编辑配置"""
    remove_silence: bool = False
    extract_highlights: bool = False
    add_transitions: bool = True
    transition_duration: float = 0.3  # 转场持续时间
    add_subtitles: bool = False
    subtitle_style: str = "default"
    output_resolution: Optional[tuple] = None  # (宽, 高)
    output_fps: Optional[int] = None
    output_codec: str = "libx264"
    output_preset: str = "medium"
    output_crf: int = 23  # 视频质量


@dataclass
class AIConfig:
    """AI 模型配置"""
    provider: str = "openai"  # openai, local, none
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    model: str = "gpt-4o"
    local_model_path: Optional[str] = None
    temperature: float = 0.3
    max_tokens: int = 2000


@dataclass
class Config:
    """主配置类"""
    analysis: AnalysisConfig = field(default_factory=AnalysisConfig)
    edit: EditConfig = field(default_factory=EditConfig)
    ai: AIConfig = field(default_factory=AIConfig)
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
    temp_dir: str = ".temp"
    log_level: str = "INFO"

    @classmethod
    def from_file(cls, path: str | Path) -> "Config":
        """从配置文件加载"""
        path = Path(path)
        with open(path, "r", encoding="utf-8") as f:
            if path.suffix in (".yaml", ".yml"):
                data = yaml.safe_load(f)
            else:
                data = json.load(f)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Config":
        """从字典创建配置"""
        config = cls()
        if "analysis" in data:
            for k, v in data["analysis"].items():
                if hasattr(config.analysis, k):
                    setattr(config.analysis, k, v)
        if "edit" in data:
            for k, v in data["edit"].items():
                if hasattr(config.edit, k):
                    setattr(config.edit, k, v)
        if "ai" in data:
            for k, v in data["ai"].items():
                if hasattr(config.ai, k):
                    setattr(config.ai, k, v)
        for key in ["ffmpeg_path", "ffprobe_path", "temp_dir", "log_level"]:
            if key in data:
                setattr(config, key, data[key])
        return config

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "analysis": self.analysis.__dict__,
            "edit": self.edit.__dict__,
            "ai": self.ai.__dict__,
            "ffmpeg_path": self.ffmpeg_path,
            "ffprobe_path": self.ffprobe_path,
            "temp_dir": self.temp_dir,
            "log_level": self.log_level,
        }

    def save(self, path: str | Path) -> None:
        """保存配置到文件"""
        path = Path(path)
        with open(path, "w", encoding="utf-8") as f:
            if path.suffix in (".yaml", ".yml"):
                yaml.dump(self.to_dict(), f, allow_unicode=True, default_flow_style=False)
            else:
                json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
