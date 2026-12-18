from typing import Callable

REGISTRY: dict[str, Callable] = {}


def tool(name: str):
    def deco(fn):
        REGISTRY[name] = fn
        return fn
    return deco


@tool("echo")
def echo(text: str) -> str:
    return text


@tool("web_search")
def web_search(query: str) -> str:
    raise NotImplementedError("stub")
