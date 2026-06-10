# 🎬 视频剪辑智能体 (Video Edit Agent)

> AI 驱动的智能视频剪辑工具，支持自然语言指令、自动内容分析和批量处理。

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

[MIT](../LICENSE)
