"""
Video Edit Agent - 智能视频剪辑智能体

一个基于 AI 的视频剪辑工具，支持通过自然语言指令或配置文件
自动完成视频分析、剪辑、添加字幕和特效等操作。

Usage:
    from video_edit_agent import VideoEditAgent

    agent = VideoEditAgent()
    agent.run("input.mp4", "output.mp4", script="剪辑掉静音部分，添加字幕")
"""

__version__ = "0.1.0"
__author__ = "Video Edit Agent Team"

from .agent import VideoEditAgent
from .config import Config
from .pipeline import Pipeline

__all__ = ["VideoEditAgent", "Config", "Pipeline", "__version__"]
