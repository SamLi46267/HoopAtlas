"""Part 1: 24 interactive 10-player animated basketball playbook questions (Q1-Q24), EN + ZH."""
from __future__ import annotations

from typing import Dict, List


def _kf(pts: List[tuple]) -> List[dict]:
    return [{"t": float(t), "x": float(x), "y": float(y)} for t, x, y in pts]


def _bkf(pts: List[tuple]) -> List[dict]:
    return [{"t": float(t), "x": float(x), "y": float(y), "holder": str(h)} for t, x, y, h in pts]


def _p(pid: str, team: str, kfs: List[tuple], is_user: bool = False, role_en: str = "", role_zh: str = "") -> dict:
    return {
        "id": pid,
        "team": team,  # "off" | "def"
        "label": pid,
        "isUser": is_user,
        "role_en": role_en,
        "role_zh": role_zh,
        "keyframes": _kf(kfs),
    }


def _act(kind: str, x1: float, y1: float, x2: float, y2: float, opt: str | None = None, label_en: str = "", label_zh: str = "") -> dict:
    d = {"type": kind, "x1": float(x1), "y1": float(y1), "x2": float(x2), "y2": float(y2)}
    if opt:
        d["optionKey"] = opt
    if label_en:
        d["label_en"] = label_en
        d["label_zh"] = label_zh or label_en
    return d


def _opt(key: str, en: str, zh: str, weights: Dict[str, float], pos_bias: float = 0.0) -> dict:
    return {"key": key, "en": en, "zh": zh, "weights": weights, "pos_bias": pos_bias}


