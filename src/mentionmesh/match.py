"""Find which brands an answer names and which it cites."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

URL = re.compile(r"https?://[^\s<>\"')\]]+")


@dataclass
class Brand:
    name: str
    domain: str = ""
    aliases: list[str] = field(default_factory=list)
    own: bool = False
    # Set for names that are also ordinary words, such as "Notion" or "Linear".
    case_sensitive: bool = False

    def __post_init__(self) -> None:
        names = sorted({self.name, *self.aliases}, key=len, reverse=True)
        body = "|".join(re.escape(n) for n in names)
        self._pattern = re.compile(rf"(?<!\w)(?:{body})(?!\w)", 0 if self.case_sensitive else re.I)

    def first_mention(self, text: str) -> int | None:
        match = self._pattern.search(text)
        return match.start() if match else None

    def owns(self, host: str) -> bool:
        domain = self.domain.lower().removeprefix("www.")
        return bool(domain) and (host == domain or host.endswith("." + domain))


@dataclass
class Answer:
    engine: str
    prompt: str
    text: str
    citations: list[str] = field(default_factory=list)


@dataclass
class Reading:
    answer: Answer
    order: list[str]  # brands named, in order of first mention
    cited: list[str]  # brands whose site is linked
    hosts: list[str]  # every site linked


def host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").removeprefix("www.")
    except ValueError:
        return ""


def read(answer: Answer, brands: list[Brand]) -> Reading:
    # Links are removed first, so a brand found only inside a URL counts as cited, not mentioned.
    prose = URL.sub(" ", answer.text)
    spots = [(spot, b.name) for b in brands if (spot := b.first_mention(prose)) is not None]
    links = [*answer.citations, *URL.findall(answer.text)]
    hosts = list(dict.fromkeys(h for link in links if (h := host_of(link))))
    cited = [b.name for b in brands if any(b.owns(h) for h in hosts)]
    return Reading(answer, [name for _, name in sorted(spots)], cited, hosts)
