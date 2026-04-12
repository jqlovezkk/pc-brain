"""状态管理模块 - 管理系统全局状态

提供状态机功能，管理系统运行状态、配置和资源。
支持状态查询、状态转换、状态持久化。

使用示例:
    >>> state_mgr = StateManager(config)
    >>> state_mgr.update_state("running")
    >>> current = state_mgr.get_state()
    >>> print(current["status"])  # "running"
"""

from typing import Dict, Any, Optional
from datetime import datetime
import logging
import json
import os

logger = logging.getLogger(__name__)


class StateManager:
    """状态管理器 - 管理全局状态
    
    特性:
    - 状态查询和更新
    - 状态历史记录
    - 状态持久化
    - 资源追踪
    
    Attributes:
        _state: 当前状态字典
        _history: 状态历史记录
        _config: 系统配置
        _resource_tracker: 资源追踪信息
    """
    
    # 系统状态枚举
    STATES = {
        "INITIALIZING": "initializing",    # 初始化中
        "READY": "ready",                  # 就绪
        "RUNNING": "running",              # 运行中
        "PROCESSING": "processing",        # 处理中
        "IDLE": "idle",                    # 空闲
        "ERROR": "error",                  # 错误
        "SHUTTING_DOWN": "shutting_down",  # 关闭中
        "STOPPED": "stopped",              # 已停止
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化状态管理器
        
        Args:
            config: 系统配置字典
        """
        self._config = config or {}
        self._state: Dict[str, Any] = {
            "status": self.STATES["INITIALIZING"],
            "started_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat(),
            "uptime_seconds": 0,
            "error_count": 0,
            "modules": {},
        }
        self._history: List[Dict[str, Any]] = []
        self._resource_tracker: Dict[str, Any] = {}
        
        logger.info("StateManager初始化完成")
    
    def update_state(self, key: str, value: Any) -> None:
        """更新状态
        
        Args:
            key: 状态键名
            value: 状态值
        """
        old_value = self._state.get(key)
        self._state[key] = value
        self._state["last_activity"] = datetime.now().isoformat()
        
        # 记录状态变更
        if old_value != value:
            self._record_state_change(key, old_value, value)
            logger.debug(f"状态变更: {key} = {value}")
    
    def get_state(self, key: Optional[str] = None) -> Any:
        """获取状态
        
        Args:
            key: 状态键名（如为None则返回完整状态）
        
        Returns:
            状态值或完整状态字典
        """
        if key is None:
            return self._state.copy()
        return self._state.get(key)
    
    def update_module_status(self, module_name: str, status: str) -> None:
        """更新模块状态
        
        Args:
            module_name: 模块名称
            status: 状态字符串（ready/error/running等）
        """
        if "modules" not in self._state:
            self._state["modules"] = {}
        
        self._state["modules"][module_name] = {
            "status": status,
            "updated_at": datetime.now().isoformat()
        }
        
        logger.debug(f"模块状态更新: {module_name} = {status}")
    
    def is_module_ready(self, module_name: str) -> bool:
        """检查模块是否就绪
        
        Args:
            module_name: 模块名称
        
        Returns:
            模块是否就绪
        """
        modules = self._state.get("modules", {})
        return modules.get(module_name, {}).get("status") == "ready"
    
    def record_error(self, module_name: str, error_msg: str) -> None:
        """记录错误
        
        Args:
            module_name: 出错模块
            error_msg: 错误信息
        """
        self._state["error_count"] = self._state.get("error_count", 0) + 1
        self.update_module_status(module_name, "error")
        
        error_record = {
            "module": module_name,
            "error": error_msg,
            "timestamp": datetime.now().isoformat()
        }
        
        if "errors" not in self._state:
            self._state["errors"] = []
        self._state["errors"].append(error_record)
        
        logger.error(f"错误记录: {module_name} - {error_msg}")
    
    def _record_state_change(self, key: str, old_value: Any, new_value: Any) -> None:
        """记录状态变更
        
        Args:
            key: 状态键名
            old_value: 旧值
            new_value: 新值
        """
        record = {
            "key": key,
            "old_value": old_value,
            "new_value": new_value,
            "timestamp": datetime.now().isoformat()
        }
        self._history.append(record)
        
        # 限制历史记录数量
        if len(self._history) > 100:
            self._history = self._history[-100:]
    
    def save_state(self, filepath: str) -> bool:
        """保存状态到文件
        
        Args:
            filepath: 保存路径
        
        Returns:
            是否保存成功
        """
        try:
            state_data = {
                "state": self._state,
                "history": self._history[-50:],  # 只保存最近50条
                "resources": self._resource_tracker
            }
            
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(state_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"状态已保存: {filepath}")
            return True
        except Exception as e:
            logger.error(f"状态保存失败: {e}")
            return False
    
    def load_state(self, filepath: str) -> bool:
        """从文件加载状态
        
        Args:
            filepath: 文件路径
        
        Returns:
            是否加载成功
        """
        try:
            if not os.path.exists(filepath):
                logger.warning(f"状态文件不存在: {filepath}")
                return False
            
            with open(filepath, 'r', encoding='utf-8') as f:
                state_data = json.load(f)
            
            self._state = state_data.get("state", self._state)
            self._history = state_data.get("history", [])
            self._resource_tracker = state_data.get("resources", {})
            
            logger.info(f"状态已加载: {filepath}")
            return True
        except Exception as e:
            logger.error(f"状态加载失败: {e}")
            return False
    
    def reset(self) -> None:
        """重置状态"""
        self._state = {
            "status": self.STATES["INITIALIZING"],
            "started_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat(),
            "uptime_seconds": 0,
            "error_count": 0,
            "modules": {},
        }
        self._history.clear()
        logger.info("状态已重置")
    
    def get_uptime(self) -> float:
        """获取运行时间（秒）
        
        Returns:
            运行时间（秒）
        """
        started_at = datetime.fromisoformat(self._state["started_at"])
        now = datetime.now()
        return (now - started_at).total_seconds()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "status": self._state["status"],
            "uptime_seconds": self.get_uptime(),
            "error_count": self._state.get("error_count", 0),
            "module_count": len(self._state.get("modules", {})),
            "ready_modules": sum(
                1 for m in self._state.get("modules", {}).values()
                if m.get("status") == "ready"
            )
        }
