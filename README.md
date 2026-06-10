# 🎬 视频剪辑智能体 (Video Edit Agent)

> AI 驱动的智能视频剪辑工具，支持自然语言指令、自动内容分析和批量处理。

[English](README.md) | [中文](docs/README.zh.md)

## ✨ 特性

- 🤖 **AI 智能分析** - 自动检测场景、静音、语音，支持 AI 内容理解
- 📝 **自然语言编辑** - 用中文或英文描述剪辑需求，智能体自动执行
- 🔧 **模块化架构** - 分析器、编辑器、流水线可独立使用或组合
- 🚀 **批量处理** - 支持多视频批量处理，提高工作效率
- 🎨 **丰富编辑功能** - 剪切、拼接、转场、字幕、音频处理
- 🔌 **可扩展插件** - 支持自定义处理阶段和 AI 模型
- 🌐 **多语言支持** - 优先支持中文内容分析

## 🚀 快速开始

### 安装

#### 系统依赖

需要安装 FFmpeg（视频处理引擎）：

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg

# Windows (使用 winget)
winget install Gyan.FFmpeg

# 或使用 chocolatey
choco install ffmpeg
```

#### Python 包

```bash
# 基础安装
pip install video-edit-agent

# 完整安装（含所有可选依赖）
pip install video-edit-agent[all]

# 从源码安装
git clone https://github.com/yourusername/video-edit-agent.git
cd video-edit-agent
pip install -e ".[all]"
```

### 命令行使用

```bash
# 分析视频
vea analyze input.mp4

# 编辑视频（自然语言指令）
vea edit input.mp4 output.mp4 -s "去除静音，添加淡入效果"

# 批量处理
vea batch video1.mp4 video2.mp4 output_dir/ -s "统一裁剪为 1080p"

# 获取编辑建议
vea suggest input.mp4

# 生成缩略图
vea thumbnail input.mp4 thumb.jpg
```

### Python API

```python
from video_edit_agent import VideoEditAgent

# 创建智能体
agent = VideoEditAgent()

# 分析视频
analysis = agent.analyze("input.mp4")
print(f"检测到 {len(analysis['scenes'])} 个场景")

# 编辑视频
agent.edit("input.mp4", "output.mp4", "去除静音并添加字幕")

# 完整流程（分析 + 编辑）
agent.run("input.mp4", "output.mp4", script="剪辑精彩片段，添加转场")

# 批量处理
agent.batch_process(
    ["video1.mp4", "video2.mp4"],
    "output_dir/",
    script="去除静音，归一化音量",
)

# 获取智能编辑建议
suggestions = agent.suggest_edits("input.mp4")
for s in suggestions:
    print(f"建议: {s['description']} (置信度: {s['confidence']:.0%})")
```

### 流水线模式

```python
from video_edit_agent import Pipeline, Config

# 快速编辑（一键完成）
Pipeline.quick_edit(
    "input.mp4",
    "output.mp4",
    script="去除静音，添加字幕",
)

# 自定义流水线
config = Config.from_file("config.yaml")
pipeline = Pipeline(config)

# 添加处理阶段
from video_edit_agent.pipeline import AnalyzeStage, EditStage, RenderStage

pipeline.add_stage(AnalyzeStage())
pipeline.add_stage(EditStage("分析内容后剪辑"))
pipeline.add_stage(RenderStage("output.mp4"))

result = pipeline.run("input.mp4")
```

### 配置文件

```bash
# 生成默认配置文件
vea init-config -o config.yaml
```

**config.yaml** 示例：

```yaml
analysis:
  enable_scene_detection: true
  enable_silence_detection: true
  scene_threshold: 27.0
  silence_threshold: -50.0
  min_silence_duration: 0.5

edit:
  remove_silence: false
  add_transitions: true
  transition_duration: 0.3
  add_subtitles: false
  output_codec: libx264
  output_preset: medium
  output_crf: 23

ai:
  provider: openai
  api_key: ${OPENAI_API_KEY}
  model: gpt-4o
  temperature: 0.3
```

## 📁 项目结构

```
video-edit-agent/
├── src/video_edit_agent/    # 核心源码
│   ├── agent.py             # 主智能体
│   ├── analyzer.py          # 视频分析器
│   ├── editor.py            # 视频编辑器
│   ├── pipeline.py          # 处理流水线
│   ├── config.py            # 配置管理
│   ├── cli.py               # 命令行界面
│   ├── models/              # 数据模型
│   └── utils/               # 工具模块
├── examples/                # 使用示例
├── docs/                    # 文档
└── src/tests/               # 测试
```

## 🧩 支持的编辑操作

| 操作 | 自然语言指令示例 | 状态 |
|------|----------------|------|
| 去除静音 | "去除静音" / "remove silence" | ✅ |
| 剪辑片段 | "剪辑 0:30 到 1:00" | ✅ |
| 添加字幕 | "添加字幕" / "add subtitles" | ✅ |
| 调整速度 | "2倍速播放" | ✅ |
| 淡入淡出 | "添加淡入淡出" | ✅ |
| 音频归一化 | "统一音量" | ✅ |
| 场景检测 | - | ✅ |
| 转场效果 | - | ✅ |
| AI 内容分析 | - | ✅ (需 API Key) |

## 🔧 开发

```bash
# 克隆仓库
git clone https://github.com/yourusername/video-edit-agent.git
cd video-edit-agent

# 安装开发依赖
pip install -e ".[dev,all]"

# 运行测试
pytest

# 代码格式化
black src/
ruff check src/

# 类型检查
mypy src/video_edit_agent
```

## 🗺️ 路线图

- [ ] Web UI 界面
- [ ] 实时预览
- [ ] 更多 AI 模型支持（本地 LLM）
- [ ] GPU 加速视频处理
- [ ] 模板库（片头/片尾/转场）
- [ ] 多轨道编辑
- [ ] 视频风格迁移
- [ ] 自动 BGM 匹配

## 📄 License

[MIT](LICENSE)

## 🤝 贡献

欢迎提交 Issue 和 PR！
