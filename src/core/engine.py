import sys
import os
import torch
import json
import re
import ast
import time
import logging
from src.core.prompts import get_predict_prompt

# 屏蔽干扰日志
logging.getLogger("torch.utils.cpp_extension").setLevel(logging.ERROR)
logging.getLogger("transformers").setLevel(logging.ERROR)

from src.utils.audio_tools import convert_to_22k_mono
from src.utils.logger import get_logger

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
logger = get_logger("EmotiVoice.Engine")

class EngineManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EngineManager, cls).__new__(cls)
            cls._instance.tts_model = None
            cls._instance.emo_tokenizer = None
            cls._instance.emo_model = None
            cls._instance.tts_loaded = False
            cls._instance.llm_loaded = False
        return cls._instance

    def _inject_path(self, root_path):
        if root_path and os.path.exists(root_path):
            if root_path not in sys.path:
                sys.path.insert(0, root_path)

    def load_tts_model(self, root_path, model_dir, config_path, use_cuda=False):
        if self.tts_loaded: return "✅ TTS 已就绪"
        try:
            self._inject_path(root_path)
            try: from indextts.infer_v2 import IndexTTS2
            except ImportError:
                try: from infer_v2 import IndexTTS2
                except ImportError: return "❌ 无法导入 IndexTTS"

            if torch.cuda.is_available(): torch.cuda.empty_cache()
            
            logger.info("Loading IndexTTS...")
            self.tts_model = IndexTTS2(
                cfg_path=config_path, model_dir=model_dir,
                use_fp16=True, use_cuda_kernel=use_cuda 
            )
            self.tts_loaded = True
            return "✅ IndexTTS 加载成功"
        except Exception as e:
            return f"❌ TTS 加载失败: {str(e)}"

    def load_llm_model(self, model_path):
        if self.llm_loaded: return "✅ LLM 已就绪"
        try:
            logger.info(f"Loading LLM from {model_path}...")
            from transformers import AutoModelForCausalLM, AutoTokenizer
            self.emo_tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
            self.emo_model = AutoModelForCausalLM.from_pretrained(
                model_path, torch_dtype=torch.float16, device_map="cuda:0", trust_remote_code=True
            )
            self.emo_model.eval()
            self.llm_loaded = True
            return "✅ 情感引擎加载成功"
        except Exception as e:
            return f"❌ LLM 加载失败: {str(e)}"

    def _sanitize_value(self, val):
        try:
            if isinstance(val, (list, tuple)): val = val[0]
            if hasattr(val, 'item'): val = val.item()
            return max(0.0, min(1.0, float(val)))
        except: return 0.0

    def _robust_json_parse(self, text):
        try:
            if '</think>' in text: text = text.split('</think>')[-1]
            text = re.sub(r'<think>.*', '', text, flags=re.DOTALL) 
            text = re.sub(r'```json\s*', '', text, flags=re.IGNORECASE)
            text = re.sub(r'```', '', text)
            
            start = text.find('{')
            end = text.rfind('}')
            if start == -1 or end == -1: return None
            
            json_str = text[start:end+1].replace('：', ':').replace('，', ',')
            try: return json.loads(json_str)
            except: 
                try: return ast.literal_eval(json_str)
                except: return None
        except: return None

    def predict_emotion(self, prev_vec, text):
        default_result = {"高兴": 0.0, "愤怒": 0.0, "悲伤": 0.0, "恐惧": 0.0, "反感": 0.0, "低落": 0.0, "惊讶": 0.0, "自然": 0.0}
        
        if not text or len(text.strip()) < 1: return default_result
        if not self.emo_model: return default_result

        try:
            prompt = get_predict_prompt(prev_vec, text[:200])
            inputs = self.emo_tokenizer([prompt], return_tensors="pt").to("cuda")
            
            with torch.no_grad():
                outputs = self.emo_model.generate(
                    **inputs, max_new_tokens=512, do_sample=False, 
                    pad_token_id=self.emo_tokenizer.eos_token_id
                )
            
            response = self.emo_tokenizer.decode(outputs[0][len(inputs["input_ids"][0]):], skip_special_tokens=True)
            print(f"----------\n[LLM Output]\n{response}\n----------")
            
            parsed = self._robust_json_parse(response)
            
            if parsed:
                if any(k in parsed for k in default_result.keys()):
                    final_res = {k: self._sanitize_value(parsed.get(k, 0.0)) for k in default_result.keys()}
                    return final_res
                
                # 兼容旧格式
                if "情感" in parsed and "分数" in parsed:
                     emo_key = parsed["情感"]
                     score = self._sanitize_value(parsed["分数"])
                     for k in default_result.keys():
                         if k in emo_key:
                             default_result[k] = score
                             return default_result
            
            return default_result

        except Exception as e:
            print(f"[LLM ERR] {e}")
            return default_result
        finally:
            if torch.cuda.is_available(): torch.cuda.empty_cache()

    def synthesize(self, text, ref_audio, emo_vec, params, output_path):
        if not self.tts_model: raise RuntimeError("TTS未加载")
        
        print(f"----------\n[TTS Synthesis]\nText: {text[:20]}...\nRef: {os.path.basename(ref_audio)}\nParams: {params}\n----------")

        processed_ref = ref_audio
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            temp_name = f"ref_{int(time.time()*1000)}.wav"
            temp_dir = os.path.join(os.path.dirname(output_path), "temp_convert")
            os.makedirs(temp_dir, exist_ok=True)
            processed_ref = os.path.join(temp_dir, temp_name)
            convert_to_22k_mono(ref_audio, processed_ref)
        except:
            processed_ref = ref_audio 

        emo_list = [self._sanitize_value(emo_vec.get(k, 0.0)) for k in ["高兴", "愤怒", "悲伤", "恐惧", "反感", "低落", "惊讶", "自然"]]
        
        # === 官方参数完整映射 ===
        infer_kwargs = {
            # 采样设置
            "do_sample": True,
            "temperature": 0.8,
            "top_p": 0.8,
            "top_k": 30,
            "num_beams": 3,
            # 惩罚设置
            "repetition_penalty": 1.5,
            "length_penalty": 0.7,
            # 其他
            "max_mel_tokens": 1500,
            "emo_alpha": 1.0,
            "max_text_tokens_per_segment": 150 # 分句控制
        }
        
        # 覆盖参数
        if params:
            for k, v in params.items():
                if v is not None: infer_kwargs[k] = v

        try:
            self.tts_model.infer(
                spk_audio_prompt=processed_ref,
                text=text, output_path=output_path,
                emo_vector=emo_list, verbose=False, **infer_kwargs
            )
            # 强制文件同步检查
            timeout = 0
            while not os.path.exists(output_path) and timeout < 20:
                time.sleep(0.1); timeout += 1
            if not os.path.exists(output_path) or os.path.getsize(output_path) < 100:
                raise RuntimeError("生成异常(空文件)")
            return output_path
        except Exception as e:
            raise e