"""
结构化日志模块
提供JSON格式的日志记录功能，支持敏感信息脱敏
一个处理流程生成一个日志文件，文件名包含序号
日志格式清晰，便于问题排查
"""

import json
import time
import traceback
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
import re
import threading
import os


SENSITIVE_FIELDS = [
    'password', 'passwd', 'pwd', 'secret', 'token', 'api_key', 'apikey',
    'credential', 'auth', 'authorization', 'private_key', 'access_token',
    'refresh_token', 'session_id', 'cookie', 'ssn', 'social_security',
    'credit_card', 'card_number', 'cvv', 'pin'
]

PII_PATTERNS = [
    (r'\b\d{17}[\dXx]\b', 'ID_CARD'),
    (r'\b1[3-9]\d{9}\b', 'PHONE'),
    (r'\b[\w\.-]+@[\w\.-]+\.\w+\b', 'EMAIL'),
    (r'\b\d{15,19}\b', 'CARD_NUMBER'),
]


class GlobalSequenceCounter:
    """全局序号计数器"""
    _instance = None
    _lock = threading.Lock()
    _counter = 0
    _session_id = None
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def get_next(cls) -> int:
        """获取下一个序号"""
        with cls._lock:
            cls._counter += 1
            return cls._counter
    
    @classmethod
    def get_session_id(cls) -> str:
        """获取会话ID"""
        if cls._session_id is None:
            cls._session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        return cls._session_id
    
    @classmethod
    def reset(cls):
        """重置计数器（新会话开始时调用）"""
        with cls._lock:
            cls._counter = 0
            cls._session_id = datetime.now().strftime("%Y%m%d_%H%M%S")


