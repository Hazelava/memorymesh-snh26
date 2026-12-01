"""Entity resolution: 'Server A', 'srv-a' and 'the A server' are the same thing."""
import re

_SYNONYMS = {"srv": "server", "svr": "server", "serv": "server", "db": "database",
             "py": "python", "k8s": "kubernetes"}
_STOP = {"the", "our", "my", "of"}


def normalize_entity(name: str) -> str:
    tokens = re.findall(r"[a-z0-9]+", name.lower())
    tokens = [_SYNONYMS.get(t, t) for t in tokens if t not in _STOP]
    return " ".join(sorted(tokens))


def normalize_attribute(name: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", name.lower()))
