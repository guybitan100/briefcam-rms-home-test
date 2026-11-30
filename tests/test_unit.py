from dataclasses import replace
import random
from unittest.mock import Mock
import pytest
from rms.api import RickMortyClient, ApiError, NotFound
from rms.main import select_pair
from rms.models import Character, same_location

@pytest.mark.parametrize('location,url,expected',[('Earth','https://example.test/location/1',True),('Mars','https://example.test/location/2',False),('unknown','',None)])
def test_location(character_data, location, url, expected):
    a = Character.from_api(character_data)
    assert same_location(a, replace(a, id=2, location=location, location_url=url)) is expected


def test_pagination(monkeypatch):
    with RickMortyClient('https://example.test/api') as client:
        get = Mock(side_effect=[{'results':[{'id':1}], 'info':{'next':'https://example.test/api/episode?page=2'}}, {'results':[{'id':2}], 'info':{'next':None}}])
        monkeypatch.setattr(client,'get',get)
        assert [row['id'] for row in client.episodes()] == [1,2]
        assert get.call_count == 2


def test_pagination_cycle(monkeypatch):
    with RickMortyClient('https://example.test/api') as client:
        monkeypatch.setattr(client,'get',Mock(return_value={'results':[], 'info':{'next':'https://example.test/api/episode'}}))
        with pytest.raises(ApiError, match='cycle'):
            list(client.episodes())


def test_select_pair(character_data):
    client = Mock()
    client.episodes.return_value = [{'id':1,'characters':['https://example.test/character/1']}, {'id':2,'characters':[f'https://example.test/character/{i}' for i in range(1,31)]}]
    client.characters.side_effect = lambda ids: [dict(character_data,id=i) for i in ids]
    episode, pair = select_pair(client, rng=random.Random(42))
    assert episode['id'] == 2
    assert len({c.id for c in pair}) == 2
    client.characters.assert_called_once()


def test_no_eligible_episode():
    client = Mock()
    client.episodes.return_value = []
    with pytest.raises(ValueError, match='No episode'):
        select_pair(client)


def test_not_found_mapping(monkeypatch):
    with RickMortyClient('https://example.test/api') as client:
        monkeypatch.setattr(client.session,'get',Mock(return_value=Mock(status_code=404)))
        with pytest.raises(NotFound):
            client.character(99999999)


def test_batch_order(monkeypatch, character_data):
    with RickMortyClient('https://example.test/api') as client:
        monkeypatch.setattr(client,'get',Mock(return_value=[dict(character_data,id=2),character_data]))
        assert [r['id'] for r in client.characters([1,2])] == [1,2]


from rms.main import character_ids, format_report, load_config


def test_rejects_cross_origin_url():
    with RickMortyClient('https://example.test/api') as client:
        for url in ('https://evil.test/api/episode', 'http://example.test/api/episode'):
            with pytest.raises(ApiError, match='unexpected origin'):
                client.get(url)


@pytest.mark.parametrize('page', [{'results': []}, {'info': {'next': None}}, [], {'results': {}, 'info': {'next': None}}])
def test_episode_schema_errors(monkeypatch, page):
    with RickMortyClient('https://example.test/api') as client:
        monkeypatch.setattr(client, 'get', Mock(return_value=page))
        with pytest.raises(ApiError, match='schema'):
            list(client.episodes())


def test_batch_rejects_missing_ids(monkeypatch, character_data):
    with RickMortyClient('https://example.test/api') as client:
        monkeypatch.setattr(client, 'get', Mock(return_value=[character_data]))
        with pytest.raises(ApiError, match='Unexpected character IDs'):
            client.characters([1, 2])
        with pytest.raises(ValueError):
            client.characters([1, 1])


@pytest.mark.parametrize('change', [{'location': None}, {'location': 'Earth'}, {'id': True}, {'id': 0}, {'name': ' '}, {'image': None}])
def test_invalid_character(character_data, change):
    with pytest.raises(ValueError):
        Character.from_api(dict(character_data, **change))


def test_character_ids_dedupes_and_skips_malformed():
    episode = {'id': 1, 'characters': ['https://x/character/2', 'https://x/character/1/', 'https://x/character/2', 'https://x/character/abc']}
    assert character_ids(episode) == [2, 1]


def test_report_unknown_location(character_data):
    a = Character.from_api(character_data)
    b = replace(a, id=2, location='unknown', location_url='')
    text = format_report({'id': 7, 'name': 'Pilot'}, a, b)
    assert text.splitlines()[0] == 'Episode: Pilot (ID 7)'
    assert text.endswith('Same location: unknown\n')


def test_load_config_validation():
    assert load_config({})['minimum'] == 30 and load_config({})['seed'] is None
    assert load_config({'RANDOM_SEED': '7'})['seed'] == 7
    for env in ({'MIN_CHARACTERS': 'thirty'}, {'API_TIMEOUT': '0'}, {'RANDOM_SEED': 'x'}):
        with pytest.raises(ValueError):
            load_config(env)