class StructuredLogger:
    """结构化日志记录器"""
    
    _file_handles: Dict[str, Any] = {}
    _file_lock = threading.Lock()
    
    def __init__(self, log_dir: str = "/home/fengchen/projects/agent/logs", module_name: str = "agent"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.module_name = module_name
        self.sequence_counter = GlobalSequenceCounter()
        self.current_step: Optional[Dict[str, Any]] = None
        self._local_sequence = 0
        self._current_file: Optional[str] = None
    
    def _mask_sensitive(self, data: Any, depth: int = 0) -> Any:
        """脱敏敏感信息"""
        if depth > 10:
            return "[MAX_DEPTH]"
        
        if isinstance(data, dict):
            masked = {}
            for key, value in data.items():
                key_lower = key.lower()
                if any(sensitive in key_lower for sensitive in SENSITIVE_FIELDS):
                    masked[key] = "***MASKED***"
                else:
                    masked[key] = self._mask_sensitive(value, depth + 1)
            return masked
        elif isinstance(data, list):
            return [self._mask_sensitive(item, depth + 1) for item in data]
        elif isinstance(data, str):
            masked_str = data
            for pattern, pii_type in PII_PATTERNS:
                masked_str = re.sub(pattern, f"[{pii_type}_MASKED]", masked_str)
            return masked_str
        else:
            return data
    
    def _get_log_file_path(self) -> Path:
        """获取日志文件路径（一个会话一个文件）"""
        session_id = self.sequence_counter.get_session_id()
        filename = f"{session_id}_agent_flow.jsonl"
        return self.log_dir / filename
    
    def _write_log(self, log_entry: Dict[str, Any]):
        """写入日志文件"""
        try:
            filepath = self._get_log_file_path()
            
            with self._file_lock:
                with open(filepath, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(log_entry, ensure_ascii=False, default=str) + '\n')
        except Exception as e:
            print(f"日志写入失败: {e}")
    
    def start_step(
        self,
        step_name: str,
        input_params: Dict[str, Any] = None,
        metadata: Dict[str, Any] = None
    ) -> str:
        """开始步骤记录"""
        self._local_sequence = self.sequence_counter.get_next()
        
        self.current_step = {
            "seq": self._local_sequence,
            "step": step_name,
            "module": self.module_name,
            "start": datetime.now().isoformat(),
            "end": None,
            "duration_ms": None,
            "input": self._mask_sensitive(input_params or {}),
            "output": {},
            "status": "running",
            "error": None,
            "stack": None,
            "session": self.sequence_counter.get_session_id()
        }
        return step_name
    
    def end_step(
        self,
        output_result: Dict[str, Any] = None,
        status: str = "success",
        error_message: str = None,
        error_stack: str = None
    ):
        """结束步骤记录"""
        if not self.current_step:
            return
        
        self.current_step["end"] = datetime.now().isoformat()
        
        start = datetime.fromisoformat(self.current_step["start"])
        end = datetime.fromisoformat(self.current_step["end"])
        self.current_step["duration_ms"] = round((end - start).total_seconds() * 1000, 2)
        
        self.current_step["output"] = self._mask_sensitive(output_result or {})
        self.current_step["status"] = status
        self.current_step["error"] = error_message
        self.current_step["stack"] = error_stack
        
        self._write_log(self.current_step)
        self.current_step = None
    
    def log_step(
        self,
        step_name: str,
        input_params: Dict[str, Any] = None,
        output_result: Dict[str, Any] = None,
        status: str = "success",
        error_message: str = None,
        error_stack: str = None,
        duration_ms: float = None,
        metadata: Dict[str, Any] = None
    ):
        """单次步骤日志记录"""
        sequence = self.sequence_counter.get_next()
        
        log_entry = {
            "seq": sequence,
            "step": step_name,
            "module": self.module_name,
            "start": datetime.now().isoformat(),
            "end": datetime.now().isoformat(),
            "duration_ms": duration_ms or 0,
            "input": self._mask_sensitive(input_params or {}),
            "output": self._mask_sensitive(output_result or {}),
            "status": status,
            "error": error_message,
            "stack": error_stack,
            "session": self.sequence_counter.get_session_id()
        }
        self._write_log(log_entry)
    
    def log_exception(self, step_name: str, exception: Exception, input_params: Dict[str, Any] = None):
        """记录异常"""
        self.log_step(
            step_name=step_name,
            input_params=input_params,
            output_result={},
            status="failed",
            error_message=str(exception),
            error_stack=traceback.format_exc()
        )
    
    def log_external_call(
        self,
        service_name: str,
        endpoint: str,
        request_data: Dict[str, Any] = None,
        response_data: Dict[str, Any] = None,
        status: str = "success",
        duration_ms: float = 0,
        error_message: str = None
    ):
        """记录外部接口调用"""
        self.log_step(
            step_name=f"api.{service_name}",
            input_params={"endpoint": endpoint, "request": request_data},
            output_result={"response": response_data},
            status=status,
            duration_ms=duration_ms,
            error_message=error_message
        )
    
    def log_data_operation(
        self,
        operation: str,
        source: str,
        target: str = None,
        record_count: int = 0,
        status: str = "success",
        duration_ms: float = 0,
        error_message: str = None
    ):
        """记录数据操作"""
        self.log_step(
            step_name=f"data.{operation}",
            input_params={"source": source},
            output_result={"target": target, "count": record_count},
            status=status,
            duration_ms=duration_ms,
            error_message=error_message
        )
    
    def log_state_transition(
        self,
        from_state: str,
        to_state: str,
        trigger: str,
        context: Dict[str, Any] = None,
        status: str = "success"
    ):
        """记录状态转换"""
        self.log_step(
            step_name="state_change",
            input_params={"from": from_state, "trigger": trigger},
            output_result={"to": to_state},
            status=status
        )


class StepTimer:
    """步骤计时器"""
    
    def __init__(self, logger: StructuredLogger, step_name: str, input_params: Dict[str, Any] = None):
        self.logger = logger
        self.step_name = step_name
        self.input_params = input_params or {}
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        self.logger.start_step(self.step_name, self.input_params)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration_ms = (time.time() - self.start_time) * 1000 if self.start_time else 0
        
        if exc_type:
            self.logger.end_step(
                output_result={},
                status="failed",
                error_message=str(exc_val),
                error_stack=''.join(traceback.format_exception(exc_type, exc_val, exc_tb))
            )
        else:
            self.logger.end_step(
                output_result={},
                status="success"
            )
        
        return False


def get_logger(module_name: str) -> StructuredLogger:
    """获取日志记录器"""
    return StructuredLogger(module_name=module_name)


def reset_log_sequence():
    """重置日志序号（用于新会话）"""
    GlobalSequenceCounter.reset()


def print_log_summary(log_file: str = None):
    """打印日志摘要"""
    log_dir = Path("/home/fengchen/projects/agent/logs")
    
    if log_file:
        files = [log_dir / log_file]
    else:
        files = sorted(log_dir.glob("*.jsonl"))
    
    for filepath in files:
        print(f"\n{'='*70}")
        print(f"日志文件: {filepath.name}")
        print('='*70)
        
        steps = []
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    steps.append(json.loads(line.strip()))
                except:
                    pass
        
        if not steps:
            print("无日志记录")
            continue
        
        print(f"\n{'序号':<6} {'步骤':<30} {'模块':<20} {'状态':<8} {'耗时(ms)':<10}")
        print('-'*80)
        
        for step in sorted(steps, key=lambda x: x.get('seq', 0)):
            seq = step.get('seq', 0)
            name = step.get('step', '')[:28]
            module = step.get('module', '')[:18]
            status = step.get('status', '')
            duration = step.get('duration_ms', 0)
            
            status_icon = "✅" if status == "success" else "❌" if status == "failed" else "⏳"
            print(f"{seq:<6} {name:<30} {module:<20} {status_icon} {status:<8} {duration:<10.2f}")
        
        failed_steps = [s for s in steps if s.get('status') == 'failed']
        if failed_steps:
            print(f"\n失败步骤详情:")
            for step in failed_steps:
                print(f"\n  [{step.get('seq')}] {step.get('step')}")
                print(f"  错误: {step.get('error')}")
                if step.get('stack'):
                    print(f"  堆栈: {step.get('stack')[:200]}...")


if __name__ == "__main__":
    print_log_summary()
