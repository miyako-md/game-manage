"""First-hit probabilities and local simulations, in individual reward units."""

from collections import defaultdict
from math import fsum, nextafter


def rules(game: str, pool: str) -> dict:
    if pool not in ("limited", "standard", "weapon"):
        raise ValueError("未知卡池")
    weapon = pool == "weapon"
    standard = pool == "standard"
    cap = None
    fields = ["pity"]
    step = 1
    if game == "wuthering_waves":
        hard, base = 80, 0.008
        up = 1.0 if weapon else 0.5
        source = "https://wuwawiki.com/zh-hans/pity/"
        note = "第 66 抽起每抽概率递增，按玩家统计的曲线估算，官方只公布基础概率、综合概率和 80 抽保底。"
        if pool == "limited":
            fields.append("guaranteed")
            note += "五星有 50% 为 UP，歪后下个五星必为 UP。"
        elif weapon:
            source = "https://www.taptap.cn/moment/861612264241758817"
            note += "限定武器五星必为 UP。"
    elif game == "nte":
        if weapon:
            hard, base, up, cap, step = 60, 0.03, 0.25, 80, 10
            source = "https://www.taptap.cn/moment/881854436907943912"
            note = "限定特刊每次研募计 10 抽，6 次保 S、8 次保 UP，跨限定特刊继承。按 S 中 25% 为 UP、组末补保底估算。"
        else:
            hard, base, up = 90, 0.0099, 1.0
            source = "https://ntegame.net/zh-cn/guides/gacha-pity-guide/"
            note = "按第 71–89 抽每抽 19.59% 估算，未计棋盘额外奖励和新手福利。"
            if not standard:
                note += "限定 S 必为 UP。"
    elif game == "endfield":
        if weapon:
            hard, base, up, cap, step = 40, 0.04, 0.25, 80, 10
            source = "https://www.prydwen.gg/arknights-endfield/guides/gacha-system"
            note = "每次申领计 10 抽，六星中 25% 为 UP，按组末补保底估算。当期首次 80 抽保 UP，进度不跨池，未计累计赠品。"
        else:
            hard, base, up = 80, 0.008, 0.5
            source = "https://endfieldhub.org/tools/pity-calculator"
            note = "从第 66 抽起每抽增加 5 个百分点，未计额外赠抽。"
            if not standard:
                cap = 120
                note += "六星中 50% 为 UP，歪后不锁定。当期首次 120 抽保 UP，仅六星垫抽可跨同类池。"
    else:
        raise ValueError("未知游戏")
    if cap:
        fields.append("progress")
        if game == "endfield":
            fields.append("used")
            note += "已出当期 UP 请勾选首保失效。"
    if standard:
        up = None
        note += "常驻只计算任意最高稀有度角色。"
    return dict(hard=hard, base=base, up=up, cap=cap, step=step, fields=fields,
                kind=pool, source=source, note=note,
                label={"limited": "限定角色", "standard": "常驻角色", "weapon": "限定武器"}[pool])


def validate_state(game: str, pool: str, state: dict) -> dict:
    rule = rules(game, pool)
    if not isinstance(state, dict) or set(state).difference(rule["fields"]):
        raise ValueError("卡池校准字段错误")
    result = {}
    for field in rule["fields"]:
        if field in ("guaranteed", "used"):
            value = state.get(field, False)
            if type(value) is not bool:
                raise ValueError("保底标志应为布尔值")
        else:
            value = state.get(field, 0)
            limit = rule["hard"] if field == "pity" else rule["cap"]
            step = rule["step"]
            if type(value) is not int or not 0 <= value < limit or value % step:
                raise ValueError(f"{field} 应为 0 至 {limit-step} 内 {step} 的整数倍")
        result[field] = value
    if result.get("used"):
        result["progress"] = 0
    elif rule["step"] == 10 and result["pity"] > result["progress"]:
        raise ValueError("武器垫抽不能超过 UP 累计进度")
    return result


