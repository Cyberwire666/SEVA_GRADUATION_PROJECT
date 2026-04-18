from dataclasses import dataclass


@dataclass(slots=True)
class Employee:
    name: str
    position: str
    link: str
    source: str