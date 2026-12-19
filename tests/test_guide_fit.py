from game_assistant.guide_fit import catalog, guide_fit
from game_assistant.guide_jobs import guide_roster
from game_assistant.nte_guides_catalog import guide_catalog, SUPPLEMENTS
from game_assistant.qq.guides import catalog as public_guides
from game_assistant.wuwa_reviewed_guides import REVIEWED


def test_public_fit_evidence_is_limited_to_named_recommendations():
    assert set(catalog()['wuthering_waves']['ids']) == {r['character_id'] for r in guide_roster()}
    for game, index in catalog().items():
        rows = {r['id']:r for r in public_guides()['guides'][game]}
        if game == 'wuthering_waves':
            rows.update({r['character_id']: r for r in REVIEWED.values()})
        for key, options in index['guides'].items():
            texts = {s['key']:s.get('text') or '' for s in rows[key]['sections']}
            assert all(w in texts['weapons'] for w in options['weapons'])
            for team in options['teams']:
                assert len(set(team)) == len(team) == (4 if game == 'nte' else 3)
                subject = index['ids'].get(key, key)
                assert subject in team
                assert all(n == subject or n in texts['teams'] for n in team), (game, key, team)
                assert guide_fit(game, {'id':key}, [{'name':n} for n in team])['team'] in options['teams']


def test_same_name_forms_and_weapon_type_are_not_inventory():
    roles = [{'name':'安可'}, {'role_id':'1610','name':'秧秧'}, {'name':'维里奈', 'weapon':'千古洑流'}]
    assert not guide_fit('wuthering_waves', {'id':'1402'}, roles)
    roles[1]['role_id'] = '1402'
    roles[1]['weapon_data'] = {'weapon':{'weapon_name':'千古洑流'}}
    assert guide_fit('wuthering_waves', {'id':'1402'}, roles) == dict(
        team=['安可','秧秧','维里奈'], weapon='千古洑流')


def test_new_summaries_are_bound_to_the_specific_author_post():
    for pid, name, version in SUPPLEMENTS:
        post = dict(id=pid, role=name, version=version, images=5, title=name,
                    author='轩儿Zero', url='https://www.tajiduo.com/', published_at=None)
        row = guide_catalog([post])['guides'][-1]
        assert row['partial_reviewed_at'] and row['supplement_url'].startswith('https://')
        assert row['teams'] and row['weapons'] and not row['reviewed_at']
        assert 'supplement_url' not in guide_catalog([dict(post, id=pid+1)])['guides'][-1]
