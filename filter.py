#!/usr/bin/env python3
"""Deterministic pre-send AI-smell filter for short Chinese chat messages.

This is a risk scorer, not an AI detector. It flags surface patterns that
often read as templated in short chat: banned phrases, polished connectors,
checklist structure, length mismatch, generic empathy, no concrete hook from
her last message, and repetition against recent sends.
"""
import argparse
import json
import re
import sys
from difflib import SequenceMatcher

HARD_BANNED = [
    "小姐姐", "呀", "哈哈", "对呀", "可幸福了", "求照顾",
    "记账", "记你我账上", "赖账", "还算数吧", "兑现",
    "公共小店", "热饮半小时", "顺路公共小店",
    "直接说改天我不生气", "我不追着喂", "没别的条件",
]
AI_PHRASES = [
    "值得注意的是", "总的来说", "综上所述", "首先", "其次", "最后",
    "不仅", "而且", "一方面", "另一方面", "与此同时", "事实上",
    "说实话", "其实我觉得", "我觉得你", "听起来你", "完全理解",
    "很有意思", "太棒了", "真的很", "非常", "特别", "确实",
    "希望你", "祝你", "加油", "注意休息", "早点休息", "不吵你了",
    "明天再聊", "有机会的话", "如果方便的话", "不知道你", "想了解一下",
    "认真跟你聊", "真诚打动", "不玩套路", "深深的共鸣", "猜对有奖",
    "看来我们很有缘分", "大数据没骗人", "一起探索", "内心很丰富",
    "补一句", "地盘重叠", "挺省电", "记迟到了", "作为一个",
    "在这个快节奏", "生活中", "人生", "成长", "治愈", "松弛感",
    "情绪价值", "高质量", "同频", "灵魂", "缘分", "氛围感",
]
FORMAL_WORDS = ["进行", "通过", "对于", "关于", "相对", "比较", "是否", "能否", "以及", "或者说"]
OPENERS = ["哈哈", "哇", "天哪", "说实话", "其实", "我觉得", "听你这么说", "看到你", "感觉你"]
CLOSERS = ["早点休息", "注意身体", "晚安好梦", "祝你", "希望你", "加油", "明天再聊", "不吵你了"]

def clean_len(s):
    return len(re.sub(r"\s+", "", s or ""))

def bigrams(s):
    s = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "", s or "")
    return {s[i:i+2] for i in range(len(s)-1)}

def score(draft, hers="", recent=None):
    recent = recent or []
    reasons = []
    points = 0
    text = draft.strip()
    n = clean_len(text)
    hn = clean_len(hers)

    for w in HARD_BANNED:
        if w in text:
            points += 35
            reasons.append(f"硬黑名单:{w}")
    hits = [w for w in AI_PHRASES if w in text]
    if hits:
        points += min(36, 12 * len(hits))
        reasons.append("AI套话:" + "/".join(hits[:5]))
    formal = [w for w in FORMAL_WORDS if w in text]
    if formal:
        points += min(18, 6 * len(formal))
        reasons.append("书面词:" + "/".join(formal[:4]))
    if re.search(r"[，。！；：、]", text):
        points += 18
        reasons.append("中文标点过整齐")
    if text.count("？") + text.count("?") > 1:
        points += 14
        reasons.append("连问像查户口")
    if n > 30:
        points += 18
        reasons.append(f"过长:{n}字")
    elif n > 22:
        points += 8
        reasons.append(f"偏长:{n}字")
    if hn and hn <= 6 and n > 15:
        points += 24
        reasons.append(f"字数失衡:她{hn}字我{n}字")
    elif hn and n > hn + 12:
        points += 14
        reasons.append(f"字数失衡:她{hn}字我{n}字")
    clauses = [c for c in re.split(r"[\s，。！？、；：]+", text) if c]
    if len(clauses) >= 3:
        lens = [clean_len(c) for c in clauses]
        if max(lens) - min(lens) <= 3:
            points += 14
            reasons.append("分句等长太整齐")
        else:
            points += 6
            reasons.append("三段式结构")
    if any(text.startswith(o) for o in OPENERS):
        points += 8
        reasons.append("模板开头")
    if any(c in text for c in CLOSERS):
        points += 12
        reasons.append("客服式收尾")
    emoji = len(re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", text))
    if emoji > 1:
        points += 8
        reasons.append("表情过多")
    if hers and n >= 10:
        overlap = bigrams(text) & bigrams(hers)
        # Concrete hook check: shared content bigrams, excluding generic words.
        generic = {"我们", "你们", "今天", "明天", "昨天", "真的", "觉得", "可以", "这个", "那个", "什么", "怎么"}
        concrete = overlap - generic
        if not concrete:
            points += 12
            reasons.append("没接她原话细节")
    for old in recent:
        if not old:
            continue
        sim = SequenceMatcher(None, text, old).ratio()
        if sim >= 0.72:
            points += 24
            reasons.append(f"与近48h已发高度重复:{sim:.2f}")
            break
        shared = bigrams(text) & bigrams(old)
        if len(shared) >= 4 and n <= 24:
            points += 10
            reasons.append("与近48h句式梗重复")
            break
    points = min(100, points)
    verdict = "block" if points >= 45 else "review" if points >= 22 else "pass"
    return {"score": points, "verdict": verdict, "reasons": reasons, "length": n, "her_length": hn}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("draft")
    p.add_argument("--hers", default="")
    p.add_argument("--recent", action="append", default=[])
    args = p.parse_args()
    print(json.dumps(score(args.draft, args.hers, args.recent), ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
