# 🎙️ EmotiVoice Studio

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Gradio](https://img.shields.io/badge/UI-Gradio%204.x-orange)](https://gradio.app/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**EmotiVoice Studio** 是一个基于本地大模型的智能情感语音合成工作台。它结合了 **Qwen** 的上下文情感理解能力与 **IndexTTS** 的高保真语音克隆技术，旨在为创作者提供能够精准控制情感流动的语音合成体验。


## ✨ 核心特性（v0.1）

- **🧠 上下文情感感知**：基于 LLM 分析剧本，自动推断每句台词的情感向量，支持上文情感残留（心理阻尼）。
- **🎭 角色库管理**：可视化的角色管理系统，支持多角色音色配置与一键调用。
- **🎛️ 细粒度控制**：支持对每一分镜进行“语速”、“情感权重”及 8 维情感向量（高兴、愤怒、悲伤等）的微调。
- **🚀 步进式工作流**：剧本输入 -> 智能分析 -> 批量合成 -> 自动打包下载，流畅的生产体验。
- **🛠️ 模块化架构**：核心引擎与 UI 分离，配置与代码分离，支持热修改配置。

![界面截图](assets/模型和文本.png) 

![界面截图](assets/角色.jpg) 

![界面截图](assets/单句精调.png) 

## ⚙️ 环境要求
- **虚拟环境**:建议使用IndexTTS的环境直接运行，避免硬盘空间占用，降低管理复杂度
- **OS**: Windows 10/11 (Linux 未测试但理论支持)
- **GPU**: NVIDIA 显卡 (建议显存 ≥ 12GB，推荐 RTX 3090/4090)
- **Python**: 3.10+
- **CUDA**: 12.8
- **External Tools**: [FFmpeg](https://ffmpeg.org/) (必须安装并添加到 PATH)

## 📦 安装指南

### 1. 克隆项目
```bash
git clone https://github.com/gmpdtd95/EmotiVoice-Studio.git
```

### 2. 安装依赖
```bash
# 建议使用IndexTTS的环境直接运行
# 环境安装可参考其安装文档
```

### 3. 模型准备
本项目依赖外部模型权重，请确保你已拥有以下模型：
1. **IndexTTS 模型**：Github官方项目下载。
2. **Unimo-Qwen**：(https://huggingface.co/sdsds222moyu/Unimo-indexTTS2-emotext)。

### 4. 配置文件
修改 `config/settings.example.yaml为config/settings.yaml`，填入相关内容：
```yaml
advanced:
  use_cuda_kernel: False # 如果没有安装 C++ 编译环境，请务必设为 False
```

## 🚀 运行
```bash
Yourpath\indextts\.venv\Scripts\Activate.ps1
cd EmotiVoice-Studio
python ./main.py
```
启动后，浏览器自动打开 `http://127.0.0.1:7860`。

## 🚀 版本迭代计划
| 版本 | 状态 | 核心架构 | 核心目标 | 关键特性规划 |
|------|------|----------|----------|--------------|
| v0.1 | 已发布（当前） | Python + Gradio 4.x（单体架构） | 核心功能验证，完成基础生产流程 | 剧本分析、情感分镜、角色管理、批量合成、基础容错 |
| v0.2 | 规划中 | Python (FastAPI) + HTML/CSS/JS（前后端分离） | 体验升级，解决UI定制化问题 | 移除Gradio依赖、自定义UI（面板永久展开/无缩回）、异步生成、中止合成、显存管理 |
| v1.0 | 规划中 | 前后端分离 + 模块化扩展 | 生产级稳定可用 | 长文本自动切分、文本归一化、多模型适配、音频编辑、配置可视化 |

### 核心迭代方向
- **v0.1**：聚焦核心功能闭环，验证情感语音合成的完整工作流，解决基础兼容性问题；
- **v0.2**：重构UI层，通过前后端分离摆脱Gradio限制，优化交互体验和资源管理；
- **v1.0**：完善生产级特性，提升鲁棒性和扩展性，支持更多场景化需求。

## 📂 目录结构
```
EmotiVoice-Studio/
├── config/             # 配置文件（支持热修改）
├── src/
│   ├── core/           # 核心推理引擎（模型加载/音频生成/情感分析）
│   ├── ui/             # v0.1 UI 层（Gradio 界面逻辑）
│   └── utils/          # 工具函数（音频处理/文件管理/日志/容错）
├── main.py             # v0.1 启动入口（Gradio 服务）
└── README.md           # 项目说明
```
> **v0.2 目录规划**：新增 HTML/CSS/JS 前端，封装 FastAPI 接口。

## ⚠️ 常见问题

**Q: 报错 h11._util.LocalProtocolError 或 KeyError: 7?**  
A: 这是 Gradio 在高并发渲染时的已知问题。本项目已针对性修复，请确保不要在分析过程中频繁刷新页面。v0.2 移除 Gradio 后将彻底解决。

**Q: 报错 JSON decode failed?**  
A: LLM 偶尔会输出非标 JSON。引擎内置了多重清洗机制（Regex + AST），通常能自动修复。如果依然报错，请检查 logs 目录下的运行日志。

**Q: 报错 Failed to load custom CUDA kernel?**  
A: 请在 `config/settings.yaml` 中设置 `use_cuda_kernel: False`。

**Q: 加载模型失败？**  
A: IndexTTS 依赖组件默认从 Hugging Face Hub 拉取元数据，可通过 `export HF_ENDPOINT=https://hf-mirror.com` 配置国内镜像，或直接指定本地模型路径。

**Q: 分镜精调面板自动缩回？**  
A: v0.1 因 Gradio 版本兼容问题暂存在此体验问题，v0.2 改用自定义 HTML 前端后将完全解决。

## 🛠️ 进阶优化方向（v0.2/v1.0 规划）
### A. 显存管理（适配低显存设备）
支持手动卸载模型释放显存（执行 `del self.tts_model; torch.cuda.empty_cache()`），并添加“卸载模型”按钮。

### B. 文本前端处理（提升合成效果）
集成 `cn2an` 库实现数字转汉字归一化（如「2026年」→「二零二六年」），优化 IndexTTS 对数字、特殊符号的合成效果。

### C. 合成控制增强
- 新增“中止生成”功能；
- 长文本自动切分：检测超长台词，按标点自动切分为多个分镜，共享角色和情感配置。

### D. 交互体验升级
- 异步生成：通过 WebSocket 实时反馈合成进度，避免前端阻塞。


## 🤝 贡献与反馈
### 使用声明：
 - 复用 / 二次开发本项目时，请保留原项目的致谢信息和开源协议（MIT）；
 - 如使用模型，需要遵守相应模型的许可；
 - 因使用本项目产生的任何问题（如模型侵权、音频合规等），均由使用者自行承担责任。
### 建议与反馈
如果你在使用过程中遇到问题、有功能建议或优化思路，欢迎通过以下方式参与：
 - 提交 Issue：在 GitHub 仓库中新建 Issue，详细描述问题现象、复现步骤、环境信息（Python 版本 / CUDA 版本 / 报错日志）；
 - 功能建议：Issue 中标注「Feature Request」，说明建议的功能场景、核心需求和预期效果；
 - 代码贡献：欢迎 Fork 仓库后提交 PR，优先修复已知 Bug 或实现 v0.2/v1.0 规划中的特性，提交前请确保代码可运行且无核心报错；
 - 交流讨论：可在 Issue 中发起技术讨论。


## 🤝 致谢
本项目基于以下开源项目构建：
- [IndexTTS](https://github.com/index-tts/index-tts)
- [Unimo-Qwen](https://huggingface.co/)
- [Gradio](https://gradio.app/)

本项目部分灵感及代码来源于：
- [Unimo-indexTTS2-emotext](https://huggingface.co/sdsds222moyu/Unimo-indexTTS2-emotext)


## 📄 License
MIT License
### 第三方依赖协议
- [Unimo-Qwen](https://huggingface.co/sdsds222moyu/Unimo-indexTTS2-emotext)：AGPL-3.0 协议；
- [IndexTTS](https://github.com/index-tts/index-tts)：Apache 2.0 协议；
- [Gradio](https://gradio.app/)：Apache 2.0 协议；
- 使用上述依赖需遵守其对应协议，本项目主体代码遵循 MIT 协议。