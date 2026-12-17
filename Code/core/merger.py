"""合并规则。所有必选源成功处理后，才替换本轮生成的 Provider。"""

import logging
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pytz
import yaml

from .constants import RuleSource
from .fetchers import RuleFetcher
from .processors import RuleProcessor


class RulesMerger:
    def __init__(self, config_path: str):
        self.config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
        if not isinstance(self.config, list) or not self.config:
            raise ValueError(f"Empty or invalid target list: {config_path}")
        self.logger = logging.getLogger(__name__)
        self.fetcher = RuleFetcher()
        self.processor = RuleProcessor()

    def _process_source(self, source: dict, target_behavior: str) -> list[str]:
        spec = RuleSource(
            type=source["type"], url=source.get("url", ""), path=source.get("path", ""),
            behavior=source.get("behavior", "classical"), format=source.get("format", "yaml"),
        )
        rules = self.fetcher.fetch_rules(spec)
        if not any(isinstance(r, str) and self.processor.clean_rule(r) for r in rules):
            is_comment_only = all(
                isinstance(r, str) and (not r.strip() or r.strip().startswith("#"))
                for r in rules
            )
            if source.get("allow_empty_projection") and is_comment_only:
                return []
            raise ValueError(f"Empty rule source: {spec.path or spec.url}")
        result = self.processor.process_rules(rules, spec.behavior, target_behavior)
        # Split exports may have only one usable behavior. Required inputs stay strict.
        if not result and not source.get("allow_empty_projection"):
            raise ValueError(f"No usable {target_behavior} rules: {spec.path or spec.url}")
        return result

    def _fetch_sources(self, upstream, behavior, executor):
        if not upstream:
            raise ValueError("Missing upstream")
        futures = [executor.submit(self._process_source, item, behavior) for item in upstream.values()]
        return [rule for future in futures for rule in future.result()]

    def _write_config_rules(self, config, rules):
        path = Path(config["path"])
        include = config.get("include_rule_types")
        if include is not None:
            if config.get("behavior") != "classical":
                raise ValueError("include_rule_types requires classical behavior")
            allowed = {kind.upper() for kind in include}
            rules = [r for r in rules if r.split(",", 1)[0].strip().upper() in allowed]
        excluded = set(config.get("exclude_rules", []))
        rules = self.processor.deduplicate_and_sort([r for r in rules if r not in excluded])
        if not rules and not all(item.get("allow_empty_projection") for item in config["upstream"].values()):
            raise ValueError(f"No matching rules for {path}")
        if config.get("format", "yaml").lower() in {"txt", "text", "list"}:
            body = "".join(r.rstrip() + "\n" for r in rules)
        else:
            body = yaml.safe_dump({"payload": rules}, allow_unicode=True, sort_keys=False)
            body = re.sub(r"\n- ", "\n  - ", body)
        now = datetime.now(pytz.timezone("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# 更新时间: {now}（北京时间）\n# 规则数量: {len(rules)}\n{body}", encoding="utf-8")
        self.logger.info("已生成 %s，共 %d 条规则", path, len(rules))

    def get_target_provider_dir(self) -> str:
        return str(Path(__file__).resolve().parents[2] / "Mihomo" / "Provider")

    def merge_rules(self) -> None:
        pending = {}
        with ThreadPoolExecutor() as executor:
            for config in self.config:
                if not config.get("path") or not config.get("upstream"):
                    raise ValueError(f"Missing target path or upstream: {config.get('path')}")
                behavior = config.get("behavior", "classical")
                rules = self._fetch_sources(config["upstream"], behavior, executor)
                if "supplement" in config:
                    if behavior != "domain":
                        raise ValueError("补充规则仅支持 domain 规则集")
                    extra = self._fetch_sources(config["supplement"]["upstream"], behavior, executor)
                    pending[config["path"]] = (config, rules, extra)
                else:
                    self._write_config_rules(config, rules)

        for config, rules, extra in pending.values():
            _, opposing, opposing_extra = pending[config["supplement"]["against"]]
            accepted = self.processor.exclude_domain_overlaps(extra, opposing + opposing_extra)
            self._write_config_rules(config, rules + accepted)

        destination = Path(self.get_target_provider_dir())
        destination.mkdir(parents=True, exist_ok=True)
        for config in self.config:
            source = Path(config["path"])
            source.replace(destination / source.name)
