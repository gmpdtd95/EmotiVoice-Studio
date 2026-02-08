CUSTOM_CSS = """
.gradio-container { background-color: #f8fafc; font-family: 'Segoe UI', sans-serif; }

/* 顶部 */
.header-bar { 
    background: white; border-bottom: 1px solid #e2e8f0; 
    padding: 20px; text-align: center; margin-bottom: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}

/* 通用白卡片 */
.white-card {
    background: white; border: 1px solid #e2e8f0; 
    border-radius: 10px; padding: 20px; 
    box-shadow: 0 2px 5px rgba(0,0,0,0.02);
    margin-bottom: 15px;
}

/* 模型配置表单优化 */
.config-row { display: flex; gap: 20px; align-items: flex-end; }
.status-badge { 
    padding: 5px 10px; border-radius: 5px; font-weight: bold; font-size: 0.9em; 
    text-align: center; min-width: 80px;
}

/* 角色区域 */
.role-area { border-left: 4px solid #10b981; } /* 绿色左边条 */

/* 批量控制台 (中间层) */
.command-panel {
    background: #f0f9ff; /* 极淡蓝 */
    border: 1px solid #bae6fd;
    border-radius: 10px; padding: 20px;
    margin: 20px 0;
}

/* 分镜卡片 */
.segment-card { 
    background: white; border: 1px solid #cbd5e1; border-radius: 8px; 
    padding: 15px; margin-bottom: 12px; border-left: 5px solid #3b82f6;
    transition: all 0.2s;
}
.segment-card:hover { border-color: #93c5fd; box-shadow: 0 4px 10px rgba(0,0,0,0.05); }

/* 按钮颜色 */
.btn-blue { background: #3b82f6 !important; color: white !important; }
.btn-green { background: #10b981 !important; color: white !important; }
.btn-gray { background: #f1f5f9 !important; color: #334155 !important; border: 1px solid #cbd5e1 !important; }

/* Dataframe 高度控制 */
.dataframe-height-200 { height: 200px !important; }
"""