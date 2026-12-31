"""Generate & validate backend/data/questions_100.json (100 bilingual questions, 24 animated playbooks).

Run:
    backend/.venv/Scripts/python.exe backend/data/build_questions.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from build_questions_part1 import _opt, get_playbook_questions

OUT_PATH = ROOT / "questions_100.json"

CHAPTERS = [
    {"id": 1, "en": "Playbook Reads & Live Reactions (Q1–Q20)", "zh": "战术板阅读与实战反应（Q1–Q20）", "range": [1, 20]},
    {"id": 2, "en": "Playbook & Priority Ordering (Q21–Q40)", "zh": "战术反应与优先级排序（Q21–Q40）", "range": [21, 40]},
    {"id": 3, "en": "On-Ball vs. Off-Ball & Scoring Identity (Q41–Q60)", "zh": "持球/无球定位与得分习惯（Q41–Q60）", "range": [41, 60]},
    {"id": 4, "en": "Playmaking & Two-Way Defense (Q61–Q80)", "zh": "组织视野与攻防一体（Q61–Q80）", "range": [61, 80]},
    {"id": 5, "en": "Physicality, Motor & Hoop Philosophy (Q81–Q100)", "zh": "对抗拼抢与篮球哲学（Q81–Q100）", "range": [81, 100]},
]


def _order_q(qid: int, ch: int, en: str, zh: str, opts: List[dict]) -> dict:
    return {
        "id": qid, "chapter": ch, "type": "order",
        "title_en": f"Priority Rank #{qid}", "title_zh": f"优先级排序 #{qid}",
        "prompt_en": en, "prompt_zh": zh, "options": opts,
    }


def _choice_q(qid: int, ch: int, title_en: str, title_zh: str, en: str, zh: str, opts: List[dict]) -> dict:
    return {
        "id": qid, "chapter": ch, "type": "choice",
        "title_en": title_en, "title_zh": title_zh,
        "prompt_en": en, "prompt_zh": zh, "options": opts,
    }


def _scale_q(
    qid: int, ch: int, title_en: str, title_zh: str,
    en: str, zh: str, weights: Dict[str, float],
    pos_bias: float = 0.0, reverse: bool = False,
) -> dict:
    return {
        "id": qid, "chapter": ch, "type": "scale",
        "title_en": title_en, "title_zh": title_zh,
        "prompt_en": en, "prompt_zh": zh,
        "weights": weights, "pos_bias": pos_bias, "reverse": reverse,
    }


EXPRESS_IDS = [
    1, 2, 3, 4, 5, 6, 13, 14, 15, 16, 17, 18,  # 12 animated playbooks (6 order + 6 choice)
    25, 26, 27, 29, 30, 31,                     # 6 priority orderings
    41, 42, 49, 52, 56, 59, 64, 67, 69, 85, 96, 100,  # 12 core hoop identity questions
]


def _clamp_c(v: float, lo: float, hi: float) -> float:
    return round(max(lo, min(hi, v)), 1)


def _attach_option_branches(qs: List[dict]) -> None:
    """Attach live outcome branch animations (optionBranches: A/B/C/D) to all 24 playbooks."""
    for q in qs:
        if not q["type"].startswith("playbook_"):
            continue
        pb = q["playbook"]
        is_half = pb["court"] == "half"
        max_x = 48.0 if is_half else 91.0
        max_y = 45.0 if is_half else 48.0

        user_p = next(p for p in pb["players"] if p.get("isUser"))
        u_end = user_p["keyframes"][-1]
        b_end = pb["ball"][-1]
        rim = (25.0, 6.5) if is_half else (88.0, 25.0)

        act_by_opt = {}
        for act in pb.get("actions", []):
            ok = act.get("optionKey")
            if ok and ok not in act_by_opt:
                act_by_opt[ok] = act

        branches = {}
        for idx, opt in enumerate(q["options"]):
            key = opt["key"]
            act = act_by_opt.get(key)
            en_l = opt["en"].lower()

            if act and act["type"] == "pass":
                # Ball zips along the pass lane to the target teammate
                branches[key] = {
                    "kind": "pass",
                    "ballTarget": {"x": act["x2"], "y": act["y2"]},
                    "playerMoves": {user_p["id"]: {"x": u_end["x"], "y": u_end["y"]}},
                    "callout_en": act.get("label_en") or f"Option {key}: Pass Read",
                    "callout_zh": act.get("label_zh") or f"选项 {key}：传球阅读",
                }
            elif act and act["type"] in ("drive", "cut"):
                # User attacks/cuts to the target spot (with ball if offense ball-handler)
                ball_t = (
                    {"x": act["x2"], "y": act["y2"]}
                    if user_p["team"] == "off" and b_end.get("holder") == user_p["id"]
                    else {"x": b_end["x"], "y": b_end["y"]}
                )
                branches[key] = {
                    "kind": act["type"],
                    "ballTarget": ball_t,
                    "playerMoves": {user_p["id"]: {"x": act["x2"], "y": act["y2"]}},
                    "callout_en": act.get("label_en") or f"Option {key}: Live Move",
                    "callout_zh": act.get("label_zh") or f"选项 {key}：实战移动",
                }
            elif act and act["type"] == "zone":
                branches[key] = {
                    "kind": "defense",
                    "ballTarget": {"x": b_end["x"], "y": b_end["y"]},
                    "playerMoves": {user_p["id"]: {"x": act["x1"], "y": act["y1"]}},
                    "callout_en": act.get("label_en") or f"Option {key}: Anchor Paint",
                    "callout_zh": act.get("label_zh") or f"选项 {key}：镇守禁区",
                }
            else:
                # Synthesize tactical branch motion from basketball cue words
                if any(w in en_l for w in ["3pt", "step-back", "pull-up", "pull back", "shoot", "fadeaway", "flare", "pop"]):
                    # Step back / rise into jumper — ball arcs toward hoop!
                    back_x = _clamp_c(u_end["x"] + (0.0 if is_half else -4.0), 3.0, max_x)
                    back_y = _clamp_c(u_end["y"] + (3.5 if is_half else 0.0), 3.0, max_y)
                    branches[key] = {
                        "kind": "shot",
                        "ballTarget": {"x": rim[0], "y": rim[1]},
                        "playerMoves": {user_p["id"]: {"x": back_x, "y": back_y}},
                        "callout_en": f"Option {key}: Pull-Up / Jumper",
                        "callout_zh": f"选项 {key}：干拔 / 跳投出手",
                    }
                elif any(w in en_l for w in ["pass", "kick", "swing", "skip", "outlet", "lob", "handoff", "hand it"]):
                    # Pass to nearest open teammate
                    mates = [p for p in pb["players"] if p["team"] == user_p["team"] and p["id"] != user_p["id"]]
                    tgt = mates[idx % len(mates)]["keyframes"][-1]
                    branches[key] = {
                        "kind": "pass",
                        "ballTarget": {"x": tgt["x"], "y": tgt["y"]},
                        "playerMoves": {user_p["id"]: {"x": u_end["x"], "y": u_end["y"]}},
                        "callout_en": f"Option {key}: Pass Execution",
                        "callout_zh": f"选项 {key}：传球转移",
                    }
                elif any(w in en_l for w in ["switch", "blitz", "hedge", "stunt", "charge", "steal", "contest", "attach"]):
                    # Defensive shift toward ball or rim
                    dx = _clamp_c((u_end["x"] + b_end["x"]) / 2.0, 3.0, max_x)
                    dy = _clamp_c((u_end["y"] + b_end["y"]) / 2.0, 3.0, max_y)
                    branches[key] = {
                        "kind": "defense",
                        "ballTarget": {"x": b_end["x"], "y": b_end["y"]},
                        "playerMoves": {user_p["id"]: {"x": dx, "y": dy}},
                        "callout_en": f"Option {key}: Defensive Reaction",
                        "callout_zh": f"选项 {key}：防守应变",
                    }
                else:
                    # Attack / snake / seal downhill toward basket
                    nx = _clamp_c(u_end["x"] * 0.45 + rim[0] * 0.55, 4.0, max_x)
                    ny = _clamp_c(u_end["y"] * 0.45 + rim[1] * 0.55, 4.0, max_y)
                    branches[key] = {
                        "kind": "drive",
                        "ballTarget": {"x": nx, "y": ny} if user_p["team"] == "off" else {"x": b_end["x"], "y": b_end["y"]},
                        "playerMoves": {user_p["id"]: {"x": nx, "y": ny}},
                        "callout_en": f"Option {key}: Attack / Relocate",
                        "callout_zh": f"选项 {key}：突破 / 跑位执行",
                    }

        pb["optionBranches"] = branches


def build_all() -> dict:
    qs = get_playbook_questions()
    # Adjust Q21..Q24 chapter tag to 2 so chapters cleanly span 20 each
    for q in qs:
        if q["id"] >= 21:
            q["chapter"] = 2
    _attach_option_branches(qs)

    # Part B: Priority Ordering Questions (Q25-Q40)
    qs.extend([
        _order_q(25, 2,
            "Rank your ideal shot diet from most frequent (#1) to least frequent (#4):",
            "请按你最常使用的得分方式排序（#1 最常见 → #4 最少见）：",
            [
                _opt("A", "Catch-and-shoot & movement 3-pointers", "接球投篮与无球跑位三分", {"three_pt_spacing": 1.6, "efficiency_discipline": 0.7, "on_ball_creation": -0.4}, -0.1),
                _opt("B", "Drives all the way to the rim / layups & dunks", "持球强突篮下 / 上篮与扣篮", {"rim_pressure": 1.6, "scoring_gravity": 0.8}, 0.1),
                _opt("C", "Pull-up midrange jumpers & floaters", "急停中距离跳投与抛投", {"scoring_gravity": 1.1, "on_ball_creation": 0.9, "three_pt_spacing": -0.5}, -0.1),
                _opt("D", "Off-the-dribble step-back / pull-up 3-pointers", "运球后撤步 / 持球干拔三分", {"three_pt_spacing": 1.4, "on_ball_creation": 1.3, "scoring_gravity": 1.0}, -0.6),
            ]),
        _order_q(26, 2,
            "Rank how you most naturally create offense for your team (#1 → #4):",
            "请按你最自然为球队创造进攻的方式排序（#1 → #4）：",
            [
                _opt("A", "Running pick-and-rolls and threading passes to rollers/shooters", "打挡拆并精准传球给顺下和射手", {"playmaking_vision": 1.6, "on_ball_creation": 1.1}, -0.6),
                _opt("B", "Scoring so aggressively that the defense has to double-team me", "侵略性得分逼迫对手夹击", {"scoring_gravity": 1.6, "on_ball_creation": 1.0}, 0.0),
                _opt("C", "Constant off-ball movement, cutting, and screening", "持续无球跑位、空切与掩护", {"efficiency_discipline": 1.1, "on_ball_creation": -0.8, "three_pt_spacing": 0.8}, 0.2),
                _opt("D", "Pushing transition pace and creating early easy buckets", "推快攻节奏制造轻松转换得分", {"pace_versatility": 1.5, "playmaking_vision": 0.7}, -0.2),
            ]),
        _order_q(27, 2,
            "Rank what maximizes your personal impact on a winning team (#1 → #4):",
            "在赢球球队里，按最能最大化你个人价值的角色排序（#1 → #4）：",
            [
                _opt("A", "Having the ball in my hands as the primary creator/engine", "球权在手作为核心发起引擎", {"on_ball_creation": 1.6, "playmaking_vision": 1.1, "scoring_gravity": 0.9}, -0.6),
                _opt("B", "Playing off-ball as a lethal spacer, cutter, and secondary attacker", "无球拉开空间、空切并打二次进攻", {"three_pt_spacing": 1.3, "on_ball_creation": -0.7, "efficiency_discipline": 1.0}, 0.0),
                _opt("C", "Anchoring the defense, rebounding, and setting heavy screens", "镇守禁区防守、抢篮板并做高质量掩护", {"rim_protection": 1.3, "rebounding_physicality": 1.4}, 0.8),
                _opt("D", "Being a two-way Swiss Army knife who fills any gap", "攻防一体瑞士军刀，随时补齐球队短板", {"pace_versatility": 1.4, "perimeter_defense": 1.0, "efficiency_discipline": 0.8}, 0.1),
            ]),
        _order_q(28, 2,
            "Rank how you prefer to beat a tight on-ball defender (#1 → #4):",
            "面对紧逼防守人时，按你最喜欢摆脱他的方式排序（#1 → #4）：",
            [
                _opt("A", "Burst / first-step blow-by and athleticism", "爆发力第一步强突与运动能力", {"rim_pressure": 1.4, "pace_versatility": 1.0}, -0.1),
                _opt("B", "Crafty handle, hesitation, and change of pace", "花哨细腻控球、犹豫步与节奏变化", {"on_ball_creation": 1.5, "playmaking_vision": 0.7}, -0.6),
                _opt("C", "Physical bump, shoulder contact, and body leverage", "身体对抗、肩膀顶开与核心力量优势", {"rebounding_physicality": 1.4, "rim_pressure": 1.0}, 0.6),
                _opt("D", "Quick ball-movement, give-and-go cuts, or shooting right over them", "快速导球、撞墙空切或直接干拔投篮", {"efficiency_discipline": 1.2, "three_pt_spacing": 0.8, "on_ball_creation": -0.4}, 0.1),
            ]),
        _order_q(29, 2,
            "Rank your strongest defensive traits (#1 → #4):",
            "请按你最强的防守特质排序（#1 → #4）：",
            [
                _opt("A", "Locking down the opponent's best perimeter ball-handler 1-on-1", "一对一锁死对方最强外线持球手", {"perimeter_defense": 1.6, "pace_versatility": 0.5}, -0.4),
                _opt("B", "Protecting the rim, blocking and altering shots in the paint", "守护篮下禁区，封盖和改变对手出手", {"rim_protection": 1.7, "rebounding_physicality": 0.7}, 0.9),
                _opt("C", "Reading passing lanes, steals, and live-ball deflections", "预判传球路线，抢断与干扰制造转换", {"perimeter_defense": 1.5, "pace_versatility": 0.9}, -0.3),
                _opt("D", "Team communication, help rotations, switching, and boxing out", "沟通指挥、协防轮转、换防与卡位篮板", {"efficiency_discipline": 1.2, "rebounding_physicality": 0.8, "pace_versatility": 0.8}, 0.2),
            ]),
        _order_q(30, 2,
            "Rank what gives you the biggest adrenaline rush in a game (#1 → #4):",
            "比赛中什么瞬间最能让你肾上腺素飙升（#1 → #4）：",
            [
                _opt("A", "Dropping 30+ and taking over the scoreboard in crunch time", "狂砍30+并在关键时刻接管得分", {"scoring_gravity": 1.6, "on_ball_creation": 0.9}, -0.1),
                _opt("B", "Throwing a no-look dime for a teammate's wide-open layup", "送出绝妙不看人助攻助队友轻松得分", {"playmaking_vision": 1.6, "pace_versatility": 0.6}, -0.5),
                _opt("C", "Getting a huge chase-down block or locking up a star scorer", "送出追身大帽或关键回合死防对方核心", {"rim_protection": 1.2, "perimeter_defense": 1.2}, 0.3),
                _opt("D", "Hitting back-to-back deep threes forcing an opponent timeout", "连续命中超远三分直接打停对手", {"three_pt_spacing": 1.6, "scoring_gravity": 0.8}, -0.3),
            ]),
        _order_q(31, 2,
            "Rank your preferred offensive role in the half-court (#1 → #4):",
            "按你最喜欢的半场进攻角色排序（#1 → #4）：",
            [
                _opt("A", "Primary ball-handler orchestrating every possession", "主控球手，掌控几乎每个回合发起", {"on_ball_creation": 1.6, "playmaking_vision": 1.3}, -0.7),
                _opt("B", "Secondary wing creator attacking tilted defenses and closeouts", "侧翼二号发起点，抓轮转破绽突破", {"rim_pressure": 1.1, "pace_versatility": 0.9, "scoring_gravity": 0.7}, 0.0),
                _opt("C", "Floor-spacing shooter / off-ball finisher (low turnovers)", "外线空间射手 / 高效无球终结者", {"three_pt_spacing": 1.5, "efficiency_discipline": 1.2, "on_ball_creation": -0.7}, -0.1),
                _opt("D", "Interior hub / roll-man / post presence", "内线轴心 / 顺下终结 / 低位支点", {"rebounding_physicality": 1.3, "rim_protection": 0.9, "rim_pressure": 0.8}, 0.9),
            ]),
        _order_q(32, 2,
            "Rank your finishing toolkit around the basket (#1 → #4):",
            "按你篮下终结武器库熟练度排序（#1 → #4）：",
            [
                _opt("A", "Power through contact, dunking, or drawing free throws", "对抗强起扣篮或制造身体接触罚球", {"rim_pressure": 1.5, "rebounding_physicality": 1.0}, 0.5),
                _opt("B", "Acrobatic layups, reverses, and English off the glass", "高难度拉杆、反篮与细腻擦板", {"on_ball_creation": 1.0, "scoring_gravity": 0.9, "pace_versatility": 0.7}, -0.4),
                _opt("C", "Soft floaters, runners, and push-shots before help arrives", "在护框手起跳前用抛投/小挑篮柔和终结", {"efficiency_discipline": 1.1, "playmaking_vision": 0.6}, -0.5),
                _opt("D", "Pump-fakes, up-and-unders, and patient footwork", "假动作晃飞防守、上下步与扎实脚步", {"efficiency_discipline": 1.2, "rebounding_physicality": 0.7}, 0.5),
            ]),
        _order_q(33, 2,
            "Rank how you contribute when your jumper isn't falling (#1 → #4):",
            "当你的跳投手感冰凉时，按你继续贡献球队的方式排序（#1 → #4）：",
            [
                _opt("A", "Attack the rim relentlessly to get to the free-throw line", "坚决冲击篮下造犯规，用罚球找手感", {"rim_pressure": 1.5, "scoring_gravity": 0.7}, 0.0),
                _opt("B", "Ramp up passing and organize easy looks for teammates", "增加传球串联，为队友制造轻松得分", {"playmaking_vision": 1.5, "efficiency_discipline": 0.8}, -0.4),
                _opt("C", "Turn up defense, crash the glass, and hunt hustle plays", "拉满防守强度、冲抢篮板与拼抢脏活", {"perimeter_defense": 1.0, "rebounding_physicality": 1.2, "rim_protection": 0.6}, 0.4),
                _opt("D", "Keep shooting confidently — shooters shoot through slumps", "保持自信继续出手，射手靠投篮找回手感", {"three_pt_spacing": 1.4, "scoring_gravity": 0.9, "efficiency_discipline": -0.5}, -0.2),
            ]),
        _order_q(34, 2,
            "Rank your passing style (#1 → #4):",
            "请按你的传球风格排序（#1 → #4）：",
            [
                _opt("A", "Creative high-difficulty passes (lobs, wrap-arounds, skips)", "高难度创造性传球（空接、击地绕防、长传）", {"playmaking_vision": 1.6, "on_ball_creation": 0.8, "efficiency_discipline": -0.4}, -0.5),
                _opt("B", "Crisp, timely, zero-turnover simple reads", "干脆利落、极低失误的稳健基础传导", {"efficiency_discipline": 1.5, "playmaking_vision": 0.8}, 0.0),
                _opt("C", "Drive-and-kick sprays out to 3-point shooters", "突破吸引收缩后分球外线射手", {"rim_pressure": 1.0, "playmaking_vision": 1.2}, -0.3),
                _opt("D", "Quick interior / high-low feeds and handoffs", "内线高低位连线与高质量手递手", {"playmaking_vision": 0.9, "rebounding_physicality": 0.8}, 0.7),
            ]),
        _order_q(35, 2,
            "Rank your physical & athletic identity on the court (#1 → #4):",
            "请按你在场上的身体/运动特质排序（#1 → #4）：",
            [
                _opt("A", "Speed, quickness, and lateral agility", "速度、启动爆发与横移敏捷", {"pace_versatility": 1.3, "perimeter_defense": 1.0}, -0.6),
                _opt("B", "Size, length, and verticality", "身高臂展与垂直弹跳", {"rim_protection": 1.5, "rebounding_physicality": 0.9}, 0.8),
                _opt("C", "Strength, toughness, and absorbing contact", "力量对抗与强硬体格", {"rebounding_physicality": 1.5, "rim_pressure": 0.9}, 0.6),
                _opt("D", "Endurance, nonstop motor, and conditioning", "充沛体能与不知疲倦的跑动马达", {"pace_versatility": 1.4, "efficiency_discipline": 0.7}, 0.0),
            ]),
        _order_q(36, 2,
            "Rank your biggest priorities when defending off the ball (#1 → #4):",
            "无球防守时，按你最优先关注的事项排序（#1 → #4）：",
            [
                _opt("A", "Denying my man the catch aggressively", "紧贴绕前拒绝让对位人接球", {"perimeter_defense": 1.3, "pace_versatility": 0.7}, -0.2),
                _opt("B", "Staying in help position (gap / low-man) to protect the paint", "守住协防位置随时保护禁区", {"rim_protection": 1.3, "efficiency_discipline": 1.0}, 0.5),
                _opt("C", "Ball-hawking passing lanes for steals and fast breaks", "紧盯传球路线随时断球打快攻", {"perimeter_defense": 1.5, "pace_versatility": 0.9}, -0.3),
                _opt("D", "Preparing early to box out and secure the defensive rebound", "提前寻找卡位目标保护后场篮板", {"rebounding_physicality": 1.6, "efficiency_discipline": 0.6}, 0.6),
            ]),
        _order_q(37, 2,
            "Rank your screening & off-ball habits (#1 → #4):",
            "请按你的掩护与无球习惯排序（#1 → #4）：",
            [
                _opt("A", "Setting hard ball screens and rolling hard to the rim", "扎实做球掩护并全力顺下冲击篮筐", {"rebounding_physicality": 1.2, "rim_pressure": 1.0}, 0.8),
                _opt("B", "Setting screens and popping out to the 3PT/midrange", "掩护后外弹拉开投三分或中距离", {"three_pt_spacing": 1.4, "efficiency_discipline": 0.8}, 0.3),
                _opt("C", "Running nonstop off pin-downs and flares to tire my defender", "不知疲倦绕掩护兜出消耗防守人", {"three_pt_spacing": 1.3, "pace_versatility": 1.1, "on_ball_creation": -0.6}, -0.2),
                _opt("D", "Spacing patiently in the corner and slashing backdoor", "耐心底角拉开，看防守松懈立刻反跑空切", {"efficiency_discipline": 1.2, "three_pt_spacing": 0.9}, -0.1),
            ]),
        _order_q(38, 2,
            "Rank what teammates rely on you most for in the final 2 minutes (#1 → #4):",
            "最后2分钟决胜时刻，按队友最依赖你的方面排序（#1 → #4）：",
            [
                _opt("A", "Taking the final shot — ISO creation under pressure", "在高压下接管单打投出致命一击", {"scoring_gravity": 1.5, "on_ball_creation": 1.4}, -0.2),
                _opt("B", "Making the right read — scoring OR passing as defense dictates", "做出最正确阅读，看防守选择攻或传", {"playmaking_vision": 1.4, "efficiency_discipline": 1.2}, -0.3),
                _opt("C", "Guarding the opponent's best player on the decisive stop", "锁死对方头号球星拿下关键防守回合", {"perimeter_defense": 1.3, "rim_protection": 0.8}, 0.1),
                _opt("D", "Securing the clutch rebound, free throws, and hustle plays", "抓下关键篮板、稳罚进球与拼抢球权", {"rebounding_physicality": 1.4, "efficiency_discipline": 1.0}, 0.5),
            ]),
        _order_q(39, 2,
            "Rank these areas from MOST like your weakness (#1) to your STRONGEST (#4):",
            "请按最像你短板（#1）→ 最强项（#4）给以下能力排序：",
            [
                _opt("A", "Creating tough shots off the dribble in isolation", "在单打中自主运球创造高难度得分", {"on_ball_creation": -1.3, "scoring_gravity": -0.8}, 0.3),
                _opt("B", "Defending bigs in the paint / blocking shots", "在禁区顶防大个并保护篮筐盖帽", {"rim_protection": -1.4, "rebounding_physicality": -0.9}, -0.6),
                _opt("C", "Shooting high-volume 3-pointers off the bounce", "高产量运球干拔投三分", {"three_pt_spacing": -1.4, "on_ball_creation": -0.5}, 0.4),
                _opt("D", "Running the offense as the primary point guard", "作为主控后卫全盘掌控球队进攻", {"playmaking_vision": -1.4, "on_ball_creation": -0.6}, 0.5),
            ]),
        _order_q(40, 2,
            "Rank the game tempo & rhythm you thrive in (#1 → #4):",
            "请按你最如鱼得水的比赛节奏排序（#1 → #4）：",
            [
                _opt("A", "Track-meet fast pace — run after every make or miss", "田径式高速节奏，无论进不进都全速推进", {"pace_versatility": 1.6, "rim_pressure": 0.8}, -0.2),
                _opt("B", "Controlled, methodical pace — dissect coverages patiently", "稳健慢节奏，像下棋一样拆解每一次防守", {"on_ball_creation": 1.1, "playmaking_vision": 1.1, "efficiency_discipline": 0.8}, -0.3),
                _opt("C", "Constant motion & quick-trigger pass-cut-shoot flow (0.5s)", "0.5秒快速决策的团队传切流畅进攻", {"efficiency_discipline": 1.3, "three_pt_spacing": 0.8, "on_ball_creation": -0.6}, 0.0),
                _opt("D", "Physical, bruising half-court grind where toughness wins", "肉搏式阵地战，靠强硬对抗和篮板赢球", {"rebounding_physicality": 1.5, "rim_protection": 0.9}, 0.7),
            ]),
    ])

    # Part C1: On-Ball vs Off-Ball (Q41-Q48)
    qs.extend([
        _choice_q(41, 3, "Max Effectiveness Role", "最大化能力定位",
            "What genuinely maximizes your effectiveness on the court?",
            "客观来说，哪种打法最能最大化你在场上的能力？",
            [
                _opt("A", "Pure On-Ball Engine (initiate almost every trip)", "纯持球核心引擎（主导几乎所有回合）", {"on_ball_creation": 1.8, "playmaking_vision": 1.1, "scoring_gravity": 0.9}, -0.7),
                _opt("B", "On-Ball Heavy (70% create / 30% off-ball)", "偏向持球（70% 发起 / 30% 无球）", {"on_ball_creation": 1.1, "scoring_gravity": 0.8, "playmaking_vision": 0.6}, -0.3),
                _opt("C", "True Hybrid (50% create / 50% off-ball)", "真正双能均衡（50% 持球 / 50% 无球）", {"pace_versatility": 1.2, "efficiency_discipline": 0.7}, 0.0),
                _opt("D", "Off-Ball Specialist (20% dribble / 80% space, cut, finish)", "无球专精（80% 拉开空间、空切与终结）", {"on_ball_creation": -1.5, "three_pt_spacing": 1.0, "efficiency_discipline": 1.1}, 0.3),
            ]),
        _choice_q(42, 3, "Personal Preference (Ball)", "个人喜好（有球/无球）",
            "Regardless of effectiveness, what do you personally LOVE playing more?",
            "抛开效率不谈，你内心最享受哪种打球方式？",
            [
                _opt("A", "Always having the ball in my hands making plays", "球一直在我手里掌控比赛", {"on_ball_creation": 1.6, "scoring_gravity": 0.8}, -0.6),
                _opt("B", "Leading possessions with occasional off-ball rest", "主导大多回合，偶尔无球歇口气", {"on_ball_creation": 0.9, "pace_versatility": 0.6}, -0.2),
                _opt("C", "Equal mix of creating and finishing off teammates", "既能自主发起也爱接球终结", {"pace_versatility": 1.0, "efficiency_discipline": 0.8}, 0.0),
                _opt("D", "Moving off-ball, cutting, and catching-and-shooting", "不停无球跑位、空切和接球就投", {"on_ball_creation": -1.3, "three_pt_spacing": 1.1, "efficiency_discipline": 0.9}, 0.2),
            ]),
        _scale_q(43, 3, "Zero-Touch Impact", "无球影响力",
            "When I don't touch the ball for 3–4 possessions, my impact barely drops because of spacing, screening, and defense.",
            "即使连续3–4个回合没摸到球，我依然靠空间牵制、掩护和防守产生巨大影响。",
            {"on_ball_creation": -1.1, "efficiency_discipline": 1.1, "perimeter_defense": 0.6, "three_pt_spacing": 0.5}, 0.2),
        _scale_q(44, 3, "Dribble Comfort", "持球掌控感",
            "I feel most comfortable when the offense runs directly through my dribble and decision-making.",
            "进攻直接交由我的运球与决策发起时，我感觉最自在且状态最好。",
            {"on_ball_creation": 1.4, "playmaking_vision": 0.8, "scoring_gravity": 0.7}, -0.5),
        _scale_q(45, 3, "0.5-Second Flow", "0.5秒快速决策",
            "I love catching the ball on the move (curls, flares, handoffs) and acting within 0.5 seconds.",
            "我热爱在移动中接球（绕掩护、手递手），并在0.5秒内完成投篮、突破或出球。",
            {"three_pt_spacing": 1.0, "efficiency_discipline": 1.1, "pace_versatility": 0.7}, -0.1),
        _choice_q(46, 3, "Playing Beside a Star PG", "搭档顶级主控",
            "When a skilled primary ball-handler is already on my team, I naturally:",
            "如果队里已经有一名顶级控球核心，我会很自然地：",
            [
                _opt("A", "Take turns initiating and share primary playmaking", "轮流持球主导，分担组织压力", {"on_ball_creation": 1.1, "playmaking_vision": 1.0}, -0.4),
                _opt("B", "Become their favorite pick-and-roll screener and finisher", "成为他最喜欢的挡拆掩护顺下搭档", {"rebounding_physicality": 1.4, "rim_pressure": 1.0}, 0.8),
                _opt("C", "Space the floor as their #1 kick-out shooting target", "在外线拉开空间，做头号接球投篮点", {"three_pt_spacing": 1.6, "on_ball_creation": -0.6}, -0.1),
                _opt("D", "Slash off their drives and crash the offensive glass", "趁他吸引防守疯狂空切并冲抢前场板", {"rim_pressure": 1.1, "rebounding_physicality": 1.0, "pace_versatility": 0.8}, 0.2),
            ]),
        _scale_q(47, 3, "Vocal Organizer", "场上指挥官",
            "I regularly call out sets, direct teammates to spacing spots, and organize offense vocally.",
            "我经常在场上大声喊战术、指挥队友站位并梳理进攻。",
            {"playmaking_vision": 1.3, "efficiency_discipline": 0.8, "on_ball_creation": 0.6}, -0.5),
        _scale_q(48, 3, "Low-Shot Winning Impact", "低出手赢球心态",
            "I am completely happy finishing with very few shots if I dominated defensively and helped win.",
            "只要我在防守端统治比赛、拼抢篮板并帮助球队赢球，全场出手很少我也完全开心。",
            {"scoring_gravity": -1.0, "perimeter_defense": 1.0, "rim_protection": 0.8, "efficiency_discipline": 1.0}, 0.3),
    ])

    # Part C2: Scoring Gravity, Shot Diet & Efficiency (Q49-Q58)
    qs.extend([
        _scale_q(49, 3, "25+ Point Load", "高产得分责任",
            "If my team needs 25+ points tonight to win, I want that scoring load on my shoulders.",
            "如果今晚球队需要25+分才能赢球，我渴望把这份得分重担扛在肩上。",
            {"scoring_gravity": 1.6, "on_ball_creation": 0.9}, -0.1),
        _scale_q(50, 3, "Efficiency Over Volume", "效率优先于产量",
            "I prioritize high shooting efficiency and clean looks over putting up huge point totals.",
            "相比刷出高分，我更看重高命中率与合理的出手选择。",
            {"efficiency_discipline": 1.6, "scoring_gravity": -0.4}, 0.1),
        _scale_q(51, 3, "Midrange Weapon", "中距离武器",
            "The midrange jumper (pull-ups, fadeaways, elbows) is a genuine weapon I actively hunt.",
            "中距离跳投（急停、后仰、肘区）是我主动寻找的常规得分武器。",
            {"scoring_gravity": 1.0, "on_ball_creation": 0.9, "three_pt_spacing": -0.8}, 0.1),
        _scale_q(52, 3, "Deep 3PT Range", "超远三分牵制",
            "I regularly hunt shots from well beyond the 3-point arc to stretch defenses.",
            "我经常在三分线外一步甚至更远的位置出手，强行拉爆对手防线。",
            {"three_pt_spacing": 1.7, "scoring_gravity": 0.7}, -0.3),
        _scale_q(53, 3, "Off-the-Dribble Shooting", "自主运球投射",
            "I prefer shooting off the dribble (step-backs, pull-ups) more than spot-up catch-and-shoot.",
            "相比定点接球投篮，我更喜欢运球后的急停干拔与后撤步投射。",
            {"on_ball_creation": 1.4, "three_pt_spacing": 0.7, "efficiency_discipline": -0.3}, -0.5),
        _scale_q(54, 3, "Foul-Drawing Aggression", "造犯规杀伤力",
            "Getting fouled and living at the free-throw line is a major, intentional part of my scoring.",
            "持续制造身体接触并走上罚球线，是我刻意且核心的得分手段。",
            {"rim_pressure": 1.6, "scoring_gravity": 0.8}, 0.2),
        _scale_q(55, 3, "Hot-Hand Shot Toughness", "顶投强解心态",
            "When I'm in rhythm, I keep hunting tough shots even with a hand directly in my face.",
            "一旦手感发烫，哪怕防守人贴脸干扰我依然敢于继续高难度强投。",
            {"scoring_gravity": 1.3, "on_ball_creation": 1.1, "efficiency_discipline": -0.7}, -0.2),
        _choice_q(56, 3, "Favorite Scoring Zone", "最致命得分区域",
            "Where on the floor do you feel most unstoppable scoring?",
            "在球场的哪个区域得分时，你觉得自己最难被阻挡？",
            [
                _opt("A", "Deep beyond the 3-point arc", "超远三分线外", {"three_pt_spacing": 1.7, "scoring_gravity": 0.8}, -0.5),
                _opt("B", "Wing perimeter & three-level off the dribble", "侧翼外线与三威胁运球区域", {"on_ball_creation": 1.1, "scoring_gravity": 1.1, "three_pt_spacing": 0.7}, -0.2),
                _opt("C", "Elbows, mid-post & turnaround range", "肘区、中低位背身区域", {"scoring_gravity": 1.2, "efficiency_discipline": 0.6, "three_pt_spacing": -0.5}, 0.4),
                _opt("D", "Right at the rim & deep paint", "篮下三秒区与禁区深处", {"rim_pressure": 1.6, "rebounding_physicality": 1.1}, 0.8),
            ]),
        _scale_q(57, 3, "Low-Post Back-to-Basket", "低位背身强攻",
            "I actively hunt low-post touches with my back to the basket to punish defenders.",
            "我经常主动要求低位背身单打，用身体与脚步惩罚防守者。",
            {"rebounding_physicality": 1.3, "rim_pressure": 1.1, "three_pt_spacing": -0.9}, 0.8),
        _scale_q(58, 3, "Free-Throw Touch", "罚球稳定度",
            "I take pride in shooting free throws at an elite clip (80%+ mentality) under pressure.",
            "我对自己的罚球手感很有信心，高压下依然追求80%+的稳健命中率。",
            {"efficiency_discipline": 1.1, "three_pt_spacing": 0.9}, -0.2),
    ])

    # Part C3: Playmaking, Vision & Ball Security (Q59-Q66)
    qs.extend([
        _scale_q(59, 3, "Joy of the Assist", "助攻成就感",
            "I genuinely enjoy getting an assist just as much as—or more than—scoring myself.",
            "送出一次漂亮的助攻让我获得的快乐，不亚于甚至超过自己得分。",
            {"playmaking_vision": 1.6, "scoring_gravity": -0.4}, -0.4),
        _scale_q(60, 3, "Anticipation Vision", "提前一拍预判",
            "I often see passing windows a beat before my teammate gets open and lead them there.",
            "我常常在队友还没彻底跑出空位前，就提前看到传球窗口并送出提前量球。",
            {"playmaking_vision": 1.7, "efficiency_discipline": 0.7}, -0.4),
        _scale_q(61, 4, "High-Risk High-Reward Passes", "高风险高回报传球",
            "I attempt daring passes (lobs, tight-window bounce passes, skips) even with turnover risk.",
            "即使伴随一定失误风险，我也敢于尝试高难度空接、穿透击地与大范围长传。",
            {"playmaking_vision": 1.4, "on_ball_creation": 0.7, "efficiency_discipline": -0.8}, -0.4),
        _scale_q(62, 4, "Ultra-Low Turnover Security", "极致护球控制",
            "Taking care of the ball with ultra-low turnovers is one of my biggest strengths.",
            "严控失误、爱惜每一个球权是我最大的优势之一。",
            {"efficiency_discipline": 1.6, "on_ball_creation": -0.2}, 0.0),
        _scale_q(63, 4, "Short-Roll & Hub Passing", "高位与短顺下策应",
            "Even from the post, elbow, or short-roll, I look to spray passes to cutters and shooters.",
            "即便在低位、肘区或短顺下位置，我也习惯第一时间策应寻找空切手与射手。",
            {"playmaking_vision": 1.3, "efficiency_discipline": 0.9}, 0.5),
        _choice_q(64, 4, "Ideal Box-Score Balance", "理想得分助攻比例",
            "Your ideal scoring-to-assist statline in a great game feels like:",
            "一场属于你的代表作，数据栏里得分和助攻最接近哪种比例？",
            [
                _opt("A", "10+ assists, score only when the defense leaves it", "10+ 助攻，只在防守放空时出手", {"playmaking_vision": 1.8, "scoring_gravity": -0.6}, -0.7),
                _opt("B", "25+ pts & 8+ asts balanced offensive engine", "25+ 分 & 8+ 助攻，得分组织一手抓", {"on_ball_creation": 1.5, "playmaking_vision": 1.3, "scoring_gravity": 1.3}, -0.5),
                _opt("C", "25+ pts & 3–4 asts score-first weapon", "25+ 分 & 3–4 助攻，纯粹终结利器", {"scoring_gravity": 1.7, "playmaking_vision": -0.5}, 0.0),
                _opt("D", "Efficient points with 1–3 crisp simple passes", "高效率终结 + 1–3 次干脆简单传导", {"efficiency_discipline": 1.4, "on_ball_creation": -0.8}, 0.4),
            ]),
        _scale_q(65, 4, "Eye Manipulation", "眼神欺骗协防",
            "I regularly manipulate help defenders with look-offs and ball-fakes before passing.",
            "我经常用眼神和假传动作骗开协防人，再送出真正的传球。",
            {"playmaking_vision": 1.5, "on_ball_creation": 0.8}, -0.4),
        _scale_q(66, 4, "Calm vs. Double-Teams", "面对包夹冷静度",
            "When double-teamed, I stay tall and calm to hit the open man rather than forcing a shot.",
            "遭遇包夹时我能保持冷静站高出球，绝不强行顶着两个人出手。",
            {"playmaking_vision": 1.2, "efficiency_discipline": 1.3}, 0.1),
    ])

    # Part C4: Two-Way Identity & Defense (Q67-Q78)
    qs.extend([
        _choice_q(67, 4, "Two-Way Identity", "攻防一体自我定位",
            "Do you consider yourself a true two-way player?",
            "你认为自己是真正的“攻防一体（Two-Way）”球员吗？",
            [
                _opt("A", "Defense is actually my #1 calling card", "防守其实才是我最响亮的招牌", {"perimeter_defense": 1.5, "rim_protection": 1.2, "scoring_gravity": -0.6}, 0.3),
                _opt("B", "True balanced two-way — equally proud of both ends", "真正的攻防一体，对攻守两端同样自豪", {"perimeter_defense": 1.1, "rim_protection": 0.8, "pace_versatility": 1.0, "scoring_gravity": 0.6}, 0.1),
                _opt("C", "Offense-first, solid team defender", "进攻优先，防守端做好本职轮转", {"scoring_gravity": 1.0, "efficiency_discipline": 0.5, "perimeter_defense": -0.3}, -0.1),
                _opt("D", "Pure offensive weapon — save energy to score", "纯进攻利器，把体力留给撕碎防线", {"scoring_gravity": 1.5, "on_ball_creation": 1.0, "perimeter_defense": -1.1, "rim_protection": -0.9}, -0.3),
            ]),
        _scale_q(68, 4, "Guarding Best Scorer", "主动请缨防核心",
            "I actively ask to guard the opponent's best perimeter scorer.",
            "我经常主动要求去主防对手最难防的外线头号得分手。",
            {"perimeter_defense": 1.7, "pace_versatility": 0.6}, -0.2),
        _scale_q(69, 4, "Paint Protection", "禁区护框核心",
            "Protecting the rim and blocking or altering shots in the paint is central to my game.",
            "保护篮下、送出封盖或改变对手禁区出手是我比赛的核心组成部分。",
            {"rim_protection": 1.8, "rebounding_physicality": 0.8}, 0.9),
        _scale_q(70, 4, "Passing-Lane Gambling", "断球博弈风格",
            "I gamble for steals and deflections in passing lanes to spark fast breaks.",
            "我喜欢在传球路线上积极赌断球和干扰，从而直接点燃快攻。",
            {"perimeter_defense": 1.5, "pace_versatility": 0.9, "efficiency_discipline": -0.5}, -0.3),
        _scale_q(71, 4, "Solid No-Foul Discipline", "稳健不伸手防守",
            "I prefer staying disciplined (no reaching, no biting on fakes) over hunting flashy blocks/steals.",
            "相比赌抢断盖帽，我更注重防守纪律（不伸手、不跳假动作、稳稳干扰）。",
            {"efficiency_discipline": 1.4, "perimeter_defense": 0.6, "rim_protection": -0.2}, 0.0),
        _scale_q(72, 4, "Multi-Positional Switching", "多位置无限换防",
            "I can comfortably switch across multiple positions (quick guards to strong wings/bigs).",
            "我可以自如地换防多个位置，既能跟住小后卫也能顶防锋线/内线。",
            {"pace_versatility": 1.4, "perimeter_defense": 1.0, "rim_protection": 0.7}, 0.2),
        _scale_q(73, 4, "Defensive Quarterback", "防守端大声指挥",
            "I am the loudest defensive communicator — calling screens, switches, and rotations early.",
            "我是场上喊声最大的防守指挥官，总是提前提醒掩护、换防与补防。",
            {"efficiency_discipline": 1.2, "rim_protection": 0.8, "rebounding_physicality": 0.6}, 0.4),
        _scale_q(74, 4, "94-Foot Full-Court Pressure", "全场94英尺领防",
            "Picking up ball-handlers full-court and pressuring 94 feet fits my playing style.",
            "全场紧逼领防持球人、94英尺消耗对手非常适合我的球风。",
            {"perimeter_defense": 1.6, "pace_versatility": 1.1}, -0.6),
        _scale_q(75, 4, "Foul-Trouble Avoidance", "控制犯规留在场上",
            "I rarely pick up cheap fouls and pride myself on staying out of foul trouble.",
            "我极少领到无谓犯规，非常注重控制犯规数以留在场上。",
            {"efficiency_discipline": 1.3}, 0.0),
        _choice_q(76, 4, "Rim Contest Instinct", "护框瞬间本能",
            "When an opponent drives straight into the paint near you, your first instinct is:",
            "当对手直冲禁区靠近你时，你的第一本能是：",
            [
                _opt("A", "Meet them at the summit for a block", "迎面起跳在最高点送出封盖", {"rim_protection": 1.8}, 0.8),
                _opt("B", "Wall up vertically with both arms straight up", "垂直起跳高举双臂形成防守墙", {"rim_protection": 1.3, "efficiency_discipline": 1.1}, 0.7),
                _opt("C", "Swipe down at the ball on the gather", "在对方合球瞬间下手切球掏球", {"perimeter_defense": 1.5}, -0.4),
                _opt("D", "Slide in early to take a charge", "提前滑步站稳造进攻犯规", {"efficiency_discipline": 1.2, "rebounding_physicality": 0.7}, 0.0),
            ]),
        _scale_q(77, 4, "Chasing Shooters Around Screens", "绕掩护追防射手",
            "I love chasing shooters relentlessly around multiple screens without losing contact.",
            "我热爱不知疲倦地绕过层层掩护，死死缠住对方射手不给呼吸空间。",
            {"perimeter_defense": 1.4, "pace_versatility": 1.0}, -0.3),
        _scale_q(78, 4, "Forcing Tough Long Twos", "魔球防守理念",
            "I take pride in forcing opponents into contested long twos instead of layups or threes.",
            "我很自豪能把对手赶去投高难度干扰中距离，而不是轻松上篮或三分。",
            {"efficiency_discipline": 1.2, "perimeter_defense": 0.9, "rim_protection": 0.6}, 0.1),
    ])

    # Part C5: Rebounding, Physicality & Hustle (Q79-Q86)
    qs.extend([
        _scale_q(79, 4, "Offensive Glass Crashing", "前场篮板冲抢",
            "Crashing the offensive glass for second-chance putbacks is a consistent source of points for me.",
            "积极冲抢前场篮板补篮，是我稳定的得分来源之一。",
            {"rebounding_physicality": 1.6, "rim_pressure": 0.8}, 0.7),
        _scale_q(80, 4, "Aggressive Defensive Boards", "主动控制后场板",
            "I hunt defensive rebounds aggressively — even over taller teammates — to control possession.",
            "即便身边有更高的队友，我也会积极冲抢后场篮板掌控球权。",
            {"rebounding_physicality": 1.5, "pace_versatility": 0.6}, 0.3),
        _scale_q(81, 5, "Physical Contact Lover", "热爱身体对抗",
            "I thrive in physical, contact-heavy games and enjoy initiating body bumps on both ends.",
            "在强对抗肉搏战中我如鱼得水，攻防两端都喜欢主动上身体。",
            {"rebounding_physicality": 1.5, "rim_pressure": 1.1}, 0.5),
        _scale_q(82, 5, "Bone-Crushing Screens", "高质量掩护砖墙",
            "Setting bone-crushing screens to free teammates is something I genuinely take pride in.",
            "扎扎实实做好高质量掩护为队友撕开空间，是我很引以为傲的细节。",
            {"rebounding_physicality": 1.3, "efficiency_discipline": 1.0, "on_ball_creation": -0.5}, 0.8),
        _scale_q(83, 5, "Nonstop Hustle Motor", "拼抢永动机",
            "I out-hustle almost everyone — diving for loose balls and sprinting back every single trip.",
            "我的拼劲超过场上大多数人：飞身救地板球、每回合全力退防。",
            {"pace_versatility": 1.3, "perimeter_defense": 1.0, "rebounding_physicality": 0.9}, 0.1),
        _scale_q(84, 5, "Finesse Over Power", "灵巧柔和胜过蛮力",
            "I use finesse, angles, and touch far more than brute strength or power.",
            "我更依赖脚步、角度与柔和手感，而不是纯粹的蛮力对抗。",
            {"rebounding_physicality": -1.2, "efficiency_discipline": 0.8, "three_pt_spacing": 0.7}, -0.4),
        _choice_q(85, 5, "Physical Archetype Frame", "场上体型定位",
            "Your natural frame / on-court physical archetype feels closest to:",
            "你在球场上的自然体型与风格定位最接近哪种？",
            [
                _opt("A", "Quick / crafty Lead Guard", "敏捷灵巧的控球后卫", {"on_ball_creation": 1.0, "playmaking_vision": 1.0, "rim_protection": -0.8}, -1.0),
                _opt("B", "Long, versatile Wing", "臂展出色、多才多艺的侧翼", {"perimeter_defense": 0.9, "pace_versatility": 1.0, "three_pt_spacing": 0.6}, -0.1),
                _opt("C", "Big, strong Power Forward", "强壮有力的锋线内线摇摆", {"rebounding_physicality": 1.2, "rim_pressure": 0.9}, 0.6),
                _opt("D", "Towering Interior Anchor", "高大威猛的禁区中锋支柱", {"rim_protection": 1.6, "rebounding_physicality": 1.4, "three_pt_spacing": -0.6}, 1.0),
            ]),
        _scale_q(86, 5, "Double-Double Threat", "两双机器属性",
            "I regularly finish games with double-doubles (points + rebounds or points + assists).",
            "我经常能打出两双数据（得分+篮板 或 得分+助攻）。",
            {"rebounding_physicality": 1.0, "playmaking_vision": 0.7, "pace_versatility": 1.1}, 0.2),
    ])

    # Part C6: Pace, Versatility, Mentality & Philosophy (Q87-Q100)
    qs.extend([
        _scale_q(87, 5, "Open-Court Speed", "开放球场快攻杀手",
            "I am at my deadliest in the open court — attacking before defenses can set.",
            "一旦打起开放式快攻转换，趁对手未落位攻击时我最具威胁。",
            {"pace_versatility": 1.6, "rim_pressure": 0.9}, -0.1),
        _scale_q(88, 5, "Half-Court Chess", "阵地战慢节奏拆解",
            "I prefer slowing the game down into half-court chess to dissect coverages patiently.",
            "我更喜欢放慢节奏打阵地战象棋，耐心阅读并拆解每一道防守。",
            {"efficiency_discipline": 1.1, "playmaking_vision": 1.0, "pace_versatility": -0.9}, -0.1),
        _scale_q(89, 5, "All-Around Stat Stuffer", "全能数据栏填满者",
            "My stat sheet usually looks completely filled (PTS, REB, AST, STL, BLK).",
            "我的数据栏往往非常全面（得分、篮板、助攻、抢断、盖帽样样都有）。",
            {"pace_versatility": 1.6, "rebounding_physicality": 0.7, "playmaking_vision": 0.7, "perimeter_defense": 0.6}, 0.1),
        _scale_q(90, 5, "Flair & Showmanship", "华丽球风与创造力",
            "I love playing with flair — creative handles, bold finishes, and putting on a show.",
            "我喜欢充满灵气的华丽球风：创造性运球、大胆终结与点燃全场的传球。",
            {"on_ball_creation": 1.2, "pace_versatility": 0.8, "efficiency_discipline": -0.5}, -0.4),
        _scale_q(91, 5, "Textbook Fundamentals", "教科书级基本功",
            "My game is built on fundamentals, footwork, and textbook execution over flashiness.",
            "我的球风建立在扎实基本功、标准脚步与精准执行力之上。",
            {"efficiency_discipline": 1.6, "on_ball_creation": -0.2}, 0.1),
        _scale_q(92, 5, "High-Fire Emotion", "激情点燃全队",
            "I play with visible fire and emotion to energize myself and my teammates.",
            "我带着强烈激情和感染力打球，用情绪能量点燃自己和队友。",
            {"pace_versatility": 0.9, "rebounding_physicality": 0.8, "perimeter_defense": 0.7}, 0.1),
        _scale_q(93, 5, "Ice-Cold Composure", "冷血大心脏",
            "I stay ice-cold and expressionless under pressure — never too high, never too low.",
            "越是关键高压时刻，我越冷静面无表情，从不大起大落。",
            {"efficiency_discipline": 1.4, "scoring_gravity": 0.6}, -0.1),
        _scale_q(94, 5, "Heavy-Minutes Ironman", "铁人高负荷出战",
            "I prefer playing heavy minutes and carrying a huge workload rather than sitting to rest.",
            "我宁愿打满高负荷出场时间持续扛起球队，也不想坐场边休息。",
            {"scoring_gravity": 0.9, "pace_versatility": 1.1, "on_ball_creation": 0.6}, 0.0),
        _scale_q(95, 5, "Positionless Hybrid", "无位置时代怪兽",
            "I stretch the floor as a big (or play bigger than my height inside) — I defy rigid boxes.",
            "我能作为大个子拉出去投三分，或以小防大镇守内线，不被传统位置定义。",
            {"three_pt_spacing": 0.8, "pace_versatility": 1.3, "rim_protection": 0.5}, 0.1),
        _choice_q(96, 5, "5-Minute Scout Tagline", "球探5分钟第一印象",
            "If a scout watched 5 minutes of you hooping, what single phrase would they write first?",
            "如果球探只看你打5分钟球，笔记本第一行最可能写下什么评语？",
            [
                _opt("A", "Lethal Shot-Maker / Bucket-Getter", "冷血得分机器 / 无解终结者", {"scoring_gravity": 1.7, "three_pt_spacing": 1.0, "on_ball_creation": 0.9}, -0.2),
                _opt("B", "Floor General / Offensive Maestro", "球场大脑 / 进攻指挥大师", {"playmaking_vision": 1.7, "efficiency_discipline": 1.0, "on_ball_creation": 1.0}, -0.6),
                _opt("C", "Relentless Two-Way Disruptor", "无休止的攻防一体撕咬者", {"perimeter_defense": 1.5, "pace_versatility": 1.1, "efficiency_discipline": 0.7}, -0.1),
                _opt("D", "Dominant Paint Force / Versatile Hub", "禁区统治力 / 全能内线中枢", {"rim_protection": 1.5, "rebounding_physicality": 1.5, "playmaking_vision": 0.6}, 0.9),
            ]),
        _scale_q(97, 5, "Adaptive Counter Scorer", "因势利导阅读进攻",
            "I adapt my scoring approach every game based on what the defense gives me.",
            "我每场都会根据对手的防守布置灵活调整得分方式，而不是死磕同一招。",
            {"efficiency_discipline": 1.3, "playmaking_vision": 0.8, "pace_versatility": 0.7}, 0.0),
        _scale_q(98, 5, "Star-in-Role Sacrifice", "极致团队角色牺牲",
            "I gladly sacrifice my personal stats completely if playing a strict specialty role wins.",
            "只要能赢球，我完全愿意牺牲个人数据，严格扮演3D或蓝领掩护等专精角色。",
            {"scoring_gravity": -0.9, "efficiency_discipline": 1.4, "on_ball_creation": -0.8}, 0.2),
        _scale_q(99, 5, "Final-Shot Ownership", "绝杀球归属权",
            "With 10 seconds left on the line, I ALWAYS want the ball in my hands to decide it.",
            "最后10秒决胜时刻，我永远希望把球交到我手里来决定比赛胜负。",
            {"scoring_gravity": 1.5, "on_ball_creation": 1.5, "efficiency_discipline": -0.3}, -0.2),
        _choice_q(100, 5, "Core Basketball Philosophy", "核心篮球哲学",
            "Pick the overarching basketball philosophy that best describes how you hoop:",
            "请选择最能代表你整个篮球哲学的信条：",
            [
                _opt("A", "Out-think the game — angles, reads, and control", "用头脑赢球：角度、阅读与绝对掌控", {"playmaking_vision": 1.5, "efficiency_discipline": 1.4}, -0.3),
                _opt("B", "Out-skill the defense — unguardable shot-making & footwork", "用技术赢球：无解投射与细腻脚步", {"scoring_gravity": 1.5, "three_pt_spacing": 1.2, "on_ball_creation": 1.1}, -0.2),
                _opt("C", "Out-work & out-tough everyone — defense, glass, and grit", "用强硬赢球：铁血防守、篮板与拼搏", {"rebounding_physicality": 1.5, "perimeter_defense": 1.2, "rim_protection": 1.1}, 0.5),
                _opt("D", "Out-pace & out-athlete them — rim pressure & explosiveness", "用天赋与速度赢球：冲击篮筐与爆炸输出", {"pace_versatility": 1.5, "rim_pressure": 1.5}, -0.1),
            ]),
    ])

    # === STRICT VALIDATION ===
    assert len(qs) == 100, f"Expected 100 questions, got {len(qs)}"
    ids = [q["id"] for q in qs]
    assert ids == list(range(1, 101)), "Question IDs must be strictly 1..100"

    playbooks = [q for q in qs if q["type"].startswith("playbook_")]
    assert len(playbooks) == 24, f"Expected 24 playbooks, got {len(playbooks)}"
    for pq in playbooks:
        pb = pq["playbook"]
        assert pb["court"] in ("half", "full")
        assert len(pb["players"]) == 10, f"Q{pq['id']} must have 10 players"
        off = sum(1 for p in pb["players"] if p["team"] == "off")
        df = sum(1 for p in pb["players"] if p["team"] == "def")
        assert off == 5 and df == 5, f"Q{pq['id']} must have 5 off & 5 def players"
        assert sum(1 for p in pb["players"] if p.get("isUser")) == 1, f"Q{pq['id']} must mark 1 user player"
        assert set(pb.get("optionBranches", {}).keys()) == {"A", "B", "C", "D"}, f"Q{pq['id']} missing optionBranches"

    for q in qs:
        assert q.get("prompt_en") and q.get("prompt_zh"), f"Q{q['id']} missing bilingual prompt"
        if "options" in q:
            assert len(q["options"]) == 4, f"Q{q['id']} must have 4 options"
            for o in q["options"]:
                assert o.get("en") and o.get("zh"), f"Q{q['id']} opt {o['key']} missing EN/ZH"

    # Zero NBA team/player trivia check
    banned = ["lebron", "curry", "kobe", "jokic", "lakers", "warriors", "celtics", "wizards", "nba"]
    blob = json.dumps(qs, ensure_ascii=False).lower()
    for w in banned:
        assert w not in blob, f"Found banned NBA trivia term '{w}' in questions_100.json"

    payload = {
        "version": "2.0",
        "total_questions": len(qs),
        "playbook_count": len(playbooks),
        "express_ids": EXPRESS_IDS,
        "chapters": CHAPTERS,
        "questions": qs,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[questions] Generated and validated {len(qs)} bilingual questions ({len(playbooks)} animated 10-player playbooks) -> {OUT_PATH}")
    return payload


if __name__ == "__main__":
    build_all()
