"""记忆系统模块 - 管理AI的记忆存储和检索

提供短期、中期、长期记忆管理:
- 短期记忆: 最近N次交互
- 中期记忆: 会话摘要
- 长期记忆: 用户偏好（向量存储）

升级: 集成 ChromaDB 向量检索，支持语义相似度搜索

使用示例:
    >>> memory = MemorySystem(config)
    >>> memory.store("用户喜欢红色", {"category": "preference"})
    >>> results = memory.recall("颜色偏好")  # 语义检索
"""

from typing import Dict, List, Any, Optional
import logging
from datetime import datetime
import json
import os

logger = logging.getLogger(__name__)


class MemorySystem:
    """记忆系统 - 管理AI的记忆存储和检索

    特性:
    - 三层记忆架构（短期/中期/长期）
    - 自动记忆溢出处理
    - 向量检索（ChromaDB）+ 关键词检索（降级）
    - 时间衰减机制

    Attributes:
        _short_term: 短期记忆列表
        _mid_term: 中期记忆列表
        _long_term: 长期记忆字典
        _config: 记忆配置
        _vector_store: ChromaDB 向量存储实例
        _use_vector: 是否使用向量检索
    """

    # 记忆类别
    CATEGORIES = [
        'fact',         # 事实记忆
        'event',        # 事件记录
        'preference',   # 偏好记忆
        'relationship', # 关系记忆
        'growth',       # 成长记忆
        'observation'   # 观察记录
    ]

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化记忆系统

        Args:
            config: 记忆配置字典
        """
        self._config = config or {}
        self._max_short_term = self._config.get("max_short_term", 10)
        self._max_mid_term = self._config.get("max_mid_term", 100)
        self._use_vector = self._config.get("use_vector", True)  # 默认启用向量检索

        # 三层记忆
        self._short_term: List[Dict[str, Any]] = []
        self._mid_term: List[Dict[str, Any]] = []
        self._long_term: Dict[str, List[Dict[str, Any]]] = {
            cat: [] for cat in self.CATEGORIES
        }

        # 向量存储
        self._vector_store = None
        self._vector_initialized = False

        # 数据持久化路径
        self._data_dir = self._config.get("data_dir", "data")
        self._load_from_disk()

        # 初始化向量存储
        if self._use_vector:
            self._init_vector_store()

        logger.info(f"MemorySystem初始化完成，短期记忆上限: {self._max_short_term}，向量检索: {'启用' if self._vector_initialized else '禁用'}")

    def _init_vector_store(self) -> None:
        """初始化 ChromaDB 向量存储"""
        try:
            import chromadb

            # 使用持久化客户端，数据保存在磁盘
            persist_dir = os.path.join(self._data_dir, "chroma_memory")
            os.makedirs(persist_dir, exist_ok=True)

            client = chromadb.PersistentClient(path=persist_dir)

            # 获取或创建集合
            self._vector_store = client.get_or_create_collection(
                name="pc_brain_memories",
                metadata={"hnsw:space": "cosine"}  # 使用余弦相似度
            )
            self._vector_initialized = True
            logger.info(f"✅ ChromaDB 向量存储已初始化: {persist_dir}")

        except ImportError:
            logger.warning("⚠️ chromadb 未安装，降级为关键词检索")
            self._vector_initialized = False
        except Exception as e:
            logger.warning(f"⚠️ ChromaDB 初始化失败: {e}，降级为关键词检索")
            self._vector_initialized = False
    
    def store(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """存储记忆

        Args:
            content: 记忆内容
            metadata: 元数据（category、emotion等）

        Returns:
            是否存储成功

        Example:
            >>> memory.store("用户教我认识了红色物体", {
            ...     "category": "event",
            ...     "emotion": "happy"
            ... })
        """
        if not content or not content.strip():
            logger.warning("尝试存储空内容")
            return False

        memory_record = {
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat(),
            "id": f"mem_{len(self._short_term) + len(self._mid_term) + 1}"
        }

        # 存储到短期记忆
        self._short_term.append(memory_record)
        logger.debug(f"存储短期记忆: {content[:50]}...")

        # 添加到向量存储
        if self._vector_initialized:
            try:
                self._vector_store.add(
                    documents=[content],
                    metadatas=[{"id": memory_record["id"], **memory_record.get("metadata", {})}],
                    ids=[memory_record["id"]]
                )
            except Exception as e:
                logger.debug(f"向量存储失败: {e}")

        # 检查是否需要溢出到中期记忆
        if len(self._short_term) > self._max_short_term:
            self._overflow_to_mid_term()

        # 自动保存到磁盘
        self._save_to_disk()

        return True
    
    def recall(self, query: str, categories: Optional[List[str]] = None,
               k: int = 3) -> List[Dict[str, Any]]:
        """检索记忆

        Args:
            query: 查询关键词
            categories: 检索的记忆类别（默认全部）
            k: 返回数量限制，默认3

        Returns:
            相关记忆列表

        Example:
            >>> results = memory.recall("红色", categories=["event", "preference"])
        """
        if categories is None:
            categories = self.CATEGORIES

        results = []

        # 优先使用向量检索
        if self._vector_initialized and self._vector_store.count() > 0:
            try:
                vector_results = self._vector_store.query(
                    query_texts=[query],
                    n_results=min(k * 3, self._vector_store.count())  # 多返回一些，后面再排序
                )

                # 转换向量结果为统一格式
                if vector_results and vector_results.get('documents'):
                    for i, doc in enumerate(vector_results['documents'][0]):
                        metadata = vector_results.get('metadatas', [[]])[0][i] if i < len(vector_results.get('metadatas', [[]])[0]) else {}
                        distance = vector_results.get('distances', [[]])[0][i] if i < len(vector_results.get('distances', [[]])[0]) else 1.0

                        # 过滤类别
                        mem_category = metadata.get("category", "event")
                        if mem_category not in categories:
                            continue

                        memory_record = {
                            "content": doc,
                            "metadata": metadata,
                            "vector_score": 1.0 - distance,  # 转换为相似度
                            "timestamp": metadata.get("timestamp", ""),
                            "id": metadata.get("id", f"vec_{i}")
                        }
                        results.append(memory_record)

                logger.debug(f"向量检索返回 {len(results)} 条结果")

            except Exception as e:
                logger.warning(f"向量检索失败: {e}，降级为关键词检索")
                results = self._keyword_recall(query, categories, k)
        else:
            # 降级为关键词检索
            results = self._keyword_recall(query, categories, k)

        # 按相关性和时间排序
        results = self._rank_results(results, query)

        return results[:k]

    def _keyword_recall(self, query: str, categories: List[str], k: int) -> List[Dict[str, Any]]:
        """关键词检索（降级方案）

        Args:
            query: 查询关键词
            categories: 检索的记忆类别
            k: 返回数量限制

        Returns:
            相关记忆列表
        """
        results = []

        # 搜索短期记忆
        for memory in self._short_term:
            if self._is_relevant(memory, query, categories):
                results.append(memory)

        # 搜索中期记忆
        for memory in self._mid_term:
            if self._is_relevant(memory, query, categories):
                results.append(memory)

        # 搜索长期记忆
        for cat in categories:
            if cat in self._long_term:
                for memory in self._long_term[cat]:
                    if self._is_relevant(memory, query, [cat]):
                        results.append(memory)

        return results
    
    def _is_relevant(self, memory: Dict[str, Any], query: str, 
                     categories: List[str]) -> bool:
        """检查记忆是否与查询相关
        
        Args:
            memory: 记忆记录
            query: 查询词
            categories: 相关类别
        
        Returns:
            是否相关
        """
        content = memory.get("content", "").lower()
        metadata = memory.get("metadata", {})
        category = metadata.get("category", "")
        
        # 检查类别
        if category and category not in categories:
            return False
        
        # 关键词匹配（简单实现，后续可升级为向量检索）
        query_lower = query.lower()
        if query_lower in content:
            return True

        # 检查关键词元数据
        keywords = metadata.get("keywords", [])
        query_words = query_lower.split()
        
        # 修复：避免变量重用，正确检查关键词匹配
        for word in query_words:
            if word in content:
                return True
            # 检查是否在关键词列表中
            for keyword in keywords:
                if word == keyword or keyword in content:
                    return True
        
        return False
    
    def _rank_results(self, results: List[Dict[str, Any]],
                      query: str) -> List[Dict[str, Any]]:
        """排序检索结果

        Args:
            results: 检索结果列表
            query: 查询词

        Returns:
            排序后的结果列表
        """
        def score(memory_record: Dict[str, Any]) -> float:
            """计算相关性分数"""
            score = 0.0

            # 向量检索分数（如果有）
            vector_score = memory_record.get("vector_score")
            if vector_score is not None:
                score += vector_score * 15.0  # 向量分数权重更高
            else:
                # 关键词匹配分数
                content = memory_record.get("content", "").lower()
                if query.lower() in content:
                    score += 10.0

            # 时间衰减分数（越近的记忆分数越高）
            timestamp = memory_record.get("timestamp", "")
            if timestamp:
                try:
                    time_diff = (datetime.now() -
                                datetime.fromisoformat(timestamp)).total_seconds()
                    # 24小时衰减一半
                    time_score = 1.0 / (1.0 + time_diff / 86400)
                    score += time_score * 5.0
                except:
                    pass

            return score

        return sorted(results, key=score, reverse=True)
    
    def _overflow_to_mid_term(self) -> None:
        """短期记忆溢出到中期记忆"""
        overflow_count = len(self._short_term) - self._max_short_term
        if overflow_count <= 0:
            return
        
        # 提取最旧的记忆
        to_move = self._short_term[:overflow_count]
        self._short_term = self._short_term[overflow_count:]
        
        # 提取摘要并添加到中期记忆
        for memory in to_move:
            summary = self._extract_summary(memory)
            self._mid_term.append(summary)
        
        # 检查中期记忆是否超限
        if len(self._mid_term) > self._max_mid_term:
            self._overflow_to_long_term()
        
        logger.debug(f"记忆溢出: {overflow_count}条短期 -> 中期记忆")
    
    def _extract_summary(self, memory: Dict[str, Any]) -> Dict[str, Any]:
        """从记忆中提取摘要
        
        Args:
            memory: 记忆记录
        
        Returns:
            摘要记录
        """
        return {
            "summary": memory.get("content", "")[:100],  # 截取前100字符
            "category": memory.get("metadata", {}).get("category", "event"),
            "timestamp": memory.get("timestamp"),
            "keywords": memory.get("metadata", {}).get("keywords", []),
            "id": memory.get("id")
        }
    
    def _overflow_to_long_term(self) -> None:
        """中期记忆溢出到长期记忆"""
        overflow_count = len(self._mid_term) - self._max_mid_term
        if overflow_count <= 0:
            return
        
        # 提取最旧的记忆
        to_move = self._mid_term[:overflow_count]
        self._mid_term = self._mid_term[overflow_count:]
        
        # 按类别存储到长期记忆
        for memory in to_move:
            category = memory.get("category", "event")
            if category in self._long_term:
                self._long_term[category].append(memory)
        
        logger.debug(f"记忆溢出: {overflow_count}条中期 -> 长期记忆")
    
    def _save_to_disk(self) -> None:
        """保存记忆到磁盘"""
        try:
            os.makedirs(self._data_dir, exist_ok=True)
            
            data = {
                "short_term": self._short_term,
                "mid_term": self._mid_term,
                "long_term": self._long_term,
                "metadata": {
                    "last_saved": datetime.now().isoformat(),
                    "total_memories": self.size()
                }
            }
            
            filepath = os.path.join(self._data_dir, "memory.json")
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.debug(f"记忆已保存: {filepath}")
        except Exception as e:
            logger.error(f"记忆保存失败: {e}")
    
    def _load_from_disk(self) -> None:
        """从磁盘加载记忆"""
        try:
            filepath = os.path.join(self._data_dir, "memory.json")
            if not os.path.exists(filepath):
                logger.debug("没有找到记忆文件，使用空记忆")
                return
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self._short_term = data.get("short_term", [])
            self._mid_term = data.get("mid_term", [])
            self._long_term = data.get("long_term", self._long_term)
            
            logger.info(f"记忆已加载: {self.size()}条")
        except Exception as e:
            logger.error(f"记忆加载失败: {e}")
    
    def size(self) -> int:
        """获取记忆总数
        
        Returns:
            记忆总数
        """
        return (len(self._short_term) + 
                len(self._mid_term) + 
                sum(len(v) for v in self._long_term.values()))
    
    def clear(self) -> None:
        """清空所有记忆"""
        self._short_term.clear()
        self._mid_term.clear()
        self._long_term = {cat: [] for cat in self.CATEGORIES}
        self._save_to_disk()

        # 清空向量存储
        if self._vector_initialized and self._vector_store:
            try:
                ids = self._vector_store.get()['ids']
                if ids:
                    self._vector_store.delete(ids=ids)
                logger.debug("向量存储已清空")
            except Exception as e:
                logger.warning(f"清空向量存储失败: {e}")

        logger.info("所有记忆已清空")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取记忆统计信息

        Returns:
            统计信息字典
        """
        vector_count = 0
        if self._vector_initialized and self._vector_store:
            try:
                vector_count = self._vector_store.count()
            except:
                pass

        return {
            "short_term_count": len(self._short_term),
            "mid_term_count": len(self._mid_term),
            "long_term_count": sum(len(v) for v in self._long_term.values()),
            "total_memories": self.size(),
            "vector_memories": vector_count,
            "use_vector": self._use_vector,
            "categories": {
                cat: len(memories)
                for cat, memories in self._long_term.items()
            }
        }
