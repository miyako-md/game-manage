from random import Random

import pytest

from game_assistant.draw_odds import analyze, rules, simulate, validate_state


WW, NTE, EF = "wuthering_waves", "nte", "endfield"


class HighRoll:
    def random(self):
        return 0.999999


@pytest.mark.parametrize("game", [WW, NTE, EF])
@pytest.mark.parametrize("pool", ["standard", "limited", "weapon"])
def test_initial_odds_and_simulation_boundaries(game, pool):
    r = rules(game, pool)
    step = r["step"]
    first = analyze(game, pool, {}, 0)
    assert first["probability"] == 0
    assert first["next"] == pytest.approx(1 - (1 - r["base"] * (r["up"] or 1)) ** step)
    assert first["remaining"] == r["hard"]
    last = first["targetRemaining"] or first["remaining"]
    assert analyze(game, pool, {}, last-step)["probability"] < 1
    assert analyze(game, pool, {}, last)["probability"] == 1
    result = simulate(game, pool, {}, 500, HighRoll(), stop=True)
    assert result["pulls"] == last
    assert result["hit"]
    assert result["events"][-1] == {"pull": last, "up": None if pool == "standard" else True}
    assert validate_state(game, pool, result["state"]) == result["state"]
    assert simulate(game, pool, {}, 0, HighRoll())["pulls"] == 0


def test_wuwa_loss_and_win_reset():
    start = {"pity": 79}
    lost = simulate(WW, "limited", start, 1, HighRoll())
    assert lost["state"] == {"pity": 0, "guaranteed": True}
    assert start == {"pity": 79}
    assert analyze(WW, "limited", start, 2)["probability"] == pytest.approx(.5 + .5*.008)
    won = simulate(WW, "limited", lost["state"], 80, HighRoll())
    assert won["state"] == {"pity": 0, "guaranteed": False}


@pytest.mark.parametrize("game,pity,expected", [
    (NTE, 69, .0099), (NTE, 70, .1959), (NTE, 88, .1959), (NTE, 89, 1),
    (EF, 64, .008), (EF, 65, .058), (EF, 78, .708), (EF, 79, 1),
])
def test_soft_pity_edges(game, pity, expected):
    assert analyze(game, "standard", {"pity": pity}, 1)["next"] == pytest.approx(expected)


def test_endfield_two_counters_and_one_time_cap():
    start = {"pity": 79, "progress": 2}
    assert analyze(EF, "limited", start, 1)["next"] == .5
    lost = simulate(EF, "limited", start, 1, HighRoll())
    assert lost["state"] == {"pity": 0, "progress": 3, "used": False}
    result = simulate(EF, "limited", {"progress": 119}, 1, HighRoll())
    assert result["hit"] and result["state"]["used"]
    after = analyze(EF, "limited", result["state"], 120)
    assert after["targetRemaining"] is None and after["probability"] < 1


@pytest.mark.parametrize("game,base,at", [(NTE, .03, 50), (EF, .04, 30)])
def test_last_slot_top_guarantee_and_repeat(game, base, at):
    start = {"pity": at, "progress": at}
    estimate = analyze(game, "weapon", start, 10)
    expected = 1 - (1 - base*.25)**10 + (1-base)**10 * .25
    assert estimate["probability"] == pytest.approx(expected)
    end = simulate(game, "weapon", {"progress": 70}, 10, HighRoll())["state"]
    assert analyze(game, "weapon", end, 80)["targetRemaining"] == (80 if game == NTE else None)
    rng = Random(42)
    hits = sum(simulate(game, "weapon", start, 10, rng)["hit"] for _ in range(5000))
    assert hits / 5000 == pytest.approx(expected, abs=.025)


@pytest.mark.parametrize("game,pool,state,n", [
    (WW, "limited", {"pity": True}, 1), (EF, "limited", {"pity": 80}, 1),
    (WW, "weapon", {"guaranteed": False}, 1), (WW, "limited", {"guaranteed": 1}, 1),
    (EF, "weapon", {"progress": 80}, 10), (EF, "weapon", {"pity": 10}, 10),
    (NTE, "weapon", {"progress": 5}, 10), (EF, "weapon", {}, 11),
    (WW, "limited", {}, -1), (EF, "standard", {}, 501), (NTE, "standard", {}, True),
])
def test_bad_inputs(game, pool, state, n):
    with pytest.raises(ValueError):
        analyze(game, pool, state, n)


@pytest.mark.parametrize("pity,expected", [(64, .008), (65, .048), (69, .208), (70, .288), (77, .848), (78, .928), (79, 1)])
def test_wuwa_chances_rise_as_players_counted(pity, expected):
    assert analyze(WW, "standard", {"pity": pity}, 1)["next"] == pytest.approx(expected)


def test_wuwa_pulls_do_not_pile_up_on_the_guarantee():
    """Base chance and guarantee alone put half of all hits on exactly the 80th pull, so a trial looked regular."""
    shares = [analyze(WW, "standard", {}, pulls)["probability"] for pulls in range(81)]
    average = sum(1 - share for share in shares[:80])
    assert average == pytest.approx(54.1, abs=.1) and 1 - shares[79] < .001
