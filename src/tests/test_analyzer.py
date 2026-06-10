"""分析器测试"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from video_edit_agent.analyzer import VideoAnalyzer
from video_edit_agent.config import Config
from video_edit_agent.models.clip import Scene, SegmentType


class TestVideoAnalyzer:
    """视频分析器测试"""

    def test_init_default_config(self):
        """测试默认配置初始化"""
        analyzer = VideoAnalyzer()
        assert analyzer.config is not None
        assert isinstance(analyzer.config, Config)

    def test_init_custom_config(self):
        """测试自定义配置初始化"""
        config = Config()
        config.analysis.scene_threshold = 30.0
        analyzer = VideoAnalyzer(config)
        assert analyzer.config.analysis.scene_threshold == 30.0

    def test_get_video_info(self):
        """测试获取视频信息"""
        with patch("video_edit_agent.analyzer.get_video_info") as mock_info:
            mock_info.return_value = {
                "format": {
                    "duration": "120.5",
                    "bit_rate": "5000000",
                    "size": "75000000",
                    "format_name": "mov,mp4,m4a",
                },
                "streams": [
                    {
                        "codec_type": "video",
                        "width": 1920,
                        "height": 1080,
                        "r_frame_rate": "30/1",
                    },
                    {
                        "codec_type": "audio",
                        "codec_name": "aac",
                    },
                ],
            }

            analyzer = VideoAnalyzer()
            info = analyzer.get_video_info("test.mp4")

            assert info.duration == 120.5
            assert info.resolution == (1920, 1080)
            assert info.fps == 30.0
            assert info.has_audio is True
            assert info.metadata["format_name"] == "mov,mp4,m4a"

    def test_detect_scenes_fallback_import_error(self):
        """测试场景检测回退（scenedetect 未安装）"""
        with patch(
            "video_edit_agent.analyzer.VideoAnalyzer._detect_scenes_with_scenedetect",
            side_effect=ImportError("scenedetect not installed"),
        ):
            with patch(
                "video_edit_agent.analyzer.VideoAnalyzer._detect_scenes_fallback"
            ) as mock_fallback:
                mock_fallback.return_value = [
                    Scene(0.0, 30.0, SegmentType.SCENE),
                    Scene(30.0, 60.0, SegmentType.SCENE),
                ]

                analyzer = VideoAnalyzer()
                scenes = analyzer.detect_scenes("test.mp4")

                assert len(scenes) == 2
                assert scenes[0].start_time == 0.0
                assert scenes[0].end_time == 30.0

    def test_histogram_diff(self):
        """测试直方图差异计算"""
        import numpy as np

        analyzer = VideoAnalyzer()
        hist1 = np.array([1.0, 0.0, 1.0, 0.0] * 12, dtype=np.float32)
        hist2 = np.array([0.0, 1.0, 0.0, 1.0] * 12, dtype=np.float32)

        diff = analyzer._histogram_diff(hist1, hist2)
        assert diff > 0

        # 相同直方图差异应为 0
        diff_same = analyzer._histogram_diff(hist1, hist1)
        assert diff_same == 0.0

    def test_build_analysis_prompt(self):
        """测试分析提示构建"""
        from video_edit_agent.models.clip import VideoClip

        analyzer = VideoAnalyzer()
        video_info = VideoClip(
            source_path="test.mp4",
            duration=120.0,
            resolution=(1920, 1080),
            fps=30.0,
            has_audio=True,
        )
        scenes = [
            Scene(0.0, 30.0, SegmentType.SCENE),
            Scene(30.0, 60.0, SegmentType.SCENE),
        ]

        prompt = analyzer._build_analysis_prompt(video_info, scenes, [])

        assert "120.0" in prompt
        assert "1920x1080" in prompt
        assert "Scene 1" in prompt
        assert "JSON" in prompt
