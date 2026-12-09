"""每次查詢獨立計時；不記錄問題內容、金鑰或訂單資料。"""
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from functools import wraps
from time import perf_counter

_runtime = ContextVar("rag_runtime", default=None)


@contextmanager
def query_runtime(progress=None):
    state = {"started": perf_counter(), "seconds": {}, "model_metrics": {}, "cache_hit": False, "progress": progress}
    token = _runtime.set(state)
    try:
        yield state
    finally:
        state["seconds"]["total"] = perf_counter() - state["started"]
        _runtime.reset(token)


def record_seconds(stage, seconds):
    state = _runtime.get()
    if state is not None:
        state["seconds"][stage] = state["seconds"].get(stage, 0) + seconds


def record_model_metrics(data):
    state = _runtime.get()
    if state is not None:
        for name in ["total_duration", "load_duration", "prompt_eval_duration", "eval_duration", "prompt_eval_count", "eval_count"]:
            if type(data.get(name)) in [int, float] and data[name] >= 0:
                state["model_metrics"][name] = data[name]


def progress_stage(label):
    state = _runtime.get()
    if state is not None and state["progress"]:
        state["progress"](label)


def mark_cache(hit):
    state = _runtime.get()
    if state is not None:
        state["cache_hit"] = hit


def cache_hit():
    state = _runtime.get()
    return bool(state and state["cache_hit"])


def snapshot(state=None):
    state = state or _runtime.get()
    if state is None:
        return {}
    seconds = dict(state["seconds"], total=perf_counter() - state["started"])
    return {"seconds": {k: round(v, 4) for k, v in seconds.items()},
            "model_metrics": deepcopy(state["model_metrics"]), "cache_hit": state["cache_hit"]}


def timed_answer(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        if _runtime.get() is not None:
            result = function(*args, **kwargs)
            result["timings"] = snapshot()
            return result
        with query_runtime() as state:
            result = function(*args, **kwargs)
            result["timings"] = snapshot(state)
            return result
    return wrapped
