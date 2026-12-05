"""Inject the next known lookback token into the active vLLM sequence."""
from collections import deque

from transformers import AutoTokenizer
from vllm.v1.sample.logits_processor import AdapterLogitsProcessor

from controller import Controller, Vocabulary


class LookbackInjector(AdapterLogitsProcessor):
    def __init__(self, vllm_config, device, is_pin_memory):
        super().__init__(vllm_config, device, is_pin_memory)
        self.vocab = Vocabulary(AutoTokenizer.from_pretrained(vllm_config.model_config.model))

    def is_argmax_invariant(self):
        return False

    def new_req_logits_processor(self, params):
        anchor = (params.extra_args or {}).get("lookback")
        if anchor is None:
            return None
        trace = Controller(self.vocab, **anchor, count=1)
        consumed = 0
        pending = deque()

        def force(output_ids, logits):
            nonlocal consumed
            # Chunked prefill may call the processor before an output is committed.
            while consumed < len(output_ids):
                token = output_ids[consumed]
                consumed += 1
                if pending:
                    if token != pending.popleft():
                        raise RuntimeError("An injected token differs from its recorded ID")
                else:
                    event = trace.observe(token)
                    if event:
                        pending.extend(event["inserted_ids"])
            if pending:
                logits.fill_(float("-inf"))
                logits[pending[0]] = 0.0
            return logits

        return force
