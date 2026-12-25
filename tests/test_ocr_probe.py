# -*- coding: utf-8 -*-
"""scripts/ocr_probe.py 的离线纯逻辑测试：文本归一化、2-gram、编辑距离与 CER 口径。

这些函数决定 M0 报告里的 CER / 2-gram 召回数字，但原仓库没有任何自动化断言；
测试不调用 WinRT OCR（winsdk 在 ocr_one 内才延迟导入，import 本模块无需 Windows 语言包）。
"""
import ocr_probe


def test_norm_lowercases_strips_space_punct_and_keeps_cjk_kana_ascii():
    assert ocr_probe.norm("  Hello, World!  ") == "helloworld"
    assert ocr_probe.norm("台词：你好，世界！") == "台词你好世界"
    assert ocr_probe.norm("カタカナ・テスト") == "カタカナ・テスト"   # 中点 U+30FB 在假名区段内，保留
    assert ocr_probe.norm("ＡＢＣ") == ""              # 全角字母 lower() 后仍是全角，不在 [0-9a-z] → 被剥掉（现状口径）


def test_bigrams_edge_cases():
    assert ocr_probe.bigrams("") == set()
    assert ocr_probe.bigrams("a") == {"a"}
    assert ocr_probe.bigrams("abc") == {"ab", "bc"}
    assert ocr_probe.bigrams("aaa") == {"aa"}          # 去重


def test_lev_known_values():
    assert ocr_probe.lev("", "") == 0
    assert ocr_probe.lev("abc", "abc") == 0
    assert ocr_probe.lev("", "abc") == 3
    assert ocr_probe.lev("abc", "") == 3
    assert ocr_probe.lev("kitten", "sitting") == 3
    assert ocr_probe.lev("你好", "你们好") == 1


def test_cer_and_recall_reference_values():
    """"把 ocr_probe 里 main() 的两条指标公式按同一口径复算，钉住 M0 报告的定义。"""
    gt = "欢迎来到夜之城"
    gtn = ocr_probe.norm(gt)
    assert gtn == "欢迎来到夜之城"
    # 完全命中：CER 0、召回 1
    assert ocr_probe.lev(gtn, ocr_probe.norm(gt)) / len(gtn) == 0
    assert ocr_probe.bigrams(gtn) & ocr_probe.bigrams(ocr_probe.norm(gt)) == ocr_probe.bigrams(gtn)
    # 漏掉一个字（"欢迎来到之城"）：CER = 1/7，2-gram 召回 = (6-1)/6
    bad = ocr_probe.norm("欢迎来到之城")
    assert abs(ocr_probe.lev(gtn, bad) / max(1, len(gtn)) - 1 / 7) < 1e-9
    rec = len(ocr_probe.bigrams(gtn) & ocr_probe.bigrams(bad)) / len(ocr_probe.bigrams(gtn))
    assert abs(rec - 4 / 6) < 1e-9
