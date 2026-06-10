"""编辑器测试"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from video_edit_agent.config import Config
from video_edit_agent.editor import VideoEditor


class TestVideoEditor:
    """视频编辑器测试"""

    def test_init(self):
        """测试初始化"""
        editor = VideoEditor()
        assert editor.config is not None
        assert editor.temp_dir.exists()

    def test_parse_time_string(self):
        """测试时间字符串解析"""
        editor = VideoEditor()

        assert editor._parse_time("0:1:30") == 90.0
        assert editor._parse_time("1:30") == 90.0
        assert editor._parse_time("30") == 30.0
        assert editor._parse_time(45.5) == 45.5

    def test_parse_natural_language_silence(self):
        """测试自然语言解析 - 去除静音"""
        editor = VideoEditor()

        script = "去除静音部分"
        instructions = editor._parse_natural_language(script)

        assert any(inst["operation"] == "remove_silence" for inst in instructions)

    def test_parse_natural_language_subtitles(self):
        """测试自然语言解析 - 添加字幕"""
        editor = VideoEditor()

        script = "给视频添加字幕"
        instructions = editor._parse_natural_language(script)

        assert any(inst["operation"] == "add_subtitles" for inst in instructions)

    def test_parse_natural_language_fade(self):
        """测试自然语言解析 - 淡入淡出"""
        editor = VideoEditor()

        script = "添加淡入淡出效果"
        instructions = editor._parse_natural_language(script)

        fade_inst = [inst for inst in instructions if inst["operation"] == "add_fade"]
        assert len(fade_inst) == 1
        assert fade_inst[0]["fade_in"] == 1.0
        assert fade_inst[0]["fade_out"] == 1.0

    def test_format_srt_time(self):
        """测试 SRT 时间格式化"""
        editor = VideoEditor()

        assert editor._format_srt_time(0) == "00:00:00,000"
        assert editor._format_srt_time(3661.123) == "01:01:01,123"
        assert editor._format_srt_time(90.5) == "00:01:30,500"

    def test_edit_with_dict_script(self):
        """测试用字典脚本编辑"""
        with patch("video_edit_agent.editor.VideoEditor._trim") as mock_trim:
            mock_trim.return_value = Path("output.mp4")

            editor = VideoEditor()
            script = [{"operation": "trim", "start": "0:0:10", "end": "0:0:30"}]

            with patch.object(editor.ffmpeg, "get_duration", return_value=30.0):
                result = editor.edit("input.mp4", "output.mp4", script)

            mock_trim.assert_called_once()
