"""Synthetic notes only; no papers or personal vault files are used."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/paper-deep-reading/scripts/validate_note.py"
SPEC = importlib.util.spec_from_file_location("validate_note", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

# Fictitious observations demonstrate format, not a claim about real research.
NOTE = '''---
title: "合成示例"
note_type: "paper-deep-reading"
article_type: "methods"
source_coverage: "partial-text"
supplement_coverage: "unavailable"
---
# 合成示例
## 核心结论
这份虚构材料仅演示格式，没有真实论文结论。
## What｜问题
验证笔记检查脚本的文件行为。
## Why｜依据
避免文件缺失被误报为检查通过。
## How｜结论与方法
### 结论 1：检查器可以读取中文笔记
怎么做：临时生成 UTF-8 文件。看到什么：程序读取结果。不能说明科学证据正确。
## So what｜边界
只演示文件结构检查。
## 证据索引
仅有合成数据，无论文出处。
## 阅读覆盖与未决问题
合成示例，不是论文精读。
'''


class NoteChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name) / "合成示例"
        self.folder.mkdir()
        self.note = self.folder / "精读—合成示例.md"

    def run_note(self, body=NOTE, layout=True):
        self.note.write_text(body, encoding="utf-8")
        return MODULE.validate_note(self.note, check_layout=layout)

    def add_asset(self, name="图 1 (a).png"):
        asset = self.folder / "assets/deep-figures" / name
        asset.parent.mkdir(parents=True, exist_ok=True)
        asset.write_bytes(b"synthetic-path-fixture")
        return asset

    def test_utf8_and_bom_are_read_without_modifying_note(self):
        self.note.write_text(NOTE, encoding="utf-8-sig")
        before = self.note.read_bytes()
        self.assertTrue(MODULE.validate_note(self.note, True)["valid"])
        self.assertEqual(before, self.note.read_bytes())

    def test_figures_with_spaces_parentheses_and_percent_encoding(self):
        self.add_asset()
        for link in ("![图](<assets/deep-figures/图 1 (a).png>)",
                     "![[assets/deep-figures/图 1 (a).png|600]]",
                     "![图](<assets/deep-figures/%E5%9B%BE%201%20(a).png>)"):
            with self.subTest(link=link):
                self.assertTrue(self.run_note(NOTE + link)["valid"])

    def test_missing_image_fails(self):
        result = self.run_note(NOTE + "![图](assets/deep-figures/missing.png)")
        self.assertFalse(result["valid"])
        self.assertTrue(any("图片不存在" in e for e in result["errors"]))

    def test_parent_escape_fails_even_when_the_file_exists(self):
        (self.folder.parent / "outside.png").write_bytes(b"fixture")
        for target in ("../outside.png", "%2E%2E/outside.png", "..\\outside.png"):
            with self.subTest(target=target):
                result = self.run_note(NOTE + f"![图](<{target}>)")
                self.assertFalse(result["valid"])
                self.assertTrue(any("目录之外" in e for e in result["errors"]))

    def test_absolute_image_fails_on_all_platforms(self):
        for target in ("C:/private/figure.png", "/tmp/figure.png", "\\\\server\\share\\figure.png"):
            with self.subTest(target=target):
                self.assertFalse(self.run_note(NOTE + f"![图](<{target}>)")["valid"])

    def test_code_examples_are_not_treated_as_real_figures_or_headings(self):
        sample = NOTE + '\n```markdown\n![missing](missing.png)\n## How｜代码示例\n```\n'
        self.assertTrue(self.run_note(sample)["valid"])
        only_example = NOTE.replace("## How｜结论与方法\n### 结论 1：检查器可以读取中文笔记", "```\n## How｜结论与方法\n### 结论 1：伪标题\n```")
        self.assertFalse(self.run_note(only_example)["valid"])

    def test_duplicate_metadata_fails_instead_of_silently_choosing_one(self):
        duplicate = NOTE.replace('article_type: "methods"', 'article_type: "methods"\narticle_type: "empirical"')
        self.assertFalse(self.run_note(duplicate)["valid"])

    def test_results_grouping_preserves_one_result_with_several_figures(self):
        grouped = '''## How｜结论与方法
### 总｜Results–Figure 总表
| Results | Figure | 目的 | 方法 | 结果 |
|---|---|---|---|---|
| 1 Sample | Table 1 | 界定样本 | 合成描述 | 只有示例数据 |
| 2 Evaluation | Fig.1、Fig.2 | 检查文件 | 合成评估 | 两图属于同一结果组 |
### 分｜原文 Results
#### Result 1｜Sample
**结论：** 本例只有合成材料。
#### Result 2｜Evaluation
**结论：** 一个结果组可包含两张示意图。
##### Figure 1
图号仅作分组演示，没有图片嵌入。
##### Figure 2
沿用同一结果组。
'''
        start = NOTE.index('## How｜')
        end = NOTE.index('## So what｜')
        result = self.run_note(NOTE[:start] + grouped + NOTE[end:])
        self.assertTrue(result['valid'], result['errors'])

    def test_coverage_must_be_explicit_and_abstract_only_warns(self):
        invalid = NOTE.replace('source_coverage: "partial-text"', 'source_coverage: "unknown"')
        self.assertFalse(self.run_note(invalid)["valid"])
        abstract = NOTE.replace('source_coverage: "partial-text"', 'source_coverage: "abstract-only"')
        result = self.run_note(abstract)
        self.assertTrue(result["valid"])
        self.assertTrue(any("仅有摘要" in w for w in result["warnings"]))

    def test_remote_images_are_disclosed_and_not_fetched(self):
        result = self.run_note(NOTE + '![remote](https://example.invalid/figure.png)')
        self.assertTrue(result["valid"])
        self.assertTrue(any("未核验" in w for w in result["warnings"]))

    def test_explicit_storage_name_supports_shortened_titles(self):
        altered = NOTE.replace('title: "合成示例"', 'title: "A deliberately different original title"\nstorage_name: "合成示例"')
        self.assertTrue(self.run_note(altered)["valid"])
        self.assertFalse(self.run_note(altered.replace('storage_name: "合成示例"', 'storage_name: "../other"'))["valid"])

    def test_note_with_no_figures_is_valid_for_non_empirical_articles(self):
        for article_type in ("review", "consensus", "theory"):
            with self.subTest(article_type=article_type):
                self.assertTrue(self.run_note(NOTE.replace('article_type: "methods"', f'article_type: "{article_type}"'))["valid"])

    def test_reference_images_fail_explicitly_instead_of_being_skipped(self):
        result = self.run_note(NOTE + '\n![图][figure]\n[figure]: missing.png\n')
        self.assertFalse(result["valid"])

    def test_cli_exit_status_and_missing_file_report(self):
        self.note.write_text(NOTE, encoding="utf-8")
        good = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(self.note), "--check-layout"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        self.assertTrue(json.loads(good.stdout)["valid"])
        self.note.unlink()
        bad = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(self.note)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
        self.assertFalse(json.loads(bad.stdout)["valid"])

    def test_long_note_and_figure_paths_remain_readable(self):
        # Keep the cleanup root extended on Windows, but pass a normal user path.
        with tempfile.TemporaryDirectory(dir=str(MODULE.filesystem_path(Path(tempfile.gettempdir())))) as directory:
            nested = Path(directory)
            for number in range(5):
                nested /= f"long-paper-directory-{number}-" + "x" * 38
            folder = nested / "合成示例"
            folder.mkdir(parents=True)
            note = folder / "精读—合成示例.md"
            asset = folder / "assets/deep-figures/图 1.png"
            asset.parent.mkdir(parents=True)
            asset.write_bytes(b"synthetic-path-fixture")
            note.write_text(NOTE + '![图](<assets/deep-figures/图 1.png>)', encoding="utf-8")
            normal = str(note)
            if normal.startswith("\\\\?\\UNC\\"):
                normal = "\\\\" + normal[8:]
            elif normal.startswith("\\\\?\\"):
                normal = normal[4:]
            self.assertGreater(len(normal), 260)
            self.assertTrue(MODULE.validate_note(Path(normal), True)["valid"])
            asset.unlink()
            self.assertFalse(MODULE.validate_note(Path(normal), True)["valid"])


if __name__ == "__main__":
    unittest.main()
