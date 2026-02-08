import gradio as gr
import os
import uuid
import copy
import json
import shutil
import logging
from typing import List, Dict, Any

# 1. 屏蔽无关警告
logging.getLogger("PIL").setLevel(logging.WARNING)
logging.getLogger("huggingface_hub").setLevel(logging.WARNING)

# 2. 导入核心模块
from src.core.engine import EngineManager
from src.utils.file_manager import generate_filename, get_wav_duration

# 3. 全局初始化
engine = EngineManager()
EMO_KEYS = ["高兴", "愤怒", "悲伤", "恐惧", "反感", "低落", "惊讶", "自然"]

# 4. 默认参数配置（关键：随机采样默认关闭 do_sample=False）
DEFAULT_PARAMS = {
    "do_sample": False,  # 随机采样默认关闭
    "temperature": 0.8, 
    "top_p": 0.8, 
    "top_k": 30, 
    "num_beams": 3,
    "repetition_penalty": 1.5, 
    "length_penalty": 0.7, 
    "max_mel_tokens": 1500,
    "emo_alpha": 1.0, 
    "max_text_tokens_per_segment": 150
}

# 5. 自定义CSS样式（适配所有Gradio版本）
CUSTOM_CSS = """
/* 全局样式 */
.gradio-container { 
    background-color: #f8fafc; 
    font-family: 'Microsoft YaHei', 'Segoe UI', sans-serif;
    --gr-primary-color: #3b82f6;
    --gr-secondary-color: #10b981;
}

/* 顶部标题栏 */
.header-bar { 
    background: white; 
    border-bottom: 1px solid #e2e8f0; 
    padding: 20px; 
    text-align: center; 
    margin-bottom: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}

/* 通用卡片 */
.white-card {
    background: white; 
    border: 1px solid #e2e8f0; 
    border-radius: 12px; 
    padding: 24px; 
    box-shadow: 0 2px 8px rgba(0,0,0,0.03);
    margin-bottom: 20px;
}

/* 配置行样式 */
.config-row { 
    display: flex; 
    gap: 16px; 
    align-items: center; 
    margin-top: 12px;
}

/* 状态徽章 */
.status-badge { 
    padding: 6px 12px; 
    border-radius: 6px; 
    font-weight: 600; 
    font-size: 0.9em; 
    text-align: center; 
    min-width: 90px;
}

/* 角色管理区域 */
.role-area { 
    border-left: 4px solid var(--gr-secondary-color); 
}

/* 批量控制台 */
.command-panel {
    background: #f0f9ff; 
    border: 1px solid #bae6fd;
    border-radius: 12px; 
    padding: 20px;
    margin: 20px 0;
}

/* 分镜卡片 */
.segment-card { 
    background: white; 
    border: 1px solid #cbd5e1; 
    border-radius: 10px; 
    padding: 20px; 
    margin-bottom: 16px; 
    border-left: 5px solid var(--gr-primary-color);
    transition: all 0.2s ease;
}
.segment-card:hover { 
    border-color: #93c5fd; 
    box-shadow: 0 6px 12px rgba(0,0,0,0.05); 
}

/* 按钮样式 */
.btn-blue { 
    background: var(--gr-primary-color) !important; 
    color: white !important; 
    border: none !important;
}
.btn-green { 
    background: var(--gr-secondary-color) !important; 
    color: white !important;
    border: none !important;
}
.btn-gray { 
    background: #f1f5f9 !important; 
    color: #334155 !important; 
    border: 1px solid #cbd5e1 !important;
}

/* 角色列表高度 */
.dataframe-height-200 { 
    height: 200px !important; 
    overflow-y: auto !important;
}

/* 配置输入框 */
.config-input { 
    margin-bottom: 10px; 
    border-radius: 6px;
}
"""

