from types import SimpleNamespace

import pipeline
import slow_mode


async def agen(items):
    for i in items:
        yield i


def chunk(text=None, tool=None):
    calls = [SimpleNamespace(name=tool)] if tool else []
    return SimpleNamespace(delta=SimpleNamespace(content=text, tool_calls=calls))


async def test_buffered_llm_keeps_order():
    out = [c async for c in slow_mode.buffered_llm(agen(["a", "b", "c"]))]
    assert out == ["a", "b", "c"]


async def test_filler_spoken_before_slow_tool_call():
    agent = SimpleNamespace()
    stream = agen([chunk(tool="lookup_faq"), chunk(text="ok")])
    out = [c async for c in pipeline.PipelineAgent._with_fillers(agent, stream)]
    assert isinstance(out[0], str) and out[0].strip() in pipeline.FILLERS
    assert len(out) == 3


async def test_no_filler_for_fast_tools():
    agent = SimpleNamespace()
    stream = agen([chunk(tool="add_drink"), chunk(text="added")])
    out = [c async for c in pipeline.PipelineAgent._with_fillers(agent, stream)]
    assert not any(isinstance(c, str) for c in out)
