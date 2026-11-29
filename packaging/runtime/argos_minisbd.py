import os
import sys
import types


os.environ["ARGOS_CHUNK_TYPE"] = "MINISBD"

stanza_stub = types.ModuleType("stanza")


def _disabled_pipeline(*args, **kwargs):
    raise RuntimeError("Stanza is disabled in this packaged build; MiniSBD is enabled.")


stanza_stub.Pipeline = _disabled_pipeline
sys.modules["stanza"] = stanza_stub
