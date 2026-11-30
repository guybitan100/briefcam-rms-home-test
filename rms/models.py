from dataclasses import dataclass

@dataclass(frozen=True)
class Character:
    id: int
    name: str
    status: str
    species: str
    location: str
    image_url: str
    location_url: str = ''

    @classmethod
    def from_api(cls, data):
        location = data.get('location') if isinstance(data, dict) else None
        if not isinstance(location, dict):
            raise ValueError('Invalid character location')
        fields = [data.get('name'), data.get('status'), data.get('species'), location.get('name'), data.get('image')]
        if type(data.get('id')) is not int or data['id'] <= 0 or not all(isinstance(v, str) and v.strip() for v in fields):
            raise ValueError('Invalid character attributes')
        url = location.get('url') or ''
        return cls(data['id'], *(v.strip() for v in fields), url if isinstance(url, str) else '')

    def introduce(self):
        return f'I am {self.name} (ID {self.id}), a {self.species}. Status: {self.status}. Location: {self.location}. Image: {self.image_url}'


def same_location(a, b):
    # Unknown is not evidence of a shared location. Prefer canonical location identity.
    if any(not c.location.strip() or c.location.strip().casefold() == 'unknown' for c in (a, b)):
        return None
    if a.location_url and b.location_url:
        return a.location_url == b.location_url
    return a.location.strip().casefold() == b.location.strip().casefold()
