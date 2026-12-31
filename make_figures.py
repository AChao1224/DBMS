# -*- coding: utf-8 -*-
"""生成方案文档所用的两张配图（PNG）。"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.font_manager import FontProperties

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT_DIR, exist_ok=True)

REG = FontProperties(fname=r"C:\Windows\Fonts\msyh.ttc")
BOLD = FontProperties(fname=r"C:\Windows\Fonts\msyhbd.ttc")

NAVY = "#1F3864"
INK = "#222222"
EDGE = "#2F5597"


# ---------------------------------------------------------------- 图5-1
def make_architecture():
    fig, ax = plt.subplots(figsize=(11, 8.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    bands = [
        ("① 数据源层",
         "Stack Exchange Data Dump：Posts / Users / Comments / Votes / Badges\n"
         "PostHistory / PostLinks / Tags + 随版本提供的查找与审核类 XML",
         "#EAF1FB"),
        ("② 暂存与校验层（stg_*，不计入 22 张基线表）",
         "stg_* 暂存表 · 字段校验 · 孤儿/异常隔离 · import_batch 批次与校验值",
         "#E4EDF9"),
        ("③ 核心库 · 15 张基线表",
         "内容域 10 张 + 用户互动域 5 张（主键 / 外键 / 检查约束）\n"
         "审核/公告 5 张为可选扩展（有 XML 时启用）；自引用可延迟，跨行规则由触发器校验",
         "#DEE8F6"),
        ("④ 派生与治理层 · 7 张表",
         "tag_stats · tag_cooccurrence · user_activity_summary · analysis_job\n"
         "analysis_result · import_batch · audit_log",
         "#D8E3F3"),
        ("⑤ 服务与展示",
         "只读视图（含脱敏）· 分析 SQL · 存储过程 · Flask 通用列表页（每张表可 list）",
         "#D2DEF0"),
    ]
    ys = [84, 65, 46, 27, 8]
    for (title, sub, fc), y in zip(bands, ys):
        box = FancyBboxPatch((8, y), 84, 10,
                             boxstyle="round,pad=0.02,rounding_size=0.9",
                             linewidth=1.5, edgecolor=EDGE, facecolor=fc)
        ax.add_patch(box)
        ax.text(50, y + 7.1, title, ha="center", va="center",
                fontproperties=BOLD, fontsize=13, color=NAVY)
        ax.text(50, y + 3.3, sub, ha="center", va="center",
                fontproperties=REG, fontsize=9.6, color=INK, linespacing=1.45)

    labels = [
        "ETL：Python lxml.iterparse 流式解析 → COPY 暂存",
        "校验入库：COPY 批量装载 · 事务提交 · 幂等重跑",
        "派生计算：存储过程统一刷新；增量场景由触发器维护",
        "只读访问：视图 / 脱敏 / 参数化查询",
    ]
    mids = [79.5, 60.5, 41.5, 22.5]
    for label, mid in zip(labels, mids):
        arrow = FancyArrowPatch((50, mid + 4.2), (50, mid - 4.2),
                                arrowstyle="-|>", mutation_scale=15,
                                linewidth=1.5, color="#44546A")
        ax.add_patch(arrow)
        ax.text(52.5, mid, label, ha="left", va="center",
                fontproperties=REG, fontsize=10.2, color=NAVY,
                bbox=dict(facecolor="white", edgecolor="none", pad=2.0))

    ax.text(50, 3.2,
            "口径：22 张基线 = 15 核心 + 7 派生；审核/公告 5 张为可选扩展（有文件时 27 张）",
            ha="center", va="center", fontproperties=REG, fontsize=9.6, color="#7F7F7F")
    ax.text(50, 0.8,
            "安全与审计贯穿全程：角色分权 · 脱敏视图 · 审计日志 · XML 外部实体（XXE）防护",
            ha="center", va="center", fontproperties=REG, fontsize=9.6, color="#7F7F7F")

    fig.savefig(os.path.join(OUT_DIR, "fig_architecture.png"),
                dpi=220, bbox_inches="tight", pad_inches=0.12, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 图6-1
def make_er():
    fig, ax = plt.subplots(figsize=(12, 8.4))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.8)
    ax.axis("off")

    def entity(cx, cy, w, h, title, sub, fc="#DDEBF7", ts=12.5, ss=9.6):
        box = FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                             boxstyle="round,pad=0.015,rounding_size=0.12",
                             linewidth=1.4, edgecolor=NAVY, facecolor=fc)
        ax.add_patch(box)
        if sub:
            ax.text(cx, cy + 0.16 * h, title, ha="center", va="center",
                    fontproperties=BOLD, fontsize=ts, color=NAVY)
            ax.text(cx, cy - 0.22 * h, sub, ha="center", va="center",
                    fontproperties=REG, fontsize=ss, color=INK, linespacing=1.35)
        else:
            ax.text(cx, cy, title, ha="center", va="center",
                    fontproperties=BOLD, fontsize=ts, color=NAVY)

    # 实体
    entity(1.9, 5.4, 2.7, 1.05, "Users（用户）", "PK：id", fc="#FFF2CC")
    entity(1.9, 7.65, 2.5, 0.95, "Badges（徽章）", "user_id → users", fc="#FFF2CC")
    entity(1.9, 2.35, 2.9, 1.05, "PostHistory（修订）", "post_id · user_id", fc="#E2EFDA")
    entity(6.9, 5.4, 3.8, 1.25, "Posts（问题 / 回答 / 其他帖子）",
           "自引用：parent_id（问题→回答）\naccepted_answer_id（采纳答案）", fc="#DDEBF7")
    entity(6.9, 7.65, 2.9, 0.95, "PostLinks（链接）", "post_id · related_post_id", fc="#E2EFDA")
    entity(12.2, 5.4, 2.6, 1.0, "Comments（评论）", "post_id → posts", fc="#E2EFDA")
    entity(12.2, 2.35, 2.5, 0.95, "Tags（标签）", "M:N，经 post_tag", fc="#FCE4D6")
    entity(4.9, 2.35, 2.5, 0.95, "Votes（投票）", "post_id · user_id", fc="#FCE4D6")

    def rel(p1, p2, label, lx, ly, ha="center"):
        a = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=12,
                            linewidth=1.25, color="#44546A",
                            shrinkA=0, shrinkB=0)
        ax.add_patch(a)
        ax.text(lx, ly, label, ha=ha, va="center",
                fontproperties=REG, fontsize=9.0, color=NAVY,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2))

    rel((3.27, 5.4), (4.98, 5.4), "1:N（拥有/编辑）", 4.12, 5.64)
    rel((1.9, 5.95), (1.9, 7.15), "1:N", 2.08, 6.55, ha="left")
    rel((1.9, 4.86), (1.9, 2.90), "1:N（编辑）", 2.08, 3.88, ha="left")
    rel((2.45, 4.88), (4.12, 2.90), "1:N", 3.05, 3.55)
    rel((6.25, 4.76), (5.35, 2.85), "1:N", 6.10, 3.73)
    rel((8.65, 5.4), (10.88, 5.4), "1:N", 9.78, 5.68)
    rel((8.45, 4.82), (11.02, 2.85), "M:N（经 post_tag）", 10.60, 4.08)
    rel((5.45, 4.82), (3.35, 2.88), "1:N", 4.60, 3.72)
    rel((6.9, 6.05), (6.9, 7.15), "1:N ×2（双外键）", 8.30, 6.62)

    ax.text(7.0, 0.55,
            "注：仅画核心联系；PostNotice / ReviewTask 等审核公告类关系与派生表关系从略，"
            "完整清单见 §6.2 表 6-1 与 §7.1 表 7-1。",
            ha="center", va="center", fontproperties=REG, fontsize=9.0, color="#7F7F7F")

    fig.savefig(os.path.join(OUT_DIR, "fig_er_core.png"),
                dpi=220, bbox_inches="tight", pad_inches=0.12, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    make_architecture()
    make_er()
    print("figures written to", OUT_DIR)
