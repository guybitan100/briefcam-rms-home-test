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