def _inputs(game, pool, state, pulls):
    rule = rules(game, pool)
    step = rule["step"]
    if type(pulls) is not int or not 0 <= pulls <= 500 or pulls % step:
        raise ValueError(f"试算抽数应为 0 至 500 内 {step} 的整数倍")
    return rule, validate_state(game, pool, state)


def _chances(game, rule, pity, guaranteed):
    base = rule["base"]
    if rule["step"] == 1:
        if game == "wuthering_waves":
            # Counted by players (docs/p4-b-rules.md): +4 points a pull from the 66th, +8 from the 71st, 92.8% at the 79th.
            base += max(0, pity - 64) * 0.04 + max(0, pity - 69) * 0.04
        if game == "nte" and pity >= 70:
            base = 0.1959
        if game == "endfield":
            base += max(0, pity - 64) * 0.05
    return base, 1.0 if guaranteed else (rule["up"] or 1.0)


def _cap_left(rule, state):
    if rule["cap"] and not state.get("used"):
        return rule["cap"] - state["progress"]
    return None


def analyze(game: str, pool: str, state: dict, pulls: int) -> dict:
    rule, s = _inputs(game, pool, state, pulls)
    step, hard = rule["step"], rule["hard"]
    cap_left = _cap_left(rule, s)
    remaining = min(hard - s["pity"], cap_left or hard)
    guaranteed = s.get("guaranteed", False)
    target = cap_left
    if "guaranteed" in s:
        target = remaining if guaranteed else remaining + hard
    elif rule["up"] == 1:
        target = remaining
    # Track only paths with no target so far. Their UP progress is identical.
    paths = {(s["pity"], guaranteed): 1.0}
    probability = 0.0
    for spent in range(step, max(step, pulls) + 1, step):
        following = defaultdict(float)
        if spent != cap_left:
            for (pity, locked), mass in paths.items():
                base, share = _chances(game, rule, pity, locked)
                hard_now = pity + step == hard
                # At hard pity the final slot is forced only if all other slots missed.
                none = (1 - base) ** step
                no_hit = (1 - base * share) ** step
                miss = no_hit - none + (none * (1 - share) if hard_now else 0)
                if miss:
                    following[0, "guaranteed" in s] += mass * miss
                if not hard_now:
                    following[pity + step, locked] += mass * none
        paths = following
        probability = min(nextafter(1.0, 0.0), max(0.0, 1 - fsum(paths.values()))) if paths else 1.0
        if spent == step:
            first = probability
        if not paths:
            break
    return dict(probability=probability if pulls else 0.0, next=first, pulls=pulls,
                remaining=remaining, targetRemaining=target)


def simulate(game: str, pool: str, state: dict, pulls: int, rng, *, stop=False) -> dict:
    rule, s = _inputs(game, pool, state, pulls)
    step = rule["step"]
    events = []
    spent = 0
    hit = False
    for spent in range(step, pulls + 1, step):
        base, share = _chances(game, rule, s["pity"], s.get("guaranteed"))
        top = won = False
        for slot in range(1, step + 1):
            last = slot == step
            force_up = last and not won and _cap_left(rule, s) == step
            force_top = last and not top and s["pity"] + step == rule["hard"]
            roll = rng.random()
            chance = 1.0 if force_top or force_up else base
            if roll < chance:
                top = True
                success = force_up or roll < chance * share
                won |= success
                events.append(dict(pull=spent-step+slot, up=None if rule["up"] is None else success))
                if "guaranteed" in s:
                    s["guaranteed"] = not success
        s["pity"] = 0 if top else s["pity"] + step
        if "progress" in s and not s.get("used"):
            s["progress"] = 0 if won else s["progress"] + step
            if won and "used" in s:
                s["used"] = True
        hit |= won
        if hit and stop:
            break
    return dict(events=events, state=s, pulls=spent, hit=hit)
