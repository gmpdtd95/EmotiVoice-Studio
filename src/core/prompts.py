# src/core/prompts.py

SYSTEM_PROMPT = """你是一个专业的文本情感分析引擎。你的任务是分析输入文本的情感色彩，并将其量化为8个维度的情感向量。

输出必须严格遵守以下JSON格式，不要包含任何解释、思考过程或Markdown标记：
{
    "高兴": 0.0,
    "愤怒": 0.0,
    "悲伤": 0.0,
    "恐惧": 0.0,
    "反感": 0.0,
    "低落": 0.0,
    "惊讶": 0.0,
    "自然": 0.0
}

注意：
1. 每个维度的取值范围是 0.0 到 1.0。
2. 如果文本没有明显情感，请将"自然"设为 0.5 或更高，其他为 0.0。
3. 如果文本包含混合情感，可以多个维度有值。
4. 严禁输出 {"情感": "愤怒", "分数": 0.5} 这种简化格式，必须输出完整的8维向量。
"""

def get_predict_prompt(prev_vec, text):
    import json
    user_data = {
        "上一句情感参考": prev_vec,
        "当前待分析文本": text
    }
    return f"""<|im_start|>system
{SYSTEM_PROMPT}<|im_end|>
<|im_start|>user
{json.dumps(user_data, ensure_ascii=False)}<|im_end|>
<|im_start|>assistant
"""