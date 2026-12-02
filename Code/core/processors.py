"""
规则处理器模块

提供规则清理和处理的功能
"""

import re
import logging
from typing import List

from .constants import DIRTY_CONTENT_PATTERNS
from .transformers import RuleTransformer


class RuleProcessor:
    """
    规则处理器类

    负责清理和处理规则，包括去除注释、过滤脏数据、规则转换等
    """

    def __init__(self):
        """初始化处理器"""
        self.transformer = RuleTransformer()
        self.logger = logging.getLogger(__name__)

    def clean_rule(self, rule: str) -> str:
        """
        清理规则，去除注释和空白

        Args:
            rule: 待清理的规则字符串

        Returns:
            str: 清理后的规则，如果规则无效则返回空字符串
        """
        rule = rule.strip()

        # 跳过空行和注释行
        if not rule or rule.startswith("#"):
            return ""

        # 移除行内注释（在空格后的#）
        cleaned = self._remove_inline_comments(rule)

        # 过滤掉明显的脏数据行
        if self._is_dirty_content(cleaned):
            return ""

        return cleaned

    def _remove_inline_comments(self, rule: str) -> str:
        """
        移除行内注释

        Args:
            rule: 包含可能注释的规则

        Returns:
            str: 移除注释后的规则
        """
        idx = rule.find(" #")
        if idx == -1:
            idx = rule.find("\t#")
        if idx != -1:
            return rule[:idx].strip()
        return rule.strip()

    def _is_dirty_content(self, content: str) -> bool:
        """
        检查是否为脏数据内容

        Args:
            content: 待检查的内容

        Returns:
            bool: 是否为脏数据
        """
        for pattern in DIRTY_CONTENT_PATTERNS:
            if re.match(pattern, content, re.IGNORECASE):
                return True
        return False

    def process_rules(
        self, rules: List[str], source_behavior: str, target_behavior: str
    ) -> List[str]:
        """
        处理规则列表

        Args:
            rules: 原始规则列表
            source_behavior: 源规则行为类型
            target_behavior: 目标规则行为类型

        Returns:
            List[str]: 处理后的规则列表
        """
        processed_rules = []

        for rule in rules:
            cleaned_rule = self.clean_rule(rule)
            if not cleaned_rule:
                continue

            # 记录原始规则用于调试
            original_rule = cleaned_rule

            transformed_rule = self.transformer.transform(
                cleaned_rule, source_behavior, target_behavior
            )
            if transformed_rule:
                processed_rules.append(transformed_rule)

                # PROCESS-NAME 通常使用不带扩展名的进程名，但 Windows
                # 进程名包含 .exe。保留原规则的同时补充 Windows 变体，
                # 这样同一份规则集可以兼容不同平台。
                windows_process_rule = self._windows_process_name_variant(
                    transformed_rule
                )
                if windows_process_rule:
                    processed_rules.append(windows_process_rule)
            else:
                # 如果转换失败，记录调试信息
                self.logger.debug(
                    "规则转换失败: '%s' from %s to %s",
                    original_rule,
                    source_behavior,
                    target_behavior,
                )

        return processed_rules

    @staticmethod
    def _windows_process_name_variant(rule: str) -> str:
        """为 PROCESS-NAME 规则生成带 ``.exe`` 后缀的 Windows 变体。"""
        parts = rule.split(",")
        if len(parts) < 2 or parts[0].strip().upper() != "PROCESS-NAME":
            return ""

        process_name = parts[1].strip()
        if not process_name or process_name.lower().endswith(".exe"):
            return ""

        parts[1] = f"{process_name}.exe"
        return ",".join(parts)

    @staticmethod
    def exclude_domain_overlaps(rules: List[str], opposing: List[str]) -> List[str]:
        """Filter exact and suffix conflicts between supplemental domain sets."""
        suffix_prefixes = ("+.", ".", "*.")
        opposing_domains = set()
        opposing_suffixes = set()
        opposing_ancestors = set()

        for rule in opposing:
            domain = rule.lower().lstrip("+*.")
            opposing_domains.add(domain)
            if rule.startswith(suffix_prefixes):
                # Treat narrower wildcard forms as full suffixes when checking conflicts.
                opposing_suffixes.add(domain)
            while "." in domain:
                domain = domain.split(".", 1)[1]
                opposing_ancestors.add(domain)

        accepted = []
        for rule in rules:
            domain = rule.lower().lstrip("+*.")
            if domain in opposing_domains:
                continue
            if rule.startswith(suffix_prefixes) and domain in opposing_ancestors:
                continue
            while "." in domain:
                domain = domain.split(".", 1)[1]
                if domain in opposing_suffixes:
                    break
            else:
                accepted.append(rule)

        return accepted

    def deduplicate_and_sort(self, rules: List[str]) -> List[str]:
        """
        去重并排序规则列表

        Args:
            rules: 规则列表

        Returns:
            List[str]: 去重排序后的规则列表
        """
        return sorted(set(rules))