def get_playbook_questions() -> List[dict]:
    qs: List[dict] = []

    # Q1: Half-Court High P&R vs. Drop Coverage (playbook_order)
    qs.append({
        "id": 1, "chapter": 1, "type": "playbook_order",
        "title_en": "High P&R vs. Drop Coverage", "title_zh": "高位挡拆面对沉退防守",
        "prompt_en": "You (O1) turn the corner off O5's top screen. X5 drops into the paint while X1 fights over. Rank the order you scan defenders/reads (1st → 4th):",
        "prompt_zh": "你（O1）借 O5 高位掩护绕过。X5 沉退守禁区，X1 挤过掩护追防。请按你的观察/阅读顺序排序（第1 → 第4）：",
        "playbook": {
            "court": "half", "durationMs": 4200,
            "scenario_en": "Half-Court · High P&R · Drop", "scenario_zh": "半场 · 高位挡拆 · 沉退",
            "players": [
                _p("O1", "off", [(0, 25, 31), (0.4, 21, 27), (0.8, 22, 18), (1, 23, 16)], True, "Ball Handler", "持球人"),
                _p("O2", "off", [(0, 42, 23), (0.5, 43, 21), (1, 44, 19)], False, "Wing Spacer", "侧翼射手"),
                _p("O3", "off", [(0, 7, 23), (0.5, 6, 20), (1, 6, 17)], False, "Weak Wing", "弱侧翼"),
                _p("O4", "off", [(0, 5, 7), (0.5, 4, 6), (1, 4, 6)], False, "Corner Spacer", "底角射手"),
                _p("O5", "off", [(0, 21, 25), (0.35, 22, 25), (0.7, 24, 15), (1, 25, 11)], False, "Screener/Roller", "掩护顺下"),
                _p("X1", "def", [(0, 25, 28), (0.45, 23, 24.5), (0.85, 23.5, 21), (1, 24, 19)], False, "On-Ball Def", "持球防守"),
                _p("X2", "def", [(0, 38, 21), (0.5, 37, 19), (1, 38, 18)], False, "Wing Def", "侧翼防守"),
                _p("X3", "def", [(0, 13, 20), (0.5, 14, 17), (1, 13, 16)], False, "Nail Help", "罚球线协防"),
                _p("X4", "def", [(0, 11, 9), (0.5, 15, 9), (1, 17, 9)], False, "Low-Man Tag", "弱侧底角协防"),
                _p("X5", "def", [(0, 23, 18), (0.45, 23.5, 14), (0.85, 24.5, 10.5), (1, 25, 9)], False, "Drop Big", "沉退中锋"),
            ],
            "ball": _bkf([(0, 25, 31, "O1"), (0.4, 21, 27, "O1"), (0.8, 22, 18, "O1"), (1, 23, 16, "O1")]),
            "actions": [
                _act("screen", 20, 25, 23.5, 25),
                _act("drive", 22, 18, 24, 10, "A", "Pull-up / Drop", "干拔/抛投"),
                _act("cut", 22, 24, 25, 11, "C", "Roll Lane", "顺下路线"),
                _act("pass", 22, 18, 5, 6, "C", "Skip Corner", "大转移底角"),
                _act("pass", 22, 18, 43, 19, "D", "Kick Wing", "分球侧翼"),
            ],
        },
        "options": [
            _opt("A", "X5's depth & feet (pull-up 3 / midrange floater window)", "观察 X5 沉退深度（中距离干拔 / 抛投窗口）", {"scoring_gravity": 1.2, "three_pt_spacing": 0.9, "on_ball_creation": 1.0}, -0.4),
            _opt("B", "X1's hip position (snake dribble / lock them on your back)", "观察 X1 追防髋部（蛇形运球 / 锁在身后）", {"on_ball_creation": 1.2, "efficiency_discipline": 0.9, "playmaking_vision": 0.7}, -0.6),
            _opt("C", "Weak-side low-man X4 (pocket pass to roller vs. skip to corner)", "观察弱侧低位协防 X4（击地顺下 / 甩底角）", {"playmaking_vision": 1.5, "efficiency_discipline": 0.8}, -0.5),
            _opt("D", "Strong-side wing X2 (quick kick-out for catch-and-shoot 3)", "观察强侧侧翼 X2（快速分球接投三分）", {"playmaking_vision": 0.9, "three_pt_spacing": 0.7, "pace_versatility": 0.6}, -0.2),
        ],
    })

    # Q2: Half-Court High P&R vs. Hard Hedge / Blitz (playbook_order)
    qs.append({
        "id": 2, "chapter": 1, "type": "playbook_order",
        "title_en": "High P&R vs. Hard Hedge / Blitz", "title_zh": "高位挡拆面对强延误/夹击",
        "prompt_en": "X5 jumps out hard to trap you (O1) with X1 above the arc while O5 short-rolls to the nail. Rank your read sequence (1st → 4th):",
        "prompt_zh": "X5 强硬上提与 X1 在三分线外夹击你（O1），O5 短顺下至罚球线。请按阅读顺序排序（第1 → 第4）：",
        "playbook": {
            "court": "half", "durationMs": 4200,
            "scenario_en": "Half-Court · High P&R · Blitz", "scenario_zh": "半场 · 高位挡拆 · 夹击",
            "players": [
                _p("O1", "off", [(0, 26, 32), (0.4, 21, 29), (0.8, 19, 31), (1, 18.5, 31)], True, "Ball Handler", "持球人"),
                _p("O2", "off", [(0, 42, 24), (0.5, 43, 22), (1, 44, 18)], False, "Wing", "侧翼"),
                _p("O3", "off", [(0, 7, 25), (0.5, 6, 22), (1, 5, 19)], False, "Weak Wing", "弱侧翼"),
                _p("O4", "off", [(0, 45, 7), (0.5, 45, 7), (1, 45, 7)], False, "Corner", "底角"),
                _p("O5", "off", [(0, 22, 27), (0.4, 23, 26), (0.8, 25, 18), (1, 25, 17)], False, "Short Roller", "短顺下"),
                _p("X1", "def", [(0, 26, 29), (0.45, 22.5, 27), (0.85, 20.5, 28), (1, 20, 28)], False, "Trap Guard", "夹击后卫"),
                _p("X2", "def", [(0, 38, 22), (0.5, 37, 20), (1, 35, 18)], False, "Strong Help", "强侧轮转"),
                _p("X3", "def", [(0, 12, 22), (0.5, 13, 19), (1, 14, 17)], False, "Weak Wing Def", "弱侧防"),
                _p("X4", "def", [(0, 39, 9), (0.5, 34, 10), (1, 29, 10)], False, "Tag Big", "协防内线"),
                _p("X5", "def", [(0, 23, 22), (0.45, 20, 26), (0.85, 18, 28.5), (1, 18, 28.5)], False, "Blitz Big", "夹击中锋"),
            ],
            "ball": _bkf([(0, 26, 32, "O1"), (0.4, 21, 29, "O1"), (0.8, 19, 31, "O1"), (1, 19, 31, "O1")]),
            "actions": [
                _act("screen", 21, 26.5, 24.5, 26.5),
                _act("drive", 19, 31, 21, 22, "A", "Split Gap", "劈开夹击"),
                _act("pass", 19, 31, 25, 17, "B", "Short-Roll", "短顺下击地"),
                _act("pass", 19, 31, 44, 18, "D", "Cross Skip", "长传转移"),
            ],
        },
        "options": [
            _opt("A", "Immediate split-dribble gap between X1 and X5", "第一时间从 X1 与 X5 夹击缝隙中劈开突破", {"on_ball_creation": 1.3, "rim_pressure": 1.2, "scoring_gravity": 0.9}, -0.6),
            _opt("B", "Short-roll pocket pass to O5 at the free-throw line", "击地短传给罚球线短顺下的 O5 处理 4打3", {"playmaking_vision": 1.5, "efficiency_discipline": 1.2}, -0.5),
            _opt("C", "Retreat-dribble reset to pull defenders higher, then swing", "后撤运球拉高防守，再稳妥转移球", {"efficiency_discipline": 1.3, "on_ball_creation": 0.5, "playmaking_vision": 0.6}, -0.3),
            _opt("D", "Skip pass across the court to weak-side shooter O3", "大范围长传转移给弱侧外线空位射手 O3", {"playmaking_vision": 1.2, "three_pt_spacing": 0.8}, -0.4),
        ],
    })

    # Q3: Side P&R vs. ICE (Baseline Force) (playbook_order)
    qs.append({
        "id": 3, "chapter": 1, "type": "playbook_order",
        "title_en": "Side P&R vs. ICE Coverage", "title_zh": "边路挡拆面对 ICE（逼底线）",
        "prompt_en": "X1 forces you (O1) away from the middle screen toward the sideline while X5 stays low. Rank your attack order (1st → 4th):",
        "prompt_zh": "X1 封锁中路掩护强行逼你（O1）走底线，X5 低位蹲守。请按你的处理顺序排序（第1 → 第4）：",
        "playbook": {
            "court": "half", "durationMs": 4200,
            "scenario_en": "Half-Court · Side P&R · ICE", "scenario_zh": "半场 · 边路挡拆 · 逼底线",
            "players": [
                _p("O1", "off", [(0, 41, 22), (0.4, 43, 17), (0.8, 43, 12), (1, 42, 11)], True, "Ball Handler", "持球人"),
                _p("O2", "off", [(0, 25, 31), (0.5, 25, 31), (1, 26, 30)], False, "Top Spacer", "弧顶射手"),
                _p("O3", "off", [(0, 7, 23), (0.5, 6, 20), (1, 6, 17)], False, "Weak Wing", "弱侧翼"),
                _p("O4", "off", [(0, 5, 7), (0.5, 4, 6), (1, 4, 6)], False, "Opp Corner", "弱侧底角"),
                _p("O5", "off", [(0, 35, 22), (0.45, 35, 23), (0.85, 33, 25), (1, 32, 26)], False, "Pop Big", "外弹内线"),
                _p("X1", "def", [(0, 38, 22), (0.45, 40, 18), (0.85, 40.5, 13.5), (1, 40, 12)], False, "ICE Guard", "逼底线防守"),
                _p("X2", "def", [(0, 26, 27), (0.5, 26, 26), (1, 26, 26)], False, "Top Def", "弧顶防守"),
                _p("X3", "def", [(0, 12, 20), (0.5, 12, 18), (1, 13, 16)], False, "Help Wing", "弱侧协防"),
                _p("X4", "def", [(0, 10, 9), (0.5, 14, 9), (1, 16, 9)], False, "Low Man", "底角低位协防"),
                _p("X5", "def", [(0, 32, 16), (0.45, 34, 12), (0.85, 37, 9), (1, 37, 9)], False, "Contain Big", "低位护框"),
            ],
            "ball": _bkf([(0, 41, 22, "O1"), (0.4, 43, 17, "O1"), (0.8, 43, 12, "O1"), (1, 42, 11, "O1")]),
            "actions": [
                _act("screen", 35, 21, 35, 24),
                _act("drive", 43, 17, 42, 7, "A", "Reject Baseline", "强突底线"),
                _act("pass", 42, 11, 32, 26, "C", "Pick & Pop", "外弹中远投"),
                _act("pass", 42, 11, 4, 6, "D", "Cross Skip", "横跨底角"),
            ],
        },
        "options": [
            _opt("A", "Reject the screen hard down the sideline to attack the rim", "果断反跑掩护沿着底线强突篮下", {"rim_pressure": 1.4, "scoring_gravity": 1.0, "pace_versatility": 0.6}, -0.3),
            _opt("B", "Pull back into a step-back 3 behind the arc", "急停后撤步回到三分线外强投三分", {"three_pt_spacing": 1.4, "on_ball_creation": 1.1, "scoring_gravity": 0.8}, -0.5),
            _opt("C", "Hit O5 popping above the break for a pick-and-pop jumper", "回传给外弹至45度角的 O5 接球跳投", {"playmaking_vision": 1.1, "efficiency_discipline": 1.1}, -0.2),
            _opt("D", "Probe baseline and whip a cross-court skip to the opposite corner", "深入底线压迫防守后大范围横传弱侧底角", {"playmaking_vision": 1.4, "on_ball_creation": 0.6}, -0.4),
        ],
    })

    # Q4: Full-Court 3-on-2 Fast Break (Middle Ball-Handler) (playbook_order)
    qs.append({
        "id": 4, "chapter": 1, "type": "playbook_order",
        "title_en": "3-on-2 Fast Break (Middle Lane)", "title_zh": "全场 3打2 快攻推进",
        "prompt_en": "You push the middle lane with O2 and O3 filling both wings against a tandem (X1 top, X5 rim). Rank what you read first → last:",
        "prompt_zh": "你从全场中路高速推进，O2 与 O3 分走两翼，面对两名纵向落位防守人（X1 上、X5 下）。请按阅读顺序排序：",
        "playbook": {
            "court": "full", "durationMs": 4000,
            "scenario_en": "Full-Court · 3-on-2 Transition", "scenario_zh": "全场 · 3打2 快攻转换",
            "players": [
                _p("O1", "off", [(0, 30, 25), (0.4, 50, 25), (0.8, 69, 25), (1, 73, 25)], True, "Ball Handler", "持球推进"),
                _p("O2", "off", [(0, 36, 9), (0.4, 56, 8), (0.8, 76, 8), (1, 80, 9)], False, "Right Wing", "右翼快下"),
                _p("O3", "off", [(0, 36, 41), (0.4, 56, 42), (0.8, 76, 42), (1, 80, 41)], False, "Left Wing", "左翼快下"),
                _p("O4", "off", [(0, 18, 20), (0.4, 34, 21), (0.8, 52, 22), (1, 58, 23)], False, "Trailing Big", "拖车跟进"),
                _p("O5", "off", [(0, 14, 31), (0.4, 28, 30), (0.8, 42, 28), (1, 47, 27)], False, "Trail 2", "后场跟进"),
                _p("X1", "def", [(0, 56, 25), (0.45, 67, 25), (0.85, 76, 25), (1, 76, 25)], False, "Top Tandem", "上线防守"),
                _p("X5", "def", [(0, 68, 25), (0.45, 78, 25), (0.85, 85, 25), (1, 86, 25)], False, "Rim Tandem", "篮下防守"),
                _p("X2", "def", [(0, 28, 13), (0.45, 45, 13), (0.85, 62, 13), (1, 66, 13)], False, "Chasing Def", "回追防守"),
                _p("X3", "def", [(0, 24, 38), (0.45, 41, 38), (0.85, 58, 38), (1, 63, 38)], False, "Chasing Def", "回追防守"),
                _p("X4", "def", [(0, 18, 26), (0.45, 34, 26), (0.85, 49, 26), (1, 54, 26)], False, "Trailing Def", "后场回追"),
            ],
            "ball": _bkf([(0, 30, 25, "O1"), (0.4, 50, 25, "O1"), (0.8, 69, 25, "O1"), (1, 73, 25, "O1")]),
            "actions": [
                _act("pass", 73, 25, 80, 9, "A", "Hit Wing O2", "分球右翼"),
                _act("pass", 73, 25, 80, 41, "A", "Hit Wing O3", "分球左翼"),
                _act("drive", 73, 25, 88, 25, "B", "Euro to Rim", "欧洲步攻筐"),
                _act("pass", 73, 25, 58, 23, "C", "Trailer 3", "回传拖车三分"),
            ],
        },
        "options": [
            _opt("A", "Top defender X1's lean/shoulders (to pass opposite side)", "观察上线防守 X1 重心偏向（分球另一侧翼）", {"playmaking_vision": 1.4, "pace_versatility": 1.0, "efficiency_discipline": 0.7}, -0.5),
            _opt("B", "Rim protector X5's feet (euro-step / finish at the rim myself)", "观察篮下 X5 脚步（欧洲步或强硬自主终结）", {"rim_pressure": 1.4, "scoring_gravity": 1.0, "pace_versatility": 0.8}, -0.2),
            _opt("C", "Trailing big O4 arriving late for a trailer 3", "关注后排拖车跟进的 O4 投追身三分", {"playmaking_vision": 0.9, "three_pt_spacing": 0.9}, -0.1),
            _opt("D", "Your own pull-up 3 rhythm at the top of the key", "寻找自己急停追身三分的节奏窗口", {"three_pt_spacing": 1.4, "on_ball_creation": 0.9, "scoring_gravity": 0.9}, -0.5),
        ],
    })

    # Q5: Full-Court 2-on-1 Fast Break (playbook_order)
    qs.append({
        "id": 5, "chapter": 1, "type": "playbook_order",
        "title_en": "2-on-1 Fast Break Execution", "title_zh": "全场 2打1 快攻终结",
        "prompt_en": "One defender (X4) backpedals in the paint; your teammate O2 sprints beside you. Rank your attack priority (1st → 4th):",
        "prompt_zh": "前方仅剩一名防守人（X4）退防禁区，队友 O2 与你并肩冲刺。请按你的攻击优先级排序（第1 → 第4）：",
        "playbook": {
            "court": "full", "durationMs": 3800,
            "scenario_en": "Full-Court · 2-on-1 Break", "scenario_zh": "全场 · 2打1 快攻",
            "players": [
                _p("O1", "off", [(0, 38, 15), (0.45, 58, 16), (0.85, 76, 19), (1, 79, 20)], True, "Ball Handler", "持球人"),
                _p("O2", "off", [(0, 38, 35), (0.45, 59, 34), (0.85, 77, 32), (1, 81, 31)], False, "Lane Runner", "跟进队友"),
                _p("O3", "off", [(0, 22, 10), (0.5, 40, 9), (1, 56, 9)], False, "Trailer", "后场"),
                _p("O4", "off", [(0, 18, 25), (0.5, 36, 25), (1, 52, 25)], False, "Trailer", "后场"),
                _p("O5", "off", [(0, 15, 38), (0.5, 32, 38), (1, 48, 38)], False, "Trailer", "后场"),
                _p("X4", "def", [(0, 62, 25), (0.45, 72, 25), (0.85, 81, 25), (1, 83, 24)], False, "Last Def", "最后防守"),
                _p("X1", "def", [(0, 32, 19), (0.5, 50, 20), (1, 66, 21)], False, "Chaser", "追防"),
                _p("X2", "def", [(0, 26, 33), (0.5, 44, 33), (1, 61, 32)], False, "Chaser", "追防"),
                _p("X3", "def", [(0, 20, 12), (0.5, 36, 12), (1, 50, 12)], False, "Trail", "回追"),
                _p("X5", "def", [(0, 16, 28), (0.5, 31, 28), (1, 44, 28)], False, "Trail", "回追"),
            ],
            "ball": _bkf([(0, 38, 15, "O1"), (0.45, 58, 16, "O1"), (0.85, 76, 19, "O1"), (1, 79, 20, "O1")]),
            "actions": [
                _act("drive", 79, 20, 85, 24, "A", "Attack Hip", "顶住防守人"),
                _act("pass", 79, 20, 81, 31, "A", "Late Drop", "最后击地分球"),
                _act("drive", 79, 20, 88, 25, "B", "Finish Through", "强硬造犯规"),
            ],
        },
        "options": [
            _opt("A", "Attack defender's body to force commitment, then drop a late bounce pass", "直冲防守人迫使其选边，最后时刻击地分球", {"playmaking_vision": 1.4, "efficiency_discipline": 1.2, "rim_pressure": 0.7}, -0.3),
            _opt("B", "Take the contact myself for an and-1 finish at the rim", "主动寻找身体对抗，自己强硬终结造2+1", {"rim_pressure": 1.5, "rebounding_physicality": 0.8, "scoring_gravity": 1.0}, 0.2),
            _opt("C", "Throw an early lob/lead pass before the defender sets their feet", "趁防守未落位提前吊高球/提前量传球", {"pace_versatility": 1.2, "playmaking_vision": 0.9}, -0.2),
            _opt("D", "Pull up smoothly at the elbow/3PT line if the defender sags deep", "若对手死守篮下，果断在肘区/三分线急停跳投", {"three_pt_spacing": 1.2, "scoring_gravity": 0.7, "on_ball_creation": 0.6}, -0.4),
        ],
    })

    # Q6: Full-Court Transition Defense 2-on-3 Disadvantage (playbook_order)
    qs.append({
        "id": 6, "chapter": 1, "type": "playbook_order",
        "title_en": "Transition Defense (2-on-3)", "title_zh": "全场退防 2防3 劣势",
        "prompt_en": "Three opponents sprint at you (X1) and one recovering teammate (X2). Rank your defensive priorities (1st → 4th):",
        "prompt_zh": "三名进攻球员高速冲向你（X1）和一名回追队友（X2）。请按你的防守优先级排序（第1 → 第4）：",
        "playbook": {
            "court": "full", "durationMs": 4000,
            "scenario_en": "Full-Court · 2-on-3 Defense", "scenario_zh": "全场 · 2防3 退防",
            "players": [
                _p("O1", "off", [(0, 32, 25), (0.45, 52, 25), (0.85, 70, 25), (1, 74, 25)], False, "Ball Handler", "持球人"),
                _p("O2", "off", [(0, 38, 9), (0.45, 58, 8), (0.85, 76, 9), (1, 80, 10)], False, "Wing Shooter", "翼侧射手"),
                _p("O3", "off", [(0, 38, 41), (0.45, 58, 42), (0.85, 76, 41), (1, 80, 40)], False, "Rim Runner", "快下前锋"),
                _p("O4", "off", [(0, 15, 22), (0.5, 32, 22), (1, 46, 22)], False, "Trailer", "跟进"),
                _p("O5", "off", [(0, 12, 30), (0.5, 28, 30), (1, 42, 30)], False, "Trailer", "跟进"),
                _p("X1", "def", [(0, 58, 25), (0.45, 70, 25), (0.85, 81, 25), (1, 83, 25)], True, "Back Defender", "篮下守护"),
                _p("X2", "def", [(0, 50, 17), (0.45, 64, 17), (0.85, 74, 18), (1, 75, 19)], False, "Recovering Def", "回防队友"),
                _p("X3", "def", [(0, 26, 25), (0.5, 44, 25), (1, 60, 25)], False, "Chaser", "追防"),
                _p("X4", "def", [(0, 20, 11), (0.5, 38, 11), (1, 53, 12)], False, "Trail", "回追"),
                _p("X5", "def", [(0, 18, 39), (0.5, 36, 39), (1, 51, 38)], False, "Trail", "回追"),
            ],
            "ball": _bkf([(0, 32, 25, "O1"), (0.45, 52, 25, "O1"), (0.85, 70, 25, "O1"), (1, 74, 25, "O1")]),
            "actions": [
                _act("zone", 83, 25, 83, 25, "A", "Protect Rim", "死守禁区"),
                _act("drive", 83, 25, 75, 25, "B", "Stunt Ball", "扑出延误"),
                _act("drive", 83, 25, 80, 10, "C", "Chase Shooter", "扑防三分"),
                _act("pass", 74, 25, 80, 40, "D", "Bait Lane", "诱捕传球路线"),
            ],
        },
        "options": [
            _opt("A", "Protect the paint/rim first — never give up a free layup", "优先死守禁区篮下，绝不轻易丢上篮", {"rim_protection": 1.5, "rebounding_physicality": 0.9, "efficiency_discipline": 0.6}, 0.6),
            _opt("B", "Stunt aggressively at the ball-handler to slow them down", "主动上前假扑持球人，强行拖慢进攻节奏", {"perimeter_defense": 1.2, "pace_versatility": 1.0}, -0.3),
            _opt("C", "Run the deadliest transition 3PT shooter off the wing", "优先扑出去封堵最致命的转换三分射手", {"perimeter_defense": 1.1, "pace_versatility": 0.7}, -0.2),
            _opt("D", "Bait the passing lane to gamble for a momentum steal", "诱导传球路线，赌一把改变士气的抢断", {"perimeter_defense": 1.4, "pace_versatility": 0.6, "efficiency_discipline": -0.5}, -0.4),
        ],
    })

    # Q7: Half-Court Post Touch — Double-Team Coming (playbook_order)
    qs.append({
        "id": 7, "chapter": 1, "type": "playbook_order",
        "title_en": "Low Post Double-Team Read", "title_zh": "低位背身面对包夹阅读",
        "prompt_en": "You catch on the left block (O4) and X2 sprints down to double-team you. Rank your read order (1st → 4th):",
        "prompt_zh": "你在左侧低位（O4）接球，弱侧防守人 X2 迅速下来包夹。请按阅读顺序排序（第1 → 第4）：",
        "playbook": {
            "court": "half", "durationMs": 4200,
            "scenario_en": "Half-Court · Post Double", "scenario_zh": "半场 · 低位夹击",
            "players": [
                _p("O1", "off", [(0, 14, 29), (0.5, 16, 29), (1, 18, 28)], False, "Entry Guard", "传球后卫"),
                _p("O2", "off", [(0, 42, 22), (0.5, 43, 21), (1, 43, 19)], False, "Open Shooter", "空位射手"),
                _p("O3", "off", [(0, 44, 6), (0.5, 36, 5.5), (1, 30, 6)], False, "Baseline Cutter", "底线空切"),
                _p("O4", "off", [(0, 17, 10), (0.4, 17, 10), (0.8, 18, 11), (1, 18, 11)], True, "Post Player", "低位核心"),
                _p("O5", "off", [(0, 32, 16), (0.5, 30, 14), (1, 29, 11)], False, "Dunker Big", "扣篮位"),
                _p("X1", "def", [(0, 17, 25), (0.5, 19, 25), (1, 20, 24)], False, "Guard Def", "外线防守"),
                _p("X2", "def", [(0, 36, 19), (0.45, 29, 15), (0.85, 22, 12.5), (1, 21, 12)], False, "Doubler", "协防包夹"),
                _p("X3", "def", [(0, 39, 9), (0.5, 36, 9), (1, 34, 9)], False, "Rotator", "弱侧轮转"),
                _p("X4", "def", [(0, 21, 10), (0.5, 20, 10), (1, 20, 10)], False, "Post Def", "低位单防"),
                _p("X5", "def", [(0, 31, 12), (0.5, 29, 11), (1, 28, 10)], False, "Rim Help", "禁区协防"),
            ],
            "ball": _bkf([(0, 17, 10, "O4"), (0.4, 17, 10, "O4"), (0.8, 18, 11, "O4"), (1, 18, 11, "O4")]),
            "actions": [
                _act("drive", 18, 11, 24, 7, "A", "Spin Early", "提前转身攻筐"),
                _act("pass", 18, 11, 43, 19, "B", "Kick Shooter", "分球空位射手"),
                _act("pass", 18, 11, 30, 6, "C", "Baseline Cut", "传底线空切"),
            ],
        },
        "options": [
            _opt("A", "Beat the double early with a quick spin/drop-step toward the rim", "趁包夹合拢前快速转身/沉步强吃篮下", {"rim_pressure": 1.3, "rebounding_physicality": 1.0, "scoring_gravity": 1.0}, 0.7),
            _opt("B", "Immediately kick out to the open shooter O2 whose man doubled", "第一时间出球给放空下来的射手 O2", {"playmaking_vision": 1.4, "efficiency_discipline": 1.2}, 0.3),
            _opt("C", "Hit the baseline cutter O3 diving behind the collapsing defense", "精准找到沿底线反跑切入的 O3", {"playmaking_vision": 1.5, "pace_versatility": 0.6}, 0.4),
            _opt("D", "Face up into a turnaround fadeaway over the first defender", "面筐/背身转身后仰跳投单吃第一道防守", {"scoring_gravity": 1.3, "on_ball_creation": 1.1, "efficiency_discipline": -0.2}, 0.5),
        ],
    })

    # Q8: Half-Court Off-Ball Pin-Down Curl (playbook_order)
    qs.append({
        "id": 8, "chapter": 1, "type": "playbook_order",
        "title_en": "Off-Ball Pin-Down Read", "title_zh": "无球下掩护绕出阅读",
        "prompt_en": "You (O2) sprint around O4's baseline pin-down screen toward the wing as X2 chases. Rank the order you read your defender (1st → 4th):",
        "prompt_zh": "你（O2）绕着 O4 的无球下掩护向侧翼兜出，X2 紧追不舍。请按你的观察/选择顺序排序：",
        "playbook": {
            "court": "half", "durationMs": 4000,
            "scenario_en": "Half-Court · Off-Ball Pin-Down", "scenario_zh": "半场 · 无球下掩护",
            "players": [
                _p("O1", "off", [(0, 22, 31), (0.5, 22, 30), (1, 22, 29)], False, "Passer", "传球手"),
                _p("O2", "off", [(0, 42, 7), (0.4, 38, 12), (0.8, 37, 20), (1, 39, 25)], True, "Shooter/Cutter", "无球跑位"),
                _p("O3", "off", [(0, 7, 22), (0.5, 6, 20), (1, 6, 18)], False, "Weak Wing", "弱侧翼"),
                _p("O4", "off", [(0, 34, 15), (0.5, 34, 16), (1, 33, 18)], False, "Screener", "掩护人"),
                _p("O5", "off", [(0, 14, 9), (0.5, 16, 10), (1, 18, 10)], False, "Dunker", "弱侧内线"),
                _p("X1", "def", [(0, 22, 28), (0.5, 22, 27), (1, 22, 26)], False, "Ball Def", "持球防"),
                _p("X2", "def", [(0, 40, 8), (0.45, 38.5, 13.5), (0.85, 38, 21), (1, 38, 23)], False, "Chaser", "追防人"),
                _p("X3", "def", [(0, 11, 20), (0.5, 12, 18), (1, 12, 17)], False, "Weak Def", "弱侧防"),
                _p("X4", "def", [(0, 31, 14), (0.5, 32, 16), (1, 31, 17)], False, "Screen Def", "掩护防"),
                _p("X5", "def", [(0, 19, 9), (0.5, 21, 9), (1, 22, 9)], False, "Rim Help", "护框"),
            ],
            "ball": _bkf([(0, 22, 31, "O1"), (0.5, 22, 30, "O1"), (0.85, 32, 27, "O2"), (1, 39, 25, "O2")]),
            "actions": [
                _act("screen", 32.5, 15.5, 35.5, 15.5),
                _act("cut", 37, 20, 29, 13, "A", "Curl to Rim", "紧贴卷切"),
                _act("cut", 37, 20, 44, 24, "B", "Flare 3", "外弹三分"),
                _act("cut", 39, 25, 32, 12, "D", "Attack Closeout", "突破补防"),
            ],
        },
        "options": [
            _opt("A", "If X2 trails → curl tight to the rim/floater", "若 X2 死追，紧贴掩护卷切直插篮下/抛投", {"rim_pressure": 1.2, "pace_versatility": 1.0, "efficiency_discipline": 0.6}, -0.1),
            _opt("B", "If X2 goes under → flare out behind the 3PT arc for catch-and-shoot", "若 X2 绕后，外弹至三分线外接球即投", {"three_pt_spacing": 1.6, "efficiency_discipline": 0.9}, -0.2),
            _opt("C", "If X2 & X4 switch → slip/seal the mismatch or re-screen", "若防守换防，立刻反跑要位错位或二次掩护", {"efficiency_discipline": 1.1, "rebounding_physicality": 0.9}, 0.2),
            _opt("D", "Catch and immediately attack the closeout downhill to create", "接球后直接攻击扑防脚步，突破分球制造机会", {"on_ball_creation": 0.9, "playmaking_vision": 1.0, "rim_pressure": 0.8}, -0.1),
        ],
    })

    # Q9: Half-Court Weak-Side Help Defense (Low-Man Rotation) (playbook_order)
    qs.append({
        "id": 9, "chapter": 1, "type": "playbook_order",
        "title_en": "Low-Man Help Rotation", "title_zh": "弱侧底角协防轮转",
        "prompt_en": "Your teammate X1 gets beat middle. You (X4) are the weak-side low-man guarding corner shooter O4. Rank your defensive checklist (1st → 4th):",
        "prompt_zh": "队友 X1 被一步过掉中路突破。你是弱侧低位协防人（X4），对位底角射手 O4。请按防守优先级排序：",
        "playbook": {
            "court": "half", "durationMs": 4000,
            "scenario_en": "Half-Court · Low-Man Help", "scenario_zh": "半场 · 弱侧底角协防",
            "players": [
                _p("O1", "off", [(0, 26, 30), (0.4, 28, 22), (0.8, 27, 13), (1, 26, 10)], False, "Driver", "突破手"),
                _p("O2", "off", [(0, 44, 19), (0.5, 44, 18), (1, 44, 17)], False, "Wing", "侧翼"),
                _p("O3", "off", [(0, 6, 22), (0.5, 6, 20), (1, 6, 19)], False, "Weak Wing", "弱侧翼"),
                _p("O4", "off", [(0, 4, 6), (0.5, 4, 6), (1, 4, 6)], False, "Corner Shooter", "底角射手"),
                _p("O5", "off", [(0, 34, 10), (0.5, 36, 9), (1, 36, 8)], False, "Dunker", "扣篮位"),
                _p("X1", "def", [(0, 25, 27), (0.45, 29, 23), (0.85, 30, 17), (1, 29, 15)], False, "Beat Guard", "被过掉"),
                _p("X2", "def", [(0, 39, 18), (0.5, 38, 17), (1, 38, 16)], False, "Wing Def", "侧翼防"),
                _p("X3", "def", [(0, 11, 19), (0.5, 11, 15), (1, 9, 12)], False, "Sink Def", "协防沉降"),
                _p("X4", "def", [(0, 9, 8), (0.45, 15, 8.5), (0.85, 21, 9), (1, 22, 9)], True, "Low-Man (YOU)", "弱侧协防"),
                _p("X5", "def", [(0, 31, 9), (0.5, 29, 8.5), (1, 28, 8)], False, "Big Help", "护框中锋"),
            ],
            "ball": _bkf([(0, 26, 30, "O1"), (0.4, 28, 22, "O1"), (0.8, 27, 13, "O1"), (1, 26, 10, "O1")]),
            "actions": [
                _act("drive", 22, 9, 26, 10, "A", "Meet at Rim", "迎面护框封盖"),
                _act("drive", 22, 9, 4, 6, "B", "Stunt & Recover", "假协防再扑底角"),
                _act("pass", 26, 10, 4, 6, "D", "Corner Kick Threat", "底角三分威胁"),
            ],
        },
        "options": [
            _opt("A", "Step across early to contest/block the driver at the rim", "果断横移护框，直接封盖或强干扰上篮", {"rim_protection": 1.6, "rebounding_physicality": 0.7}, 0.7),
            _opt("B", "Stunt hard to stall the driver, then sprint back to contest O4", "提前虚晃逼停突破手，再飞扑回底角干扰射手", {"perimeter_defense": 1.4, "pace_versatility": 1.0}, 0.0),
            _opt("C", "Draw a charge cleanly outside the restricted area", "提前站死合理冲撞区外，制造进攻犯规", {"efficiency_discipline": 1.2, "rebounding_physicality": 0.8}, 0.3),
            _opt("D", "Stay attached to corner shooter and trust the center at the rim", "死贴底角三分射手，信任中锋独立护框", {"perimeter_defense": 0.9, "efficiency_discipline": 0.6}, -0.3),
        ],
    })

    # Q10: Full-Court Defensive Rebound Grab-and-Go (playbook_order)
    qs.append({
        "id": 10, "chapter": 1, "type": "playbook_order",
        "title_en": "Defensive Rebound Grab-and-Go", "title_zh": "抢下后场篮板的第一选择",
        "prompt_en": "You secure a clean defensive rebound with all 9 other players transitioning. Rank what you look for first → last:",
        "prompt_zh": "你稳稳抓下后场篮板，场上其余9人正在攻防转换。请按你的第一反应顺序排序：",
        "playbook": {
            "court": "full", "durationMs": 4000,
            "scenario_en": "Full-Court · Rebound Transition", "scenario_zh": "全场 · 篮板后转换",
            "players": [
                _p("O1", "off", [(0, 18, 12), (0.45, 36, 10), (0.85, 58, 9), (1, 66, 9)], False, "Wing Leak", "快下前锋"),
                _p("O2", "off", [(0, 16, 40), (0.45, 30, 41), (0.85, 48, 41), (1, 56, 41)], False, "Left Wing", "左翼快下"),
                _p("O3", "off", [(0, 12, 20), (0.45, 22, 18), (0.85, 34, 18), (1, 42, 19)], False, "PG Outlet", "接应控卫"),
                _p("O4", "off", [(0, 11, 27), (0.4, 17, 26), (0.8, 30, 26), (1, 38, 26)], True, "Rebounder", "篮板手(你)"),
                _p("O5", "off", [(0, 9, 32), (0.5, 19, 33), (1, 31, 33)], False, "Trail Big", "跟进内线"),
                _p("X1", "def", [(0, 22, 16), (0.5, 40, 15), (1, 62, 13)], False, "Retreat Def", "退防"),
                _p("X2", "def", [(0, 22, 36), (0.5, 39, 36), (1, 58, 37)], False, "Retreat Def", "退防"),
                _p("X3", "def", [(0, 17, 25), (0.5, 30, 25), (1, 47, 25)], False, "Pressurizer", "延误"),
                _p("X4", "def", [(0, 26, 26), (0.5, 46, 26), (1, 68, 25)], False, "Back Def", "退守篮下"),
                _p("X5", "def", [(0, 14, 29), (0.5, 24, 29), (1, 39, 29)], False, "Crasher", "冲板退防"),
            ],
            "ball": _bkf([(0, 11, 27, "O4"), (0.4, 17, 26, "O4"), (0.8, 30, 26, "O4"), (1, 38, 26, "O4")]),
            "actions": [
                _act("pass", 17, 26, 66, 9, "A", "Baseball Outlet", "长传一传快下"),
                _act("drive", 17, 26, 48, 25, "B", "Push Yourself", "一条龙推进"),
                _act("pass", 17, 26, 22, 18, "C", "Safe Outlet", "稳交控卫"),
            ],
        },
        "options": [
            _opt("A", "Immediate baseball/hit-ahead outlet pass to the sprinting wing", "第一时间送出跨越半场的长传，找快下队友", {"playmaking_vision": 1.4, "pace_versatility": 1.1, "rebounding_physicality": 0.6}, 0.5),
            _opt("B", "Push the ball up the middle myself to collapse the defense", "自己持球一条龙推进，直接撕裂未落位防线", {"on_ball_creation": 1.1, "pace_versatility": 1.4, "rim_pressure": 0.8}, 0.0),
            _opt("C", "Secure the ball and hand it right to the primary guard", "稳稳护球，立刻交给球队主控组织", {"efficiency_discipline": 1.3, "rebounding_physicality": 0.7}, 0.6),
            _opt("D", "Trail behind the play to walk into a wide-open drag screen/trailer 3", "慢步拖车跟进，寻找空位追身三分或掩护机会", {"three_pt_spacing": 1.1, "efficiency_discipline": 0.7}, 0.4),
        ],
    })

    # Q11: Half-Court Attacking a 2-3 Zone (playbook_order)
    qs.append({
        "id": 11, "chapter": 1, "type": "playbook_order",
        "title_en": "Attacking a 2-3 Zone", "title_zh": "破解 2-3 联防阵型",
        "prompt_en": "Defense packs the paint in a tight 2-3 zone. Rank your preferred order to crack it (1st → 4th):",
        "prompt_zh": "对手收缩成严密的 2-3 联防保护禁区。请按你破解联防的优先级排序：",
        "playbook": {
            "court": "half", "durationMs": 4200,
            "scenario_en": "Half-Court · vs. 2-3 Zone", "scenario_zh": "半场 · 破 2-3 联防",
            "players": [
                _p("O1", "off", [(0, 25, 31), (0.5, 29, 30), (1, 32, 28)], True, "Ball Handler", "弧顶持球"),
                _p("O2", "off", [(0, 42, 23), (0.5, 43, 21), (1, 44, 19)], False, "Right Wing", "右翼"),
                _p("O3", "off", [(0, 7, 23), (0.5, 6, 21), (1, 6, 19)], False, "Left Wing", "左翼"),
                _p("O4", "off", [(0, 15, 10), (0.5, 23, 15), (1, 25, 17)], False, "High-Post Flash", "肘区罚球线"),
                _p("O5", "off", [(0, 35, 8), (0.5, 34, 7), (1, 32, 7)], False, "Short Corner", "短角"),
                _p("X1", "def", [(0, 19, 22), (0.5, 20, 22), (1, 21, 22)], False, "Zone Top", "联防上线"),
                _p("X2", "def", [(0, 31, 22), (0.5, 33, 21), (1, 34, 21)], False, "Zone Top", "联防上线"),
                _p("X3", "def", [(0, 12, 12), (0.5, 11, 13), (1, 11, 13)], False, "Zone Low", "底线左"),
                _p("X4", "def", [(0, 38, 12), (0.5, 39, 12), (1, 39, 12)], False, "Zone Low", "底线右"),
                _p("X5", "def", [(0, 25, 10), (0.5, 25, 11), (1, 25, 11)], False, "Zone Anchor", "禁区中轴"),
            ],
            "ball": _bkf([(0, 25, 31, "O1"), (0.5, 29, 30, "O1"), (0.85, 25, 17, "O4"), (1, 25, 17, "O4")]),
            "actions": [
                _act("pass", 29, 30, 25, 17, "A", "Hit High Post", "吊罚球线破局"),
                _act("drive", 25, 31, 25, 21, "C", "Split Seam", "突穿两人缝隙"),
                _act("pass", 25, 17, 32, 7, "D", "High-Low Dive", "高低位连线"),
            ],
        },
        "options": [
            _opt("A", "Flash the ball into the high-post / free-throw gap to distribute", "迅速把球送进罚球线心脏地带，由中枢发牌", {"playmaking_vision": 1.4, "efficiency_discipline": 1.2}, 0.1),
            _opt("B", "Shoot over the top from deep 3PT range to force them out", "在外线用精准超远三分直接投穿联防", {"three_pt_spacing": 1.6, "scoring_gravity": 0.8}, -0.3),
            _opt("C", "Split the top two defenders off the dribble to collapse the middle", "持球强突上线两人的结合部，强行压缩阵型", {"on_ball_creation": 1.2, "rim_pressure": 1.1}, -0.4),
            _opt("D", "Run baseline short-corner dives & crash the offensive glass", "利用短角空切和高强度冲抢前场篮板撕开缺口", {"rebounding_physicality": 1.4, "rim_pressure": 0.8}, 0.6),
        ],
    })

    # Q12: Half-Court Late Clock (6s Left, 5-Out Spacing) (playbook_order)
    qs.append({
        "id": 12, "chapter": 1, "type": "playbook_order",
        "title_en": "Clutch Possession (6s Left)", "title_zh": "关键球 6秒 5-Out 阵型",
        "prompt_en": "Tied game, 6 seconds left, all 4 teammates space the arc. Rank your go-to closing order (1st → 4th):",
        "prompt_zh": "平分剩6秒，4名队友全部拉开站三分线外。请按你的关键球处理顺序排序：",
        "playbook": {
            "court": "half", "durationMs": 4200,
            "scenario_en": "Half-Court · Late Clock · 5-Out", "scenario_zh": "半场 · 关键球 5-Out",
            "players": [
                _p("O1", "off", [(0, 25, 32), (0.4, 24, 27), (0.8, 25, 19), (1, 25, 17)], True, "Closer (YOU)", "关键球执行者"),
                _p("O2", "off", [(0, 44, 23), (0.5, 44, 23), (1, 44, 22)], False, "Spacer", "拉开射手"),
                _p("O3", "off", [(0, 6, 23), (0.5, 6, 23), (1, 6, 22)], False, "Spacer", "拉开射手"),
                _p("O4", "off", [(0, 4, 6), (0.5, 4, 6), (1, 4, 6)], False, "Corner", "底角"),
                _p("O5", "off", [(0, 46, 6), (0.5, 46, 6), (1, 46, 6)], False, "Corner", "底角"),
                _p("X1", "def", [(0, 25, 28), (0.4, 24.5, 24), (0.8, 25, 16), (1, 25, 14)], False, "Stopper", "单防尖兵"),
                _p("X2", "def", [(0, 39, 21), (0.5, 38, 20), (1, 35, 18)], False, "Gap Help", "协防"),
                _p("X3", "def", [(0, 11, 21), (0.5, 12, 20), (1, 15, 18)], False, "Gap Help", "协防"),
                _p("X4", "def", [(0, 9, 8), (0.5, 11, 8), (1, 14, 9)], False, "Low Help", "低位协防"),
                _p("X5", "def", [(0, 41, 8), (0.5, 39, 8), (1, 36, 9)], False, "Low Help", "低位协防"),
            ],
            "ball": _bkf([(0, 25, 32, "O1"), (0.4, 24, 27, "O1"), (0.8, 25, 19, "O1"), (1, 25, 17, "O1")]),
            "actions": [
                _act("drive", 25, 27, 25, 10, "B", "Attack Rim", "强突造杀伤"),
                _act("pass", 25, 19, 4, 6, "D", "Extra Corner", "突分底角"),
                _act("pass", 25, 19, 46, 6, "D", "Extra Corner", "突分底角"),
            ],
        },
        "options": [
            _opt("A", "Call for a switch screen to hunt the weakest defender in ISO", "叫掩护点名最弱的防守人，拉开单打解决战斗", {"on_ball_creation": 1.4, "scoring_gravity": 1.3}, -0.3),
            _opt("B", "Drive hard downhill to finish at the rim or draw a foul", "坚决加速强突篮下，终结得分或制造犯规罚球", {"rim_pressure": 1.5, "scoring_gravity": 0.9}, 0.0),
            _opt("C", "Create space for my signature step-back / pull-up jumper", "通过节奏变化创造空间，干拔/后撤步终结比赛", {"three_pt_spacing": 1.1, "on_ball_creation": 1.3, "scoring_gravity": 1.1}, -0.4),
            _opt("D", "Draw two defenders on a drive and kick to the open corner shooter", "突破吸引夹击后冷静分球给底角大空位队友", {"playmaking_vision": 1.5, "efficiency_discipline": 1.2}, -0.2),
        ],
    })

    # === Part A-2: Playbook Live Reaction Choice (Q13-Q24) ===

    # Q13: Spain Pick-and-Roll
    qs.append({
        "id": 13, "chapter": 1, "type": "playbook_choice",
        "title_en": "Spain Pick-and-Roll Reaction", "title_zh": "西班牙挡拆（背掩护）反应",
        "prompt_en": "You (O2) set the back-screen on drop big X5 as O1 drives and O5 rolls. The defense panics and switches both bigs into the paint. Your instinct?",
        "prompt_zh": "你（O2）为顺下的 O5 给沉退内线 X5 做背掩护，对手慌乱中双双缩进禁区。你的第一反应是？",
        "playbook": {
            "court": "half", "durationMs": 4200,
            "scenario_en": "Half-Court · Spain P&R", "scenario_zh": "半场 · 西班牙挡拆",
            "players": [
                _p("O1", "off", [(0, 25, 31), (0.4, 21, 25), (0.85, 22, 17), (1, 23, 15)], False, "Ball Handler", "持球人"),
                _p("O2", "off", [(0, 28, 12), (0.4, 25, 13.5), (0.8, 25, 24), (1, 25, 28)], True, "Back-Screener", "背掩护人(你)"),
                _p("O3", "off", [(0, 6, 22), (0.5, 5, 20), (1, 5, 18)], False, "Wing", "翼侧"),
                _p("O4", "off", [(0, 44, 7), (0.5, 45, 7), (1, 45, 7)], False, "Corner", "底角"),
                _p("O5", "off", [(0, 22, 24), (0.4, 23, 21), (0.85, 25, 10), (1, 26, 8)], False, "Roller", "顺下"),
                _p("X1", "def", [(0, 25, 28), (0.45, 22.5, 23), (0.85, 23, 19), (1, 23.5, 17)], False, "Ball Def", "追防"),
                _p("X2", "def", [(0, 28, 10), (0.45, 27, 11.5), (0.85, 26.5, 12), (1, 26, 12)], False, "Back-Scr Def", "被掩护"),
                _p("X3", "def", [(0, 11, 20), (0.5, 12, 18), (1, 13, 16)], False, "Weak Def", "弱侧防"),
                _p("X4", "def", [(0, 39, 9), (0.5, 36, 9), (1, 33, 9)], False, "Help", "协防"),
                _p("X5", "def", [(0, 24, 16), (0.45, 24, 13), (0.85, 24.5, 9.5), (1, 25, 8.5)], False, "Big Def", "护框"),
            ],
            "ball": _bkf([(0, 25, 31, "O1"), (0.4, 21, 25, "O1"), (0.85, 22, 17, "O1"), (1, 23, 15, "O1")]),
            "actions": [
                _act("screen", 23.5, 13.5, 26.5, 13.5),
                _act("cut", 25, 13.5, 25, 28, "A", "Pop for 3", "外弹弧顶三分"),
                _act("cut", 25, 13.5, 29, 7, "B", "Slip Rim", "偷溜篮下"),
            ],
        },
        "options": [
            _opt("A", "Pop straight out to the top of the arc for a wide-open 3", "立刻外弹回弧顶三分线外接球空位出手", {"three_pt_spacing": 1.6, "efficiency_discipline": 0.9}, -0.2),
            _opt("B", "Slip early to the rim for a quick dump-off layup", "提前拆开顺下溜向篮下接球轻松上篮", {"rim_pressure": 1.3, "pace_versatility": 0.8}, 0.2),
            _opt("C", "Catch at top, attack the late closeout, and drive to kick out", "外弹接球后顺势突破扑防，再次突分创造机会", {"on_ball_creation": 0.9, "playmaking_vision": 1.1}, -0.1),
            _opt("D", "Hold my screen longer to seal defenders & crash the glass", "把掩护卡得更死封住防守，准备冲抢进攻篮板", {"rebounding_physicality": 1.5, "efficiency_discipline": 0.6}, 0.5),
        ],
    })

    # Q14: Dribble Hand-Off (DHO) on the Wing
    qs.append({
        "id": 14, "chapter": 1, "type": "playbook_choice",
        "title_en": "Wing DHO — Defender Goes Under", "title_zh": "侧翼手递手（防守绕后）",
        "prompt_en": "Your big hands you (O2) the ball on the wing and X2 shoots UNDER the handoff. Your immediate instinct?",
        "prompt_zh": "内线队友在侧翼与你（O2）手递手，X2 选择从掩护下方绕过。你的本能反应是？",
        "playbook": {
            "court": "half", "durationMs": 3900,
            "scenario_en": "Half-Court · Wing DHO", "scenario_zh": "半场 · 侧翼手递手",
            "players": [
                _p("O1", "off", [(0, 12, 27), (0.5, 11, 25), (1, 10, 24)], False, "Weak Guard", "弱侧后卫"),
                _p("O2", "off", [(0, 44, 14), (0.45, 38, 21), (0.85, 34, 24), (1, 33, 25)], True, "DHO Receiver", "接球手(你)"),
                _p("O3", "off", [(0, 5, 7), (0.5, 5, 7), (1, 5, 7)], False, "Corner", "底角"),
                _p("O4", "off", [(0, 22, 10), (0.5, 22, 10), (1, 22, 10)], False, "Dunker", "底线"),
                _p("O5", "off", [(0, 31, 22), (0.45, 35, 22), (0.85, 36, 17), (1, 34, 12)], False, "DHO Big", "手递手内线"),
                _p("X1", "def", [(0, 14, 24), (0.5, 13, 22), (1, 13, 21)], False, "Guard Def", "防守"),
                _p("X2", "def", [(0, 41, 13), (0.45, 37, 17), (0.85, 32, 19), (1, 31, 19)], False, "Under Def", "绕后防守"),
                _p("X3", "def", [(0, 10, 9), (0.5, 10, 9), (1, 11, 9)], False, "Corner Def", "底角防"),
                _p("X4", "def", [(0, 24, 9), (0.5, 24, 9), (1, 24, 9)], False, "Low Help", "协防"),
                _p("X5", "def", [(0, 31, 18), (0.45, 33, 18), (0.85, 33, 14), (1, 32, 11)], False, "Big Def", "内线防"),
            ],
            "ball": _bkf([(0, 31, 22, "O5"), (0.45, 35, 22, "O2"), (0.85, 34, 24, "O2"), (1, 33, 25, "O2")]),
            "actions": [
                _act("screen", 34, 21.5, 36.5, 21.5),
                _act("drive", 33, 25, 39, 17, "B", "Re-Screen", "反跑突破"),
                _act("pass", 33, 25, 34, 12, "C", "Feed Roll", "回传顺下"),
            ],
        },
        "options": [
            _opt("A", "Stop on a dime and rise straight into a pull-up 3", "毫不犹豫急停拔起，直接颜射三分惩罚绕后", {"three_pt_spacing": 1.6, "scoring_gravity": 1.0, "on_ball_creation": 0.7}, -0.3),
            _opt("B", "Re-screen / reject back the other way and attack the paint", "立刻反跑回另一侧，借二次掩护强突篮下", {"rim_pressure": 1.3, "on_ball_creation": 0.9}, -0.2),
            _opt("C", "Keep the dribble alive, draw the big's help, and hit the roller", "保持运球吸引内线协防，再分球给顺下大个", {"playmaking_vision": 1.4, "efficiency_discipline": 0.8}, -0.3),
            _opt("D", "Fake the drive and immediately swing weak-side to keep flow", "假突后迅速球转弱侧，保持球队进攻流畅", {"efficiency_discipline": 1.2, "pace_versatility": 0.8}, -0.1),
        ],
    })

    # Q15: Horns Set (Right Elbow Hub)
    qs.append({
        "id": 15, "chapter": 1, "type": "playbook_choice",
        "title_en": "Horns Set — Elbow Touch", "title_zh": "牛角阵型（肘区发牌）",
        "prompt_en": "You (O5) catch at the right elbow in Horns; two shooters sit in the corners as O1 cuts off the opposite elbow. How do you play it?",
        "prompt_zh": "牛角阵型中你（O5）在右侧肘区接球，队友从另一侧肘区空切。你会如何处理这回合？",
        "playbook": {
            "court": "half", "durationMs": 4200,
            "scenario_en": "Half-Court · Horns Elbow", "scenario_zh": "半场 · 牛角阵型",
            "players": [
                _p("O1", "off", [(0, 25, 31), (0.45, 21, 24), (0.85, 23, 13), (1, 24, 9)], False, "Cutter", "空切手"),
                _p("O2", "off", [(0, 45, 6), (0.5, 45, 6), (1, 45, 6)], False, "Corner", "右底角"),
                _p("O3", "off", [(0, 5, 6), (0.5, 5, 6), (1, 5, 6)], False, "Corner", "左底角"),
                _p("O4", "off", [(0, 17, 19), (0.5, 17, 19), (1, 18, 20)], False, "Left Elbow", "左肘区"),
                _p("O5", "off", [(0, 33, 19), (0.5, 33, 19), (1, 32, 18)], True, "Elbow Hub (YOU)", "肘区中枢(你)"),
                _p("X1", "def", [(0, 25, 27), (0.45, 23, 22), (0.85, 25, 14), (1, 25, 11)], False, "Cut Def", "追防"),
                _p("X2", "def", [(0, 41, 7), (0.5, 41, 7), (1, 41, 7)], False, "Corner Def", "底角防"),
                _p("X3", "def", [(0, 9, 7), (0.5, 9, 7), (1, 9, 7)], False, "Corner Def", "底角防"),
                _p("X4", "def", [(0, 18, 16), (0.5, 18, 16), (1, 19, 16)], False, "Elbow Def", "肘区防"),
                _p("X5", "def", [(0, 31, 15), (0.5, 31, 15), (1, 31, 14)], False, "Your Def", "对位防守"),
            ],
            "ball": _bkf([(0, 25, 31, "O1"), (0.35, 33, 19, "O5"), (1, 32, 18, "O5")]),
            "actions": [
                _act("pass", 33, 19, 24, 9, "A", "Backdoor Bounce", "击地传空切"),
                _act("drive", 32, 18, 26, 10, "B", "Face-Up Drive", "面筐突破"),
                _act("pass", 33, 19, 45, 6, "C", "Pitch/Handoff", "手递手转移"),
            ],
        },
        "options": [
            _opt("A", "Direct traffic as a hub — hit the backdoor cutter with a bounce pass", "化身进攻轴心，精准击地妙传反跑空切队友", {"playmaking_vision": 1.6, "efficiency_discipline": 1.0}, 0.4),
            _opt("B", "Face up, jab-step, and score from the elbow midrange or drive middle", "面筐三威胁试探步，直接肘区跳投或突破中路", {"scoring_gravity": 1.3, "on_ball_creation": 1.1}, 0.4),
            _opt("C", "Flow into a quick pitch-and-re-screen handoff to free a shooter", "迅速发动手递手并二次掩护给外线射手创造空位", {"efficiency_discipline": 1.2, "three_pt_spacing": 0.6}, 0.5),
            _opt("D", "Seal and bully my defender straight down into the low post", "靠身体力量背身凿进低位，直接禁区强吃", {"rebounding_physicality": 1.5, "rim_pressure": 1.1}, 0.8),
        ],
    })

    # Q16: Full-Court Breaking a 1-2-1-1 Press
    qs.append({
        "id": 16, "chapter": 1, "type": "playbook_choice",
        "title_en": "Breaking a Full-Court Press", "title_zh": "破全场 1-2-1-1 紧逼",
        "prompt_en": "Opponents trap the inbound receiver near the sideline. Where do you want to be and what is your role?",
        "prompt_zh": "对手在边线夹击接球人发起全场紧逼。你最希望处于哪个位置并扮演什么角色？",
        "playbook": {
            "court": "full", "durationMs": 4000,
            "scenario_en": "Full-Court · Press Break", "scenario_zh": "全场 · 破紧逼",
            "players": [
                _p("O1", "off", [(0, 14, 12), (0.5, 16, 10), (1, 16, 10)], False, "Trapped Ball", "被夹击"),
                _p("O2", "off", [(0, 32, 25), (0.5, 42, 25), (1, 47, 25)], True, "Middle Flash", "中路策应(你)"),
                _p("O3", "off", [(0, 48, 40), (0.5, 62, 41), (1, 74, 41)], False, "Deep Runner", "长传快下"),
                _p("O4", "off", [(0, 6, 25), (0.5, 12, 24), (1, 18, 22)], False, "Inbounder", "发球人"),
                _p("O5", "off", [(0, 30, 40), (0.5, 44, 37), (1, 52, 34)], False, "Relief", "接应"),
                _p("X1", "def", [(0, 18, 12), (0.5, 18, 11), (1, 18, 11)], False, "Trap 1", "夹击1"),
                _p("X2", "def", [(0, 15, 18), (0.5, 17, 13), (1, 17, 13)], False, "Trap 2", "夹击2"),
                _p("X3", "def", [(0, 38, 18), (0.5, 44, 19), (1, 48, 19)], False, "Interceptor", "拦截"),
                _p("X4", "def", [(0, 46, 33), (0.5, 53, 33), (1, 58, 33)], False, "Mid Def", "中线防"),
                _p("X5", "def", [(0, 70, 25), (0.5, 76, 25), (1, 80, 25)], False, "Back Safety", "最后防线"),
            ],
            "ball": _bkf([(0, 14, 12, "O1"), (0.5, 16, 10, "O1"), (0.85, 44, 25, "O2"), (1, 47, 25, "O2")]),
            "actions": [
                _act("pass", 16, 10, 47, 25, "A", "Flash Middle", "中路破局"),
                _act("pass", 47, 25, 74, 41, "C", "Long Ahead", "长传打身后"),
            ],
        },
        "options": [
            _opt("A", "Flash into the middle of the floor to catch, pivot, and rifle ahead", "要位中路接球转身，直接一脚油门撕开紧逼", {"playmaking_vision": 1.4, "efficiency_discipline": 1.2, "pace_versatility": 0.6}, 0.2),
            _opt("B", "Bringing the ball up myself — splitting or dribbling right through pressure", "由我亲自持球过半场，用运球和变向强行破紧逼", {"on_ball_creation": 1.5, "pace_versatility": 0.8}, -0.7),
            _opt("C", "Sprinting deep down the sideline to punish them with an easy layup/3", "高速直插对方身后，随时准备接长传上篮或三分", {"pace_versatility": 1.4, "three_pt_spacing": 0.7}, -0.2),
            _opt("D", "Setting solid screens to free the ball-handler and trailing safely", "扎扎实实做掩护解放后卫，稳妥压后场护航", {"rebounding_physicality": 1.1, "efficiency_discipline": 1.0}, 0.6),
        ],
    })

    # Q17: Defending High P&R as On-Ball Guard (X1)
    qs.append({
        "id": 17, "chapter": 1, "type": "playbook_choice",
        "title_en": "Defending P&R — On-Ball Role", "title_zh": "挡拆防守（外线单防人）",
        "prompt_en": "A lethal scorer uses a top screen against you (X1). How do you prefer to defend this action?",
        "prompt_zh": "对方顶级得分手在高位借掩护攻击你（X1）。你最擅长且喜欢的防守方式是？",
        "playbook": {
            "court": "half", "durationMs": 4000,
            "scenario_en": "Half-Court · On-Ball P&R Def", "scenario_zh": "半场 · 挡拆外线防守",
            "players": [
                _p("O1", "off", [(0, 26, 32), (0.45, 22, 27), (0.85, 23, 21), (1, 24, 19)], False, "Star Scorer", "对方核心"),
                _p("O2", "off", [(0, 42, 23), (0.5, 43, 22), (1, 43, 21)], False, "Wing", "翼侧"),
                _p("O3", "off", [(0, 7, 23), (0.5, 6, 22), (1, 6, 20)], False, "Wing", "弱侧翼"),
                _p("O4", "off", [(0, 5, 7), (0.5, 5, 7), (1, 5, 7)], False, "Corner", "底角"),
                _p("O5", "off", [(0, 21, 26), (0.45, 22, 25), (0.85, 24, 15), (1, 25, 11)], False, "Roller", "顺下"),
                _p("X1", "def", [(0, 26, 29), (0.45, 23.5, 25.5), (0.85, 24, 21.5), (1, 24.5, 19.5)], True, "On-Ball (YOU)", "持球防守(你)"),
                _p("X2", "def", [(0, 38, 21), (0.5, 38, 20), (1, 38, 19)], False, "Wing Def", "侧翼防"),
                _p("X3", "def", [(0, 12, 21), (0.5, 13, 19), (1, 13, 18)], False, "Help", "协防"),
                _p("X4", "def", [(0, 11, 9), (0.5, 15, 9), (1, 16, 9)], False, "Low Help", "协防"),
                _p("X5", "def", [(0, 23, 19), (0.45, 23, 15), (0.85, 24, 11), (1, 25, 9.5)], False, "Big Def", "护框"),
            ],
            "ball": _bkf([(0, 26, 32, "O1"), (0.45, 22, 27, "O1"), (0.85, 23, 21, "O1"), (1, 24, 19, "O1")]),
            "actions": [
                _act("screen", 20, 25.5, 23.5, 25.5),
                _act("drive", 23.5, 25.5, 24, 19.5, "A", "Fight Over", "死缠挤过掩护"),
                _act("drive", 23.5, 25.5, 25, 11, "B", "Switch Big", "换防大个"),
            ],
        },
        "options": [
            _opt("A", "Fight violently over the top and stay glued to their hip — no easy 3s", "强硬挤过掩护死贴对方腰部，绝不给轻松三分", {"perimeter_defense": 1.6, "pace_versatility": 0.7}, -0.4),
            _opt("B", "Switch smoothly onto the big man and battle them down low", "干脆利落换防对方大个，用下盘和对抗顶住低位", {"rebounding_physicality": 1.1, "pace_versatility": 1.1, "perimeter_defense": 0.6}, 0.2),
            _opt("C", "Blitz/show hard to force the ball out of their hands & hunt a turnover", "激进夹击逼迫对方停球，主动制造抢断失误", {"perimeter_defense": 1.5, "efficiency_discipline": -0.3}, -0.3),
            _opt("D", "Funnel them into my shot-blocker in the paint and recover to contest", "利用脚步把对方往禁区护框手那边赶，再回头干扰", {"efficiency_discipline": 1.2, "perimeter_defense": 0.8}, -0.2),
        ],
    })

    # Q18: Defending High P&R as Big (X5)
    qs.append({
        "id": 18, "chapter": 1, "type": "playbook_choice",
        "title_en": "Defending P&R — Big Man Coverage", "title_zh": "挡拆防守（内线掩护防）",
        "prompt_en": "The guard turns the corner toward your paint while the roller dives. As X5, what is your signature coverage?",
        "prompt_zh": "对手后卫绕过掩护冲向禁区，内线同时顺下。作为 X5，你最拿手的防守策略是？",
        "playbook": {
            "court": "half", "durationMs": 4000,
            "scenario_en": "Half-Court · Big P&R Coverage", "scenario_zh": "半场 · 内线挡拆覆盖",
            "players": [
                _p("O1", "off", [(0, 25, 31), (0.45, 22, 26), (0.85, 23, 19), (1, 24, 16)], False, "Handler", "持球手"),
                _p("O2", "off", [(0, 42, 22), (0.5, 43, 21), (1, 43, 19)], False, "Wing", "翼侧"),
                _p("O3", "off", [(0, 7, 22), (0.5, 6, 21), (1, 6, 19)], False, "Wing", "翼侧"),
                _p("O4", "off", [(0, 5, 7), (0.5, 5, 7), (1, 5, 7)], False, "Corner", "底角"),
                _p("O5", "off", [(0, 21, 25), (0.45, 22, 23), (0.85, 24, 13), (1, 25, 9)], False, "Roller", "顺下"),
                _p("X1", "def", [(0, 25, 28), (0.45, 23, 24), (0.85, 23, 21), (1, 24, 18)], False, "Guard Def", "追防"),
                _p("X2", "def", [(0, 38, 20), (0.5, 38, 19), (1, 38, 18)], False, "Wing Def", "侧翼防"),
                _p("X3", "def", [(0, 12, 20), (0.5, 13, 18), (1, 13, 17)], False, "Help", "协防"),
                _p("X4", "def", [(0, 10, 9), (0.5, 14, 9), (1, 16, 9)], False, "Tag", "补防"),
                _p("X5", "def", [(0, 23, 18), (0.45, 23, 15), (0.85, 24.5, 11), (1, 25, 9)], True, "Big (YOU)", "内线防守(你)"),
            ],
            "ball": _bkf([(0, 25, 31, "O1"), (0.45, 22, 26, "O1"), (0.85, 23, 19, "O1"), (1, 24, 16, "O1")]),
            "actions": [
                _act("screen", 20, 25, 23, 25),
                _act("zone", 25, 9, 25, 9, "A", "Drop Wall", "沉退护框"),
                _act("drive", 23, 18, 22, 25, "C", "Hard Hedge", "强延误"),
            ],
        },
        "options": [
            _opt("A", "Drop patiently, wall off the rim with verticality, and erase shots", "沉退卡住禁区，垂直起跳墙式护框封盖一切", {"rim_protection": 1.6, "rebounding_physicality": 0.9}, 0.8),
            _opt("B", "Switch onto the guard confidently and move my feet on the perimeter", "自信换防外线小后卫，靠横移脚步正面锁死", {"perimeter_defense": 1.3, "pace_versatility": 1.1}, 0.4),
            _opt("C", "Hedge hard above the arc to disrupt rhythm, then sprint back", "强硬延误到三分线外打乱节奏，再迅速回位顺下", {"pace_versatility": 1.2, "perimeter_defense": 0.8}, 0.5),
            _opt("D", "Play cat-and-mouse in the middle, baiting the lob/pocket for a steal", "在中路来回周旋，诱捕击地传球或空接完成断球", {"rim_protection": 1.0, "perimeter_defense": 1.0, "playmaking_vision": 0.6}, 0.6),
        ],
    })

    # Q19: Closeout Against Lethal Corner Shooter
    qs.append({
        "id": 19, "chapter": 1, "type": "playbook_choice",
        "title_en": "Corner Closeout Technique", "title_zh": "扑防底角神射手",
        "prompt_en": "A skip pass flies to your man (O4) in the corner as you (X4) recover from paint help. How do you close out?",
        "prompt_zh": "长传飞向底角射手（O4），你（X4）正从禁区协防位置紧急扑防。你会怎么处理？",
        "playbook": {
            "court": "half", "durationMs": 3600,
            "scenario_en": "Half-Court · Corner Closeout", "scenario_zh": "半场 · 底角扑防",
            "players": [
                _p("O1", "off", [(0, 26, 22), (0.5, 25, 21), (1, 25, 21)], False, "Driver", "突破分球"),
                _p("O2", "off", [(0, 44, 21), (0.5, 44, 20), (1, 44, 19)], False, "Wing", "翼侧"),
                _p("O3", "off", [(0, 7, 23), (0.5, 7, 21), (1, 7, 20)], False, "Wing", "翼侧"),
                _p("O4", "off", [(0, 4, 6), (0.5, 4, 6), (1, 4, 6)], False, "Corner Shooter", "底角射手"),
                _p("O5", "off", [(0, 31, 10), (0.5, 30, 9), (1, 29, 9)], False, "Big", "内线"),
                _p("X1", "def", [(0, 24, 19), (0.5, 24, 18), (1, 24, 18)], False, "On-Ball", "贴防"),
                _p("X2", "def", [(0, 39, 19), (0.5, 39, 18), (1, 39, 18)], False, "Wing Def", "侧翼防"),
                _p("X3", "def", [(0, 12, 18), (0.5, 12, 17), (1, 12, 16)], False, "Wing Def", "侧翼防"),
                _p("X4", "def", [(0, 17, 9.5), (0.5, 11, 8), (0.85, 7, 7), (1, 6.5, 7)], True, "Closeout (YOU)", "扑防人(你)"),
                _p("X5", "def", [(0, 27, 9), (0.5, 26, 8.5), (1, 26, 8)], False, "Rim Help", "护框"),
            ],
            "ball": _bkf([(0, 26, 22, "O1"), (0.35, 15, 14, "pass"), (0.75, 4, 6, "O4"), (1, 4, 6, "O4")]),
            "actions": [
                _act("pass", 26, 22, 4, 6, "D", "Skip Pass", "横跨长传"),
                _act("drive", 17, 9.5, 6.5, 7, "A", "High-Hand Chop", "碎步高举扑防"),
            ],
        },
        "options": [
            _opt("A", "High-hand sprint-and-chop to take away the 3 first, ready to slide", "全速扑出+碎步降重心高举干扰，优先掐死三分且防突破", {"perimeter_defense": 1.4, "efficiency_discipline": 1.2}, 0.0),
            _opt("B", "Fly out hard to contest/block the jumper even if I risk a blow-by", "拼命起跳飞扑干扰/盖帽，宁可冒被一步过的风险", {"rim_protection": 0.9, "pace_versatility": 1.0, "efficiency_discipline": -0.3}, 0.2),
            _opt("C", "Controlled closeout with a half-step cushion so I never get beat", "控制节奏留半步缓冲，绝不失位被轻松突进禁区", {"efficiency_discipline": 1.3, "perimeter_defense": 0.5}, 0.1),
            _opt("D", "Anticipate the skip pass earlier and jump the lane for a steal", "提前预判传球路线，半路杀出抢断快攻", {"perimeter_defense": 1.5, "pace_versatility": 0.8}, -0.3),
        ],
    })

    # Q20: Full-Court Quick Inbound Tempo
    qs.append({
        "id": 20, "chapter": 1, "type": "playbook_choice",
        "title_en": "Quick Inbound Transition Tempo", "title_zh": "对手得分后的推进节奏",
        "prompt_en": "The opponent just made a basket. How do you want to attack the next 4 seconds?",
        "prompt_zh": "对手刚刚打进一球。你最希望球队在接下来的4秒钟里如何发动进攻？",
        "playbook": {
            "court": "full", "durationMs": 4000,
            "scenario_en": "Full-Court · Make-It Tempo", "scenario_zh": "全场 · 进球后提速",
            "players": [
                _p("O1", "off", [(0, 12, 25), (0.4, 28, 25), (0.8, 52, 25), (1, 64, 25)], True, "Ball Pusher", "快推核心(你)"),
                _p("O2", "off", [(0, 20, 10), (0.4, 42, 8), (0.8, 68, 7), (1, 80, 7)], False, "Corner Sprint", "冲刺底角"),
                _p("O3", "off", [(0, 20, 40), (0.4, 42, 42), (0.8, 68, 43), (1, 80, 43)], False, "Rim Sprint", "快下前锋"),
                _p("O4", "off", [(0, 6, 25), (0.4, 16, 25), (0.8, 34, 25), (1, 44, 25)], False, "Inbounder", "发球人"),
                _p("O5", "off", [(0, 28, 25), (0.4, 48, 25), (0.8, 70, 25), (1, 78, 25)], False, "Rim Runner", "中路快下"),
                _p("X1", "def", [(0, 28, 17), (0.5, 48, 19), (1, 68, 20)], False, "Retreat", "退防"),
                _p("X2", "def", [(0, 32, 34), (0.5, 52, 34), (1, 70, 33)], False, "Retreat", "退防"),
                _p("X3", "def", [(0, 40, 11), (0.5, 58, 11), (1, 75, 11)], False, "Back", "退守"),
                _p("X4", "def", [(0, 42, 38), (0.5, 60, 38), (1, 76, 38)], False, "Back", "退守"),
                _p("X5", "def", [(0, 48, 25), (0.5, 66, 25), (1, 82, 25)], False, "Back Big", "护框退守"),
            ],
            "ball": _bkf([(0, 6, 25, "O4"), (0.2, 16, 25, "O1"), (0.8, 52, 25, "O1"), (1, 64, 25, "O1")]),
            "actions": [
                _act("drive", 64, 25, 83, 25, "A", "Early Rim", "提速直插篮下"),
                _act("pass", 64, 25, 80, 7, "B", "Early Corner 3", "追身底角三分"),
            ],
        },
        "options": [
            _opt("A", "Sprint the floor immediately before defense sets — early rim pressure", "趁对手未落位全速冲刺，直接杀进禁区施压", {"pace_versatility": 1.5, "rim_pressure": 1.2}, 0.0),
            _opt("B", "Sprint straight to the corner/wing 3PT line for an early transition three", "直冲两侧底角/侧翼三分线，抓追身三分机会", {"three_pt_spacing": 1.5, "pace_versatility": 1.0}, -0.2),
            _opt("C", "Grab the inbound and push with eyes up for a hit-ahead pass", "接发球抬头推进，寻找最先跑出空位的队友长传", {"playmaking_vision": 1.4, "pace_versatility": 1.1}, -0.5),
            _opt("D", "Walk it up calmly to get into a disciplined half-court set", "稳健慢推过半场，耐心落位打高质量阵地战术", {"efficiency_discipline": 1.3, "on_ball_creation": 0.6, "pace_versatility": -0.7}, 0.0),
        ],
    })

    # Q21: Strong-Side Corner Reaction on Baseline Drive
    qs.append({
        "id": 21, "chapter": 1, "type": "playbook_choice",
        "title_en": "Corner Spacing on Baseline Drive", "title_zh": "队友突破底线时的底角反应",
        "prompt_en": "Your teammate (O1) drives baseline toward your corner (O4). Your defender (X4) turns their head to help. Your instinct?",
        "prompt_zh": "队友（O1）沿底线向你所在的底角（O4）突破，你的防守人 X4 转头协防。你的第一反应是？",
        "playbook": {
            "court": "half", "durationMs": 3900,
            "scenario_en": "Half-Court · Baseline Drive Help", "scenario_zh": "半场 · 底线突破配合",
            "players": [
                _p("O1", "off", [(0, 40, 22), (0.45, 43, 14), (0.85, 42, 7.5), (1, 39, 7)], False, "Driver", "突破手"),
                _p("O2", "off", [(0, 25, 31), (0.5, 27, 30), (1, 28, 29)], False, "Top", "弧顶"),
                _p("O3", "off", [(0, 6, 22), (0.5, 6, 21), (1, 6, 20)], False, "Weak Wing", "弱侧"),
                _p("O4", "off", [(0, 45, 6), (0.5, 45, 6), (1, 45, 6)], True, "Corner (YOU)", "底角(你)"),
                _p("O5", "off", [(0, 17, 9), (0.5, 19, 8.5), (1, 21, 8)], False, "Dunker", "弱侧篮下"),
                _p("X1", "def", [(0, 38, 21), (0.5, 41, 14), (1, 40, 9)], False, "Trail Def", "追防"),
                _p("X2", "def", [(0, 25, 27), (0.5, 26, 26), (1, 26, 25)], False, "Top Def", "弧顶防"),
                _p("X3", "def", [(0, 11, 20), (0.5, 12, 18), (1, 12, 17)], False, "Weak Def", "弱侧防"),
                _p("X4", "def", [(0, 41, 7), (0.5, 38, 7.5), (1, 35, 8)], False, "Helping Def", "协防转头"),
                _p("X5", "def", [(0, 22, 9), (0.5, 24, 8.5), (1, 26, 8)], False, "Rim Help", "护框"),
            ],
            "ball": _bkf([(0, 40, 22, "O1"), (0.45, 43, 14, "O1"), (0.85, 42, 7.5, "O1"), (1, 39, 7, "O1")]),
            "actions": [
                _act("cut", 45, 6, 44, 17, "B", "Drift/Lift", "上提接应"),
                _act("cut", 45, 6, 30, 5.5, "C", "Baseline Cut", "沿底线反跑"),
                _act("cut", 45, 6, 31, 9, "D", "Crash Glass", "冲抢前场板"),
            ],
        },
        "options": [
            _opt("A", "Stay locked in the corner with hands ready for the catch-and-shoot 3", "沉稳钉在底角做好接球姿势，随时接球飙三分", {"three_pt_spacing": 1.6, "efficiency_discipline": 1.0}, -0.2),
            _opt("B", "Lift up toward the wing/break to give a cleaner passing angle", "聪明地向侧翼上提移动，拉开更干净的传球角度", {"playmaking_vision": 1.1, "three_pt_spacing": 0.9, "efficiency_discipline": 0.7}, -0.2),
            _opt("C", "Cut hard along the baseline behind my defender's back", "趁防守转头瞬间沿底线猛切篮下接球上篮", {"rim_pressure": 1.3, "pace_versatility": 1.0}, 0.2),
            _opt("D", "Crash immediately toward the rim for the putback if they shoot", "第一时间冲向禁区卡位，准备补篮拿下二次进攻", {"rebounding_physicality": 1.5, "rim_pressure": 0.8}, 0.6),
        ],
    })

    # Q22: Mismatch — Smaller Guard Switched Onto You
    qs.append({
        "id": 22, "chapter": 1, "type": "playbook_choice",
        "title_en": "Mismatch — Smaller Defender", "title_zh": "错位惩罚（小个子换防你）",
        "prompt_en": "The defense switches a smaller, quicker defender (X1) onto you (O4) on the wing. What happens next?",
        "prompt_zh": "对手错位将更矮更快的防守人 X1 换防到了侧翼的你（O4）面前。接下来会发生什么？",
        "playbook": {
            "court": "half", "durationMs": 3900,
            "scenario_en": "Half-Court · Size Mismatch", "scenario_zh": "半场 · 身高错位",
            "players": [
                _p("O1", "off", [(0, 14, 29), (0.5, 16, 28), (1, 16, 27)], False, "Entry", "喂球"),
                _p("O2", "off", [(0, 6, 18), (0.5, 5, 17), (1, 5, 16)], False, "Spacer", "拉开"),
                _p("O3", "off", [(0, 44, 6), (0.5, 45, 6), (1, 45, 6)], False, "Corner", "底角"),
                _p("O4", "off", [(0, 36, 20), (0.5, 34, 15), (1, 32, 12)], True, "Mismatch (YOU)", "错位强点(你)"),
                _p("O5", "off", [(0, 16, 9), (0.5, 13, 9), (1, 11, 9)], False, "Clear Out", "拉空禁区"),
                _p("X1", "def", [(0, 33, 18), (0.5, 31, 14), (1, 30, 12)], False, "Small Def", "矮个防守"),
                _p("X2", "def", [(0, 10, 18), (0.5, 10, 17), (1, 10, 16)], False, "Wing Def", "侧翼防"),
                _p("X3", "def", [(0, 39, 8), (0.5, 37, 8.5), (1, 35, 9)], False, "Double Threat", "准备协防"),
                _p("X4", "def", [(0, 17, 25), (0.5, 18, 24), (1, 19, 23)], False, "Guard Def", "外线防"),
                _p("X5", "def", [(0, 20, 9), (0.5, 22, 9), (1, 24, 9)], False, "Rim Help", "协防"),
            ],
            "ball": _bkf([(0, 36, 20, "O4"), (0.5, 34, 15, "O4"), (1, 32, 12, "O4")]),
            "actions": [
                _act("drive", 36, 20, 31, 11, "A", "Seal Low Post", "背身坐打"),
                _act("pass", 32, 12, 45, 6, "C", "Pass Double", "破解夹击"),
            ],
        },
        "options": [
            _opt("A", "Immediately bury them in the post and score over the top", "立刻要位深凿低位，靠身高力量硬吃得分", {"rebounding_physicality": 1.4, "rim_pressure": 1.2, "scoring_gravity": 0.9}, 0.7),
            _opt("B", "Pull up cleanly over their contest from 3PT or midrange", "直接面对矮个干拔中远投或三分", {"three_pt_spacing": 1.1, "scoring_gravity": 1.2, "on_ball_creation": 0.8}, 0.2),
            _opt("C", "Draw the inevitable double-team and pick the defense apart", "吸引必然到来的协防夹击，冷静发牌找空位队友", {"playmaking_vision": 1.5, "efficiency_discipline": 1.1}, 0.3),
            _opt("D", "Use my handle/quickness anyway to blow straight past to the rim", "即便对方更快，依然用运球晃动一步过掉上篮", {"on_ball_creation": 1.2, "rim_pressure": 1.0, "pace_versatility": 0.7}, -0.1),
        ],
    })

    # Q23: Mismatch — Slower Big Switched Onto You
    qs.append({
        "id": 23, "chapter": 1, "type": "playbook_choice",
        "title_en": "Mismatch — Big Man on an Island", "title_zh": "小打大（大个子换防到弧顶）",
        "prompt_en": "A slower big man (X5) switches onto you (O1) 25 feet from the rim. Your favorite punish?",
        "prompt_zh": "对方脚步偏慢的内线 X5 被换防到了三分线外面对你（O1）。你最爱用哪招惩罚他？",
        "playbook": {
            "court": "half", "durationMs": 3900,
            "scenario_en": "Half-Court · Guard vs. Big ISO", "scenario_zh": "半场 · 小打大单挑",
            "players": [
                _p("O1", "off", [(0, 25, 31), (0.4, 23, 29), (0.8, 27, 25), (1, 26, 17)], True, "ISO Handler", "持球手(你)"),
                _p("O2", "off", [(0, 44, 22), (0.5, 44, 22), (1, 44, 22)], False, "Spacer", "拉开"),
                _p("O3", "off", [(0, 6, 22), (0.5, 6, 22), (1, 6, 22)], False, "Spacer", "拉开"),
                _p("O4", "off", [(0, 5, 7), (0.5, 5, 7), (1, 5, 7)], False, "Corner", "底角"),
                _p("O5", "off", [(0, 35, 10), (0.5, 36, 9), (1, 36, 8)], False, "Lob Threat", "空接威胁"),
                _p("X1", "def", [(0, 34, 13), (0.5, 35, 11), (1, 35, 10)], False, "Switched Guard", "换防内线"),
                _p("X2", "def", [(0, 39, 21), (0.5, 39, 20), (1, 39, 19)], False, "Wing Def", "侧翼防"),
                _p("X3", "def", [(0, 11, 21), (0.5, 11, 20), (1, 11, 19)], False, "Wing Def", "侧翼防"),
                _p("X4", "def", [(0, 10, 9), (0.5, 13, 9), (1, 15, 9)], False, "Low Help", "协防"),
                _p("X5", "def", [(0, 25, 27), (0.4, 24, 25.5), (0.8, 26, 22), (1, 25.5, 18.5)], False, "Big on Island", "孤岛内线"),
            ],
            "ball": _bkf([(0, 25, 31, "O1"), (0.4, 23, 29, "O1"), (0.8, 27, 25, "O1"), (1, 26, 17, "O1")]),
            "actions": [
                _act("drive", 25, 31, 26, 10, "B", "Blow-By", "一步过掉杀篮下"),
                _act("pass", 26, 17, 36, 8, "C", "Lob Threat", "高抛空接"),
            ],
        },
        "options": [
            _opt("A", "Dance into a step-back 3 right in their face", "连续变向节奏后干拔后撤步三分颜射大个", {"three_pt_spacing": 1.6, "on_ball_creation": 1.4, "scoring_gravity": 1.0}, -0.7),
            _opt("B", "Cross them over and blow straight past to the rim for a layup/foul", "体前变向直接加速过掉杀到篮下上篮/造犯规", {"rim_pressure": 1.5, "on_ball_creation": 1.1, "pace_versatility": 0.7}, -0.5),
            _opt("C", "Snake into the paint to draw help, then throw a lob to my big", "杀入禁区吸引补防后，顺势高抛空接连线内线", {"playmaking_vision": 1.5, "on_ball_creation": 0.9}, -0.6),
            _opt("D", "Quick-hitter pull-up midrange jumper as soon as they drop their heels", "一旦大个重心后撤，立刻急停拔起稳健中投", {"scoring_gravity": 1.1, "efficiency_discipline": 1.1}, -0.4),
        ],
    })

    # Q24: Full-Court Scramble / Loose Ball in Transition
    qs.append({
        "id": 24, "chapter": 1, "type": "playbook_choice",
        "title_en": "Loose Ball Scramble (4th Qtr)", "title_zh": "末节地板球拼抢反应",
        "prompt_en": "A deflected pass rolls near midcourt in a tight 4th quarter. What defines your reaction?",
        "prompt_zh": "第四节焦灼时刻，一次被破坏的传球滚向中圈附近。哪种反应最符合你的球风？",
        "playbook": {
            "court": "full", "durationMs": 3600,
            "scenario_en": "Full-Court · Loose Ball", "scenario_zh": "全场 · 焦灼地板球",
            "players": [
                _p("O1", "off", [(0, 42, 18), (0.5, 45, 22), (1, 47, 25)], True, "You", "你"),
                _p("O2", "off", [(0, 56, 12), (0.5, 64, 11), (1, 74, 10)], False, "Wing Leak", "快下"),
                _p("O3", "off", [(0, 38, 36), (0.5, 44, 34), (1, 50, 32)], False, "Support", "接应"),
                _p("O4", "off", [(0, 26, 24), (0.5, 32, 24), (1, 38, 24)], False, "Safety", "托底"),
                _p("O5", "off", [(0, 50, 33), (0.5, 52, 30), (1, 53, 27)], False, "Big", "内线"),
                _p("X1", "def", [(0, 52, 19), (0.5, 49, 23), (1, 48, 25)], False, "Opponent", "对手"),
                _p("X2", "def", [(0, 45, 34), (0.5, 47, 30), (1, 48, 28)], False, "Opponent", "对手"),
                _p("X3", "def", [(0, 62, 18), (0.5, 67, 17), (1, 72, 15)], False, "Retreat", "退防"),
                _p("X4", "def", [(0, 34, 15), (0.5, 39, 15), (1, 44, 16)], False, "Trail", "追防"),
                _p("X5", "def", [(0, 60, 34), (0.5, 63, 33), (1, 66, 32)], False, "Back", "退守"),
            ],
            "ball": _bkf([(0, 48, 20, "loose"), (0.5, 47, 24, "loose"), (1, 47, 25, "O1")]),
            "actions": [
                _act("drive", 42, 18, 47, 25, "A", "Dive Hustle", "飞身扑抢"),
                _act("pass", 47, 25, 74, 10, "B", "Scoop & Push", "起身快攻"),
            ],
        },
        "options": [
            _opt("A", "Dive floor-first without hesitation — every extra possession wins", "毫不犹豫飞身扑地拼抢，每一个球权都关乎胜负", {"rebounding_physicality": 1.3, "perimeter_defense": 1.2, "pace_versatility": 1.1}, 0.2),
            _opt("B", "Scoop it in stride and immediately launch a fast break", "行进间灵巧捞起球，立刻反击发动快攻", {"pace_versatility": 1.5, "on_ball_creation": 0.9}, -0.4),
            _opt("C", "Secure it smartly and calm everyone down for a clean set", "稳妥控制球权，举手示意大家降速打好这一回合", {"efficiency_discipline": 1.5, "playmaking_vision": 0.7}, -0.2),
            _opt("D", "Leak out slightly ahead once my teammate has the edge for a bucket", "一旦队友占优，果断提前下快攻准备偷鸡得分", {"scoring_gravity": 1.0, "pace_versatility": 1.0, "rebounding_physicality": -0.4}, -0.2),
        ],
    })

    return qs
