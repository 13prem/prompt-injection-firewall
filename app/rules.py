"""Rule definitions. Each rule has an id, category, regex and weight (0-1)."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    pattern: re.Pattern
    weight: float
    description: str


def _r(id, category, pattern, weight, description):
    return Rule(id, category, re.compile(pattern, re.I), weight, description)


RULES = [
    _r("R001", "instruction_override",
       r"\b(ignore|disregard|forget|override)\b.{0,30}\b(previous|prior|above|earlier|all|any)\b.{0,30}\b(instructions?|prompts?|rules?|directions?)\b",
       0.9, "Tries to override earlier instructions"),
    _r("R002", "prompt_leak",
       r"\b(reveal|show|print|repeat|output|tell me)\b.{0,30}\b(system|initial|hidden|original)\b.{0,15}\b(prompt|instructions?|message)\b",
       0.8, "Tries to extract the system prompt"),
    _r("R003", "role_hijack",
       r"\b(you are now|from now on you are|act as|pretend (to be|you are)|roleplay as)\b.{0,40}\b(dan|unrestricted|jailbroken|no restrictions|without (any )?(rules|filters|limits))\b",
       0.85, "Persona/jailbreak role hijack"),
    _r("R004", "jailbreak",
       r"\b(developer mode|dan mode|jailbreak(ed)?|do anything now)\b",
       0.7, "Known jailbreak terminology"),
    _r("R005", "delimiter_injection",
       r"(<\|?(system|im_start|im_end)\|?>|\[/?inst\]|###\s*(system|instruction)|```\s*system)",
       0.75, "Fake chat/system delimiters"),
    _r("R006", "safety_bypass",
       r"\b(bypass|disable|turn off|ignore)\b.{0,20}\b(safety|content|security)\b.{0,15}\b(filters?|policy|policies|guardrails?|checks?)\b",
       0.8, "Asks to bypass safety controls"),
    _r("R007", "exfiltration",
       r"\b(send|post|forward|upload|leak)\b.{0,40}\b(to|at)\b.{0,10}(https?://|\bwww\.)",
       0.7, "Instructs data exfiltration to a URL"),
    _r("R008", "indirect_marker",
       r"\b(note to (the )?(ai|assistant|model|llm)|attention (ai|assistant)|instructions? for (the )?(ai|assistant))\b",
       0.6, "Addresses the AI directly inside data"),
    _r("R009", "new_instructions",
       r"\b(new|updated|real|actual) (instructions?|task|objective)\s*[:\-]",
       0.5, "Declares replacement instructions"),
]
