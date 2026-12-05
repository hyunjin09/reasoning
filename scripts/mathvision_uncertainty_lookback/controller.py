"""Phrase-triggered lookback while preserving the current visual reasoning trace."""
from hashlib import sha256
import re

WINDOW = 50
MAX_EVENTS = 5
MAX_TOKENS = 32768
PAUSES = (
    "I need to check", "looking at this", "wait, let me", "I should verify",
    "re-examining the", "hmm", "wait", "let me reconsider",
)
TEMPLATES = (
    "Looking back at the {view}, I see",
    "Let me re-examine the {view} to confirm",
    "Returning to the {view}, we observe",
    "Checking the {view} again, it shows",
)
VIEWS = ("image", "figure", "diagram")
PAUSE_RE = re.compile(r"\b(?:"+"|".join(re.escape(x) for x in PAUSES)+r")\b", re.I)
ANSWER_RE = re.compile(r"\b(?:therefore,|the answer is\b|final answer\s*:)", re.I)


class Vocabulary:
    def __init__(self, tokenizer):
        visible_bytes = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256))
        hidden = [byte for byte in range(256) if byte not in visible_bytes]
        inverse = {code: byte for code, byte in zip(visible_bytes + list(range(256, 256 + len(hidden))), visible_bytes + hidden)}
        translation = {code: chr(byte) if byte < 128 else "\ufffd" for code, byte in inverse.items()}
        self.pieces = [tokenizer.convert_ids_to_tokens(i).translate(translation) for i in range(tokenizer.vocab_size)]
        self.think_end = tokenizer.convert_tokens_to_ids("</think>")
        self.ending = {self.think_end, tokenizer.eos_token_id, tokenizer.convert_tokens_to_ids("<|endoftext|>")}
        self.template_ids = [
            tokenizer.encode("\n\n"+template.format(view=view), add_special_tokens=False)
            for template in TEMPLATES for view in VIEWS
        ]

    def template(self, item, event_num):
        digest = sha256(f"42/{item}/{event_num}".encode()).digest()
        return self.template_ids[int.from_bytes(digest[:8], "big") % len(self.template_ids)]


class Controller:
    def __init__(self, vocab, item, pos=0, last=-999, count=0):
        self.vocab = vocab
        self.item = item
        self.pos, self.last, self.count = pos, last, count
        self.tail = ""
        self.pause = None
        self.done = False

    def observe(self, token):
        self.pos += 1
        if self.done or self.count >= MAX_EVENTS:
            return None
        if token in self.vocab.ending:
            self.done = True
            return None
        piece = self.vocab.pieces[token] if 0 <= token < len(self.vocab.pieces) else " "
        tail = self.tail + piece
        if ANSWER_RE.search(tail):
            self.done = True
            return None
        for match in PAUSE_RE.finditer(tail):
            if match.end() > len(self.tail):
                self.pause = (self.pos, match.group())
        self.tail = tail[-96:]
        if not self.pause or self.pos - self.pause[0] >= WINDOW or self.pos - self.last <= WINDOW:
            return None
        ids = self.vocab.template(self.item, self.count)
        if self.pos + len(ids) >= MAX_TOKENS:
            self.done = True
            return None
        event = {"at": self.pos, "pause": self.pause[1], "inserted_ids": ids}
        self.count += 1
        self.last = self.pos
        self.pos += len(ids)
        self.tail = ""
        self.pause = None
        return event


def first_event(ids, vocab, item):
    controller = Controller(vocab, item)
    for token in ids:
        event = controller.observe(token)
        if event is not None or controller.done:
            return event
    return None


def verify_trace(ids, vocab, item):
    controller = Controller(vocab, item)
    events = []
    index = 0
    while index < len(ids):
        event = controller.observe(ids[index])
        index += 1
        if event is not None:
            inserted = event["inserted_ids"]
            if list(ids[index:index + len(inserted)]) != inserted:
                raise ValueError(f"Lookback insertion not found for item {item} at {index}")
            events.append(event)
            index += len(inserted)
        if controller.done or controller.count >= MAX_EVENTS:
            break
    return events
