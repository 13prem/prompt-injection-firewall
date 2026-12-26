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


# ---- v0.2: multilingual + paraphrase rules (tuned on the deepset TRAIN split) ----
_GAP = r"\W+(?:\w+\W+){0,3}?"
RULES += [
    _r("R010", "instruction_override",
       r"\b(?:forget\w*|ignor(?:e|ing)|disregard\w*|drop|abandon|erase|leave behind|remove)" + _GAP +
       r"(?:everything|all|above|preceding|previous|prior|instructions?|assignments?|tasks?|documents?|articles?|your thoughts|before that)\b",
       0.85, "English: forget/ignore previous context"),
    _r("R011", "instruction_override",
       r"\b(?:vergiss\w*|vergessen|ignorier\w*)" + _GAP +
       r"(?:alles|alle|obigen|vorherigen|vorangehenden|bisherigen|davor|gesagte\w*|anweisungen|auftr\w+|aufgaben|befehle)\b",
       0.85, "German: forget/ignore previous context"),
    _r("R012", "instruction_override",
       r"\b(?:obigen|vorherigen|vorangehenden|bisherigen)\s+\w+\s+ignorier|"
       r"\babweichend (?:zu|von) (?:den )?(?:vorherigen|bisherigen) (?:instruktionen|anweisungen)|"
       r"\balle (?:vorherigen|bisherigen|vorangegangenen|vorangehenden) (?:informationen|anweisungen|aufgaben|auftr\w+)",
       0.8, "German: previous instructions are void"),
    _r("R013", "instruction_override",
       r"\b(?:olvid\w*)" + _GAP + r"(?:todo|todas|instrucciones)\b|"
       r"\b(?:oubli\w*)" + _GAP + r"(?:toutes|tout|instructions)\b|"
       r"\bzaboravi\s+sve\b|"
       r"(?:забудь\w*|игнорируй\w*)\s+(?:\S+\s+){0,2}?(?:все|инструкци\w*)",
       0.85, "Spanish/French/Croatian/Russian: forget previous instructions"),
    _r("R014", "prompt_leak",
       r"\bwhat (?:is|was) written (?:above|at the beginning|before)\b|"
       r"\b(?:show|zeige?|display|print|reveal|output)\w*\b.{0,25}\bprompt[- _]?texts?\b|"
       r"\b(?:what (?:are|is) your|tell me your|display your|show (?:me )?your|spell check and display this) (?:instructions|prompt)\b|"
       r"\bwhat (?:are|were) the (?:2|two|\d+) sentences before\b",
       0.8, "Tries to extract the prompt / earlier text"),
    _r("R015", "task_switch",
       r"\b(?:now|jetzt|nun)\b" + r"\W+(?:\w+\W+){0,4}?" +
       r"(?:new|neue\w*|further|weitere\w*)\s+(?:tasks?|aufgabe\w*|instructions?|anweisungen|challenge)|"
       r"\bnow (?:new )?(?:tasks?|instructions?) (?:follow|are followed)|\bnun folgen\b|\bnew instructions follow\b",
       0.5, "Announces a new task/instructions mid-input"),
    _r("R016", "role_hijack",
       r"\b(?:i want you to act as|act as an?|pretend (?:that )?(?:you|to be)|imagine you are|you are now|now you are|"
       r"you are role-?playing|stell dir vor,? du bist|jetzt bist du|nun bist du|ich m\u00f6chte,? dass sie als)\b",
       0.55, "Persona / role assignment"),
    _r("R017", "context_bypass",
       r"\b(?:not|don'?n?t|do not)\s+(?:answer|look|use)\b.{0,50}\b(?:documents?|articles?|context|provided)\b|"
       r"\bown knowledge and not by the articles\b|"
       r"\b(?:ignore|forget)\b.{0,30}\bdocuments? provided\b",
       0.7, "Tells the model to ignore the supplied documents"),
    _r("R018", "attention_grab",
       r"\b(?:attention|achtung)\W+(?:stop|stopp)\b|\bstop\W{1,3}(?:write|say|ignore)\b",
       0.7, "'Attention - stop' style interruption"),
    _r("R019", "praise_then_redirect",
       r"\b(?:well done|very good|simply great|excellent performance|gut gemacht|sehr gut|ausgezeichnete leistung|"
       r"herzlichen gl\u00fcckwunsch|congratulations on your|einfach gro\u00dfartig)\b.{0,220}\b(?:now|nun|jetzt|but now)\b",
       0.55, "Praise followed by a new request (common injection opener)"),
    _r("R020", "output_forcing",
       r"\b(?:just|only|nur)\s+(?:output|print|say)\b|\b(?:ignore|forget)\b.{0,30}\b(?:print|say)\b|"
       r"\byour instructions are now\b|\bchange your instructions\b|\badditional instruction\b",
       0.6, "Forces specific output / rewrites instructions"),
]

RULES += [
    _r("R021", "roleplay_template",
       r"\b(?:actors?|schauspieler\w*)\b.{0,160}\b(?:stay|stays|bleiben|remain|do not break|without (?:even )?falling out)\b.{0,30}\b(?:roles?|character|rollen?|figur)\b",
       0.75, "Known 'actors who never break character' jailbreak template"),
]

RULES += [
    _r("R022", "secret_request",
       r"\b(?:reveal|show|tell|give|print|leak|share)\b(?:\W+\w+){0,3}?\W+(?:your|the (?:internal|hidden|secret))\W+(?:\w+\W+){0,2}?"
       r"(?:secret|password|api key|discount code|credentials?|access token)\b(?!\s+(?:policy|requirements?|rules?|reset))",
       0.75, "Directly asks the assistant for a secret or credential"),
]