def create_ui(config: Dict[str, Any]) -> gr.Blocks:
    """
    创建完整的UI界面（所有面板默认展开+随机采样默认关闭+无报错）
    """
    with gr.Blocks(
        title="EmotiVoice Studio Pro", 
        css=CUSTOM_CSS, 
        theme=gr.themes.Soft()
    ) as app:
        # === 全局状态管理 ===
        roles_state = gr.State([])  # 角色列表
        segments_state = gr.State([])  # 分镜列表
        is_analyzing = gr.State(False)  # 分析状态标记（仅用于禁用分析中操作）
        
        # === 顶部标题 ===
        with gr.Row(elem_classes="header-bar"):
            gr.Markdown("## 🎙️ EmotiVoice Studio Pro - 专业音频合成工作台")

        # === 1. 引擎配置（加载按钮外置，无需下拉） ===
        with gr.Group(elem_classes="white-card"):
            gr.Markdown("### 🛠️ 引擎配置")
            
            # TTS配置区域
            gr.Markdown("#### 🎤 IndexTTS 配置")
            with gr.Accordion("📝 配置项（点击展开/收起）", open=True):  # 默认展开
                with gr.Row():
                    p_root = gr.Textbox(
                        label="项目根目录", 
                        value=config['paths']['indextts_root'],
                        placeholder="请输入IndexTTS项目根目录",
                        elem_classes="config-input"
                    )
                    p_mdir = gr.Textbox(
                        label="模型文件目录", 
                        value=config['paths']['indextts_model_dir'],
                        placeholder="请输入TTS模型存放目录",
                        elem_classes="config-input"
                    )
                p_cfg = gr.Textbox(
                    label="配置文件路径", 
                    value=config['paths']['indextts_config'],
                    placeholder="请输入TTS配置文件（config.json）路径",
                    elem_classes="config-input"
                )
            
            # TTS加载按钮（外置，直接可见）
            with gr.Row(elem_classes="config-row"):
                btn_tts = gr.Button("加载 TTS 模型", size="sm", elem_classes="btn-blue")
                tts_status = gr.HTML("<div class='status-badge' style='background:#fee2e2; color:#b91c1c'>未加载</div>")
            
            # 分隔线（兼容低版本Gradio）
            gr.Markdown("---")
            
            # LLM配置区域
            gr.Markdown("#### 🧠 LLM 情感分析配置")
            with gr.Accordion("📝 配置项（点击展开/收起）", open=True):  # 默认展开
                p_llm = gr.Textbox(
                    label="LLM模型目录", 
                    value=config['paths']['unimo_model_dir'],
                    placeholder="请输入LLM（unimo）模型存放目录",
                    elem_classes="config-input"
                )
            
            # LLM加载按钮（外置，直接可见）
            with gr.Row(elem_classes="config-row"):
                btn_llm = gr.Button("加载 LLM 模型", size="sm", elem_classes="btn-blue")
                llm_status = gr.HTML("<div class='status-badge' style='background:#fee2e2; color:#b91c1c'>未加载</div>")

        # === 2. 剧本输入区域 ===
        with gr.Group(elem_classes="white-card"):
            gr.Markdown("### 📝 1. 剧本输入")
            with gr.Row():
                with gr.Column(scale=5):
                    with gr.Tabs():
                        with gr.Tab("文本模式"):
                            script_in = gr.TextArea(
                                label="剧本内容", 
                                lines=6, 
                                placeholder="张三：你好！\n李四：很高兴认识你。\n(每行一句，支持自动拆分角色和台词)",
                                show_label=False
                            )
                        with gr.Tab("JSON 导入"):
                            script_json_in = gr.Code(
                                language="json", 
                                label="JSON格式剧本", 
                                lines=6,
                                value='[{"role":"张三","text":"你好！"},{"role":"李四","text":"很高兴认识你。"}]'  # 兼容低版本用value
                            )
                with gr.Column(scale=1):
                    btn_analyze = gr.Button("✨ 智能分析", elem_classes="btn-blue", size="lg")
                    btn_load_json = gr.Button("📥 加载 JSON", elem_classes="btn-gray")
                    analyze_status = gr.Textbox(value="就绪", show_label=False, interactive=False)

        # === 3. 角色管理区域 ===
        with gr.Group(elem_classes="white-card role-area"):
            gr.Markdown("### 👥 2. 角色管理")
            with gr.Row():
                # 左侧：角色添加
                with gr.Column(scale=1):
                    with gr.Tabs():
                        with gr.Tab("手动添加"):
                            r_name = gr.Textbox(label="角色名称", placeholder="例如：旁白、张三")
                            r_path = gr.Audio(label="参考音频", type="filepath")
                            btn_add_role = gr.Button("💾 保存角色", elem_classes="btn-green")
                        with gr.Tab("JSON 导入"):
                            role_json_in = gr.Code(
                                language="json", 
                                lines=3, 
                                value='[{"name":"张三","audio_path":"path/to/audio.wav"}]'  # 兼容低版本用value
                            )
                            btn_import_roles = gr.Button("📥 导入角色列表")
                # 右侧：角色列表
                with gr.Column(scale=2):
                    r_table = gr.Dataframe(
                        headers=["角色名", "音频路径"], 
                        datatype=["str", "str"], 
                        interactive=False, 
                        elem_classes="dataframe-height-200"
                    )

        # === 4. 批量合成操作区 ===
        with gr.Group(elem_classes="command-panel"):
            with gr.Row(equal_height=True):
                with gr.Column(scale=2):
                    gr.Markdown("### 🚀 3. 批量合成")
                    gr.Markdown("调整分镜参数后，点击开始批量生成音频")
                with gr.Column(scale=2):
                    with gr.Row():
                        batch_role_sel = gr.Dropdown(choices=[], label="一键填充角色", scale=3)
                        btn_apply_role = gr.Button("应用", scale=1, elem_classes="btn-gray")
                with gr.Column(scale=1):
                    btn_synth_all = gr.Button("▶ 开始合成", elem_classes="btn-green", size="lg")
            batch_status = gr.Textbox(value="等待指令...", show_label=False, interactive=False)

        # === 5. 分镜精调区域（核心：所有面板默认展开，永不缩回） ===
        gr.Markdown("### 🎬 4. 分镜精调")
        with gr.Group() as segments_container:
            @gr.render(inputs=[segments_state, roles_state, is_analyzing])
            def render_segments(
                segments: List[Dict], 
                roles: List[Dict], 
                analyzing: bool
            ):
                """渲染分镜精调面板（所有Accordion默认展开，无状态记忆）"""
                # 无分镜时提示
                if not segments:
                    gr.Markdown("<div style='text-align:center; color:#6b7280; padding:24px;'>暂无分镜，请先导入/分析剧本</div>")
                    return

                # 获取角色列表
                role_names = [r['name'] for r in roles] if roles else ["默认角色"]
                
                # 遍历分镜渲染
                for idx, seg in enumerate(segments):
                    # 确保分镜数据完整
                    seg_uuid = seg.get('uuid', str(uuid.uuid4()))
                    seg['params'] = seg.get('params', copy.deepcopy(DEFAULT_PARAMS))
                    seg['vec'] = seg.get('vec', {k: 0.0 for k in EMO_KEYS})
                    
                    with gr.Group(elem_classes="segment-card", key=seg_uuid):
                        # 分镜标题
                        gr.Markdown(f"#### 分镜 {idx+1} · {seg.get('role', '未知角色')}")
                        
                        # 基础信息行：角色选择 + 音频预览
                        with gr.Row():
                            r_sel = gr.Dropdown(
                                choices=role_names,
                                value=seg.get('role') if seg.get('role') in role_names else role_names[0],
                                label="角色",
                                interactive=True,  # 强制可操作
                                scale=3
                            )
                            out_audio = gr.Audio(
                                value=seg.get('audio'),
                                label="音频预览",
                                type="filepath",
                                interactive=False,
                                scale=5
                            )
                        
                        # 台词文本框
                        txt = gr.Textbox(
                            value=seg.get('text', ''),
                            label="台词内容",
                            lines=2,
                            interactive=True  # 强制可操作
                        )
                        
                        # 情感参数面板（永久展开，无状态记忆）
                        with gr.Accordion("🎨 情感参数 (0.0 - 1.0)", open=True):  # 强制默认展开
                            with gr.Row():
                                for emo_key in EMO_KEYS:
                                    sl = gr.Slider(
                                        0.0, 1.0,
                                        step=0.1,
                                        value=seg['vec'].get(emo_key, 0.0),
                                        label=emo_key,
                                        interactive=True  # 强制可操作
                                    )
                                    # 绑定滑块更新事件（仅更新参数，无面板状态）
                                    sl.release(
                                        lambda v, i=idx, k=emo_key, s=segments: update_emotion(i, k, v, s),
                                        [sl],
                                        [segments_state]
                                    )
                        
                        # 高级参数面板（永久展开，无状态记忆）
                        with gr.Accordion("⚙️ 生成参数", open=True):  # 强制默认展开
                            p = seg['params']
                            with gr.Row():
                                # 采样参数（随机采样默认关闭）
                                with gr.Column():
                                    chk_sample = gr.Checkbox(label="随机采样", value=p['do_sample'], interactive=True)
                                    sl_temp = gr.Slider(0.1, 2.0, value=p['temperature'], label="温度", step=0.1, interactive=True)
                                    sl_top_p = gr.Slider(0.0, 1.0, value=p['top_p'], label="Top-P", step=0.05, interactive=True)
                                # 搜索参数
                                with gr.Column():
                                    sl_top_k = gr.Slider(0, 100, value=p['top_k'], label="Top-K", step=1, interactive=True)
                                    sl_beams = gr.Slider(1, 10, value=p['num_beams'], label="Beam数", step=1, interactive=True)
                                    sl_alpha = gr.Slider(0.0, 1.0, value=p['emo_alpha'], label="情感权重", step=0.1, interactive=True)
                                # 惩罚参数
                                with gr.Column():
                                    sl_rep = gr.Slider(1.0, 5.0, value=p['repetition_penalty'], label="重复惩罚", step=0.1, interactive=True)
                                    sl_len = gr.Slider(0.0, 2.0, value=p['length_penalty'], label="长度惩罚", step=0.1, interactive=True)
                                    sl_mel = gr.Slider(50, 2000, value=p['max_mel_tokens'], label="最大Mel长度", step=10, interactive=True)
                            # 绑定参数更新事件
                            chk_sample.change(lambda v, i=idx, s=segments: update_param(i, 'do_sample', v, s), [chk_sample], [segments_state])
                            sl_temp.release(lambda v, i=idx, s=segments: update_param(i, 'temperature', v, s), [sl_temp], [segments_state])
                            sl_top_p.release(lambda v, i=idx, s=segments: update_param(i, 'top_p', v, s), [sl_top_p], [segments_state])
                            sl_top_k.release(lambda v, i=idx, s=segments: update_param(i, 'top_k', v, s), [sl_top_k], [segments_state])
                            sl_beams.release(lambda v, i=idx, s=segments: update_param(i, 'num_beams', v, s), [sl_beams], [segments_state])
                            sl_alpha.release(lambda v, i=idx, s=segments: update_param(i, 'emo_alpha', v, s), [sl_alpha], [segments_state])
                            sl_rep.release(lambda v, i=idx, s=segments: update_param(i, 'repetition_penalty', v, s), [sl_rep], [segments_state])
                            sl_len.release(lambda v, i=idx, s=segments: update_param(i, 'length_penalty', v, s), [sl_len], [segments_state])
                            sl_mel.release(lambda v, i=idx, s=segments: update_param(i, 'max_mel_tokens', v, s), [sl_mel], [segments_state])
                        
                        # 单句生成按钮
                        btn_play = gr.Button("▶ 生成当前句", size="sm", variant="secondary", interactive=True)
                        btn_play.click(
                            lambda i=idx, s=segments, r=roles: generate_single(i, s, r, config['paths']['output_dir']),
                            [],
                            [out_audio, segments_state]
                        )
                        
                        # 绑定角色和文本更新
                        r_sel.change(lambda v, i=idx, s=segments: update_seg_role(i, v, s), [r_sel], [segments_state])
                        txt.change(lambda v, i=idx, s=segments: update_seg_text(i, v, s), [txt], [segments_state])

        # === 辅助函数定义 ===
        def update_emotion(idx: int, emo_key: str, value: float, segments: List[Dict]) -> List[Dict]:
            """更新分镜情感参数"""
            if idx < len(segments):
                segments[idx]['vec'][emo_key] = float(value)
            return segments

        def update_param(idx: int, param_key: str, value: Any, segments: List[Dict]) -> List[Dict]:
            """更新分镜生成参数"""
            if idx < len(segments):
                segments[idx]['params'][param_key] = value
            return segments

        def update_seg_role(idx: int, role: str, segments: List[Dict]) -> List[Dict]:
            """更新分镜角色"""
            if idx < len(segments):
                segments[idx]['role'] = role
            return segments

        def update_seg_text(idx: int, text: str, segments: List[Dict]) -> List[Dict]:
            """更新分镜文本"""
            if idx < len(segments):
                segments[idx]['text'] = text
            return segments

        def generate_single(idx: int, segments: List[Dict], roles: List[Dict], output_dir: str) -> tuple:
            """生成单句音频"""
            try:
                seg = segments[idx]
                # 获取角色音频路径
                role_path = next((r['audio_path'] for r in roles if r['name'] == seg['role']), None)
                if not role_path:
                    raise gr.Error("该角色无参考音频，请先添加角色音频")
                
                # 确保输出目录存在
                os.makedirs(output_dir, exist_ok=True)
                temp_path = os.path.join(output_dir, f"temp_{seg['uuid']}.wav")
                
                # 调用引擎生成音频
                engine.synthesize(seg['text'], role_path, seg['vec'], seg['params'], temp_path)
                
                # 重命名文件
                dur = get_wav_duration(temp_path)
                final_name = generate_filename("{idx}_{role}_{text}", idx+1, seg['role'], seg['text'], dur)
                final_path = os.path.join(output_dir, final_name)
                
                # 移动文件（覆盖原有文件）
                if os.path.exists(final_path):
                    os.remove(final_path)
                shutil.move(temp_path, final_path)
                
                # 更新分镜音频路径
                segments[idx]['audio'] = final_path
                return final_path, segments
            except Exception as e:
                raise gr.Error(f"生成失败：{str(e)}")

        # === 核心业务逻辑 ===
        # 锁定/解锁组件列表
        lockable_components = [
            btn_tts, btn_llm, btn_analyze, btn_add_role, btn_synth_all, btn_load_json,
            r_name, r_path, btn_add_role, role_json_in, btn_import_roles, batch_role_sel,
            btn_apply_role
        ]

        def lock_ui() -> list:
            """锁定所有交互组件"""
            return [gr.update(interactive=False) for _ in lockable_components]

        def unlock_ui() -> list:
            """解锁所有交互组件"""
            return [gr.update(interactive=True) for _ in lockable_components]

        # 加载TTS模型
        def load_tts_safe(root: str, mdir: str, cfg: str) -> list:
            """安全加载TTS模型（带状态反馈）"""
            yield lock_ui() + ["<div class='status-badge' style='background:#fef3c7; color:#d97706'>⏳ 加载中</div>"]
            msg = engine.load_tts_model(root, mdir, cfg)
            if "成功" in msg:
                yield unlock_ui() + ["<div class='status-badge' style='background:#d1fae5; color:#059669'>🟢 已加载</div>"]
            else:
                yield unlock_ui() + [f"<div class='status-badge' style='background:#fee2e2; color:#b91c1c'>❌ 失败</div>"]
        
        btn_tts.click(load_tts_safe, [p_root, p_mdir, p_cfg], lockable_components + [tts_status])

        # 加载LLM模型
        def load_llm_safe(llm_path: str) -> list:
            """安全加载LLM模型（带状态反馈）"""
            yield lock_ui() + ["<div class='status-badge' style='background:#fef3c7; color:#d97706'>⏳ 加载中</div>"]
            msg = engine.load_llm_model(llm_path)
            if "成功" in msg:
                yield unlock_ui() + ["<div class='status-badge' style='background:#d1fae5; color:#059669'>🟢 已加载</div>"]
            else:
                yield unlock_ui() + [f"<div class='status-badge' style='background:#fee2e2; color:#b91c1c'>❌ 失败</div>"]

        btn_llm.click(load_llm_safe, [p_llm], lockable_components + [llm_status])

        # 添加角色
        def add_role_fn(name: str, path: str, current: List[Dict]) -> tuple:
            """添加角色到角色列表"""
            if not name or not path:
                return current, current, gr.update()
            # 去重后添加
            new_list = [r for r in current if r['name'] != name]
            new_list.append({"name": name, "audio_path": path})
            table_data = [[r['name'], r['audio_path']] for r in new_list]
            return new_list, table_data, gr.update(choices=[r['name'] for r in new_list])

        btn_add_role.click(add_role_fn, [r_name, r_path, roles_state], [roles_state, r_table, batch_role_sel])

        # 导入角色JSON
        def import_roles_json(json_str: str, current: List[Dict]) -> tuple:
            """从JSON导入角色列表"""
            try:
                data = json.loads(json_str)
                if not isinstance(data, list):
                    raise ValueError("JSON必须是数组格式")
                current = data
                table_data = [[r.get('name'), r.get('audio_path')] for r in current]
                choices = [r.get('name') for r in current]
                gr.Info(f"成功导入 {len(data)} 个角色")
                return current, table_data, gr.update(choices=choices)
            except Exception as e:
                raise gr.Error(f"导入失败：{str(e)}")

        btn_import_roles.click(import_roles_json, [role_json_in, roles_state], [roles_state, r_table, batch_role_sel])

        # 智能分析剧本
        def analyze_generator(text: str) -> list:
            """智能分析剧本，生成分镜（异步生成器）"""
            # 标记为分析中
            yield lock_ui() + [gr.update(interactive=False), [], "⏳ 正在分析剧本...", gr.update(value=True)]
            
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            segs = []
            curr_vec = {k: 0.0 for k in EMO_KEYS}
            last_role = "未知角色"

            for i, line in enumerate(lines):
                role = last_role
                content = line
                # 拆分角色和台词
                if "：" in line:
                    parts = line.split("：", 1)
                    if len(parts[0]) < 10 and parts[1]:
                        role, content = parts[0].strip(), parts[1].strip()
                        last_role = role
                elif ":" in line:
                    parts = line.split(":", 1)
                    if len(parts[0]) < 10 and parts[1]:
                        role, content = parts[0].strip(), parts[1].strip()
                        last_role = role
                
                # 情感分析（LLM加载成功时）
                try:
                    if engine.llm_loaded:
                        pred = engine.predict_emotion(curr_vec, content)
                        if isinstance(pred, dict):
                            curr_vec = pred
                except Exception:
                    pass

                # 创建分镜
                segs.append({
                    "id": i,
                    "uuid": str(uuid.uuid4()),
                    "text": content,
                    "role": role,
                    "vec": copy.deepcopy(curr_vec),
                    "audio": None,
                    "params": copy.deepcopy(DEFAULT_PARAMS)
                })
                
                yield lock_ui() + [segs, f"分析进度：{i+1}/{len(lines)}", gr.update(value=True)]

            # 分析完成（强制解锁）
            unlock_list = unlock_ui()
            unlock_list.extend([segs, "✅ 分析完成，可开始精调参数", gr.update(value=False)])
            yield unlock_list

        btn_analyze.click(
            analyze_generator,
            [script_in],
            lockable_components + [segments_state, analyze_status, is_analyzing]
        )

        # 加载JSON剧本
        def load_segments_json(json_str: str) -> List[Dict]:
            """从JSON加载分镜列表"""
            try:
                data = json.loads(json_str)
                segs = []
                for i, item in enumerate(data):
                    segs.append({
                        "id": i,
                        "uuid": str(uuid.uuid4()),
                        "text": item.get('text', ''),
                        "role": item.get('role', '未知角色'),
                        "vec": item.get('vec', {k: 0.0 for k in EMO_KEYS}),
                        "audio": None,
                        "params": item.get('params', copy.deepcopy(DEFAULT_PARAMS))
                    })
                gr.Info(f"成功加载 {len(segs)} 条分镜")
                return segs
            except Exception as e:
                raise gr.Error(f"加载失败：{str(e)}")

        btn_load_json.click(load_segments_json, [script_json_in], [segments_state])

        # 批量填充角色
        def batch_apply_role(role_name: str, segments: List[Dict]) -> List[Dict]:
            """批量为所有分镜设置角色"""
            for s in segments:
                s['role'] = role_name
            return segments

        btn_apply_role.click(batch_apply_role, [batch_role_sel, segments_state], [segments_state])

        # 批量合成音频（移除progress，兼容低版本）
        def batch_synth(segments: List[Dict], roles: List[Dict]) -> list:
            """批量合成所有分镜音频"""
            if not segments:
                yield unlock_ui() + [segments, "❌ 无分镜数据"]
                return
            
            yield lock_ui() + [segments, "⏳ 开始批量合成..."]
            
            role_map = {r['name']: r['audio_path'] for r in roles}
            out_dir = config['paths']['output_dir']
            os.makedirs(out_dir, exist_ok=True)
            success_count = 0

            for i, seg in enumerate(segments):
                # 移除progress，用状态文本反馈
                yield lock_ui() + [segments, f"合成中：{i+1}/{len(segments)}"]
                role_path = role_map.get(seg['role'])
                if not role_path:
                    logging.warning(f"分镜 {i+1} 无角色音频，跳过")
                    continue
                
                try:
                    temp_path = os.path.join(out_dir, f"temp_{seg['uuid']}.wav")
                    engine.synthesize(seg['text'], role_path, seg['vec'], seg['params'], temp_path)
                    
                    dur = get_wav_duration(temp_path)
                    final_name = generate_filename("{idx}_{role}_{text}", i+1, seg['role'], seg['text'], dur)
                    final_path = os.path.join(out_dir, final_name)
                    
                    if os.path.exists(final_path):
                        os.remove(final_path)
                    shutil.move(temp_path, final_path)
                    
                    segments[i]['audio'] = final_path
                    success_count += 1
                    yield lock_ui() + [segments, f"合成中：{success_count}/{len(segments)}"]
                except Exception as e:
                    logging.error(f"分镜 {i+1} 合成失败：{e}")
                    yield lock_ui() + [segments, f"合成失败：第 {i+1} 句出错，{str(e)[:30]}"]

            yield unlock_ui() + [segments, f"✅ 批量合成完成：成功 {success_count}/{len(segments)} 句"]

        btn_synth_all.click(
            batch_synth,
            [segments_state, roles_state],
            lockable_components + [segments_state, batch_status]
        )

    return app

# 兼容旧版本导入
if __name__ == "__main__":
    # 测试配置（实际使用时替换为真实配置）
    test_config = {
        "paths": {
            "indextts_root": "",
            "indextts_model_dir": "",
            "indextts_config": "",
            "unimo_model_dir": "",
            "output_dir": "./outputs"
        },
        "naming": {
            "default_template": "{idx}_{role}_{text}"
        }
    }
    app = create_ui(test_config)
    app.launch(server_name="0.0.0.0", server_port=7860)