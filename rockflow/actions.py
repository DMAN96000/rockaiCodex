"""What each option of an analysis would lead to, read from its wording and recorded with the analysis.

There are four kinds: discuss or clarify, collect evidence, prepare an evaluation, implement a change. The
reading is deliberately conservative. An option is an implementation only when it plainly asks for a change
to the repository; a number, an abstract "fix" or "improve", a method worth trying, a request for data and an
experiment are not that. Anything unclear is a discussion: no button is better than a misleading one.

Support for a change is read from structure when the analysis recorded it: a "basis" on every finding (observed,
inferred or assumed) and a "support" list naming the findings behind each option, which a guided analysis is
asked for (EVIDENCE_INSTRUCTION) and must return. An older record, or an unguided reply without that structure,
has no field that ties an option to its findings, so there support is judged by the smallest rule the field-less
structure allows, from the wording; see unsupported(). Nothing here reads or writes a record.
"""
import re

from .continuity import ASSUMED, EXPERIMENT

DISCUSS, EVIDENCE, EVALUATE, IMPLEMENT = "discuss_or_clarify", "collect_evidence", "prepare_evaluation", "implement_change"
KINDS = (DISCUSS, EVIDENCE, EVALUATE, IMPLEMENT)
BASES = ("observed", "inferred", "assumed")  # A finding's recorded evidence status.

# Engine-owned, appended to a guided analysis's instructions. It asks for the two fields the analysis validator
# then requires of that run, and says nothing about what they permit.
EVIDENCE_INSTRUCTION = (
    "Evidence structure. Give every finding a \"basis\": \"observed\" when you read it in a cited file, \"inferred\" "
    "when it follows from what you read, or \"assumed\" when it is taken as true without evidence in the source. It "
    "must agree with the finding's label. Also return \"support\": one list per option in option order (the "
    "recommendation first, then each alternative), each holding the numbers of the findings that option rests on, "
    "counting findings from 1. Use an empty list for an option that no finding supports."
)

# A file path, a quoted identifier, a call, a snake_case or camelCase name: the option names code. Two lower-case
# letters must come before the capital and two after it, so "pH", "kNN" and "mmHg" are not names.
_CODE = re.compile(r"`[^`]+`|\b[\w./-]+\.(?:py|js|jsx|ts|tsx|sql|json|csv|html?|css|md|ya?ml|toml|ini|cfg|sh|ipynb|java|go|rs|rb|"
                   r"c|cc|cpp|h|hpp|php|kt|swift|scala|txt|xml)\b|\b\w+\(\)|\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b"
                   r"|\b[a-z]{2,}[A-Z][a-z]{2,}\w*\b")
_LEAD = r"^\W*(?:(?:option|recommendation)\s*\d+\s*[:.-]\s*)?"
# An instruction to edit a thing in the repository, as the first word. Its object must be that thing.
_EDIT = re.compile(_LEAD + r"(add|remove|delete|rename|replace|rewrite|refactor|move|extract|introduce|create|write|implement|"
                   r"update|modify|change|fix)\b", re.I)
# A verb that says what the program should do. People do these things too ("store the exports somewhere safe",
# "raise it with the team"), so it is an edit only where the option names code.
_BEHAVE = re.compile(_LEAD + r"(guard|reject|show|display|hide|mark|store|persist|log|warn|raise|document|cover|enforce|"
                     r"require|correct)\b", re.I)
# Where the object of the verb ends: "Add a second reviewer | to check ...", "Add tests | or a script".
_OBJECT_END = re.compile(r"\b(?:to|for|in|on|at|with|from|by|into|onto|so|that|which|when|where|while|if|until|unless|after|"
                         r"before|because|and|or|but|as|of|about|against|over|under|via|per|than)\b|[,;:.()—–]", re.I)
_NOT_AN_ORDER = re.compile(r"^\s*(?:is|are|was|were|be|been|will|would|should|must|can|could|may|might|does|do|did|has|have)\b", re.I)
_NOTHING = re.compile(r"^\s*(?:no|nothing|none|neither|zero|not)\b", re.I)
_DETERMINER = r"(?:a|an|the|some|more|new|another|additional|extra|any|each|every|its|their|this|that|these|those|one|two|\d+)"
# What an edit's object must be, as the last word of it: a thing a repository holds. Words with an everyday or a
# statistical sense as well ("variable", "parameter", "argument", "validation", "method", "error") are not here.
_ARTIFACT = re.compile(r"^(?:functions?|class(?:es)?|modules?|files?|scripts?|columns?|fields?|flags?|config(?:uration)?|"
                       r"settings?|constants?|quer(?:y|ies)|schemas?|migrations?|endpoints?|handlers?|routes?|templates?|"
                       r"checks?|guards?|mappings?|lookups?|branch(?:es)?|conditions?|helpers?|wrappers?|interfaces?|api|cli|"
                       r"commands?|warnings?|exceptions?|imports?|regex(?:es)?|enums?|index(?:es)?|docstrings?|"
                       r"comments?|assertions?|fixtures?)$", re.I)
# "Tests" is a repository thing only as software: "a regression test", "tests". "A placebo test" is a method.
_TESTS = re.compile(r"^(?:" + _DETERMINER + r"\s+)*(?:(?:unit|regression|integration|automated|characteri[sz]ation|smoke|"
                    r"end-to-end|failing|doc)\s+)*tests?(?:\s+(?:cases?|suite|file|module|coverage))?$", re.I)
# "The code", "the logic" and "the implementation" alone name nothing in particular: "fix the code" is abstract.
_GENERIC = re.compile(r"\b(?:code|logic|implementation)\b", re.I)
# Wording that puts a change off, makes it depend on someone, or only says what code could do.
_HEDGE = re.compile(r"\b(?:could|might|may want|would|consider|eventually|later|future|next (?:release|version|iteration|sprint)|"
                    r"at some point|possibly|perhaps|if needed|once (?:it|that|this|the|a)|before (?:changing|deciding)|"
                    r"only (?:when|if|after|once)|until|unless|pending|subject to|sign(?:s|ed)?[- ]off|approv\w+|"
                    r"(?:after|once|when) .{0,40}\b(?:is|are|been) (?:settled|agreed|decided|confirmed))\b", re.I)
_EVALUATE = re.compile(r"\b(?:experiments?|evaluat\w+|pilot\w*|benchmark\w*|back-?test\w*|a/b|trial|(?:held|hold)[- ]out|"
                       r"labell?ed sample|sample of|measure (?:how|whether|the (?:share|rate|accuracy|error|difference|impact|"
                       r"effect|size|number))|compare .{0,60}\b(?:on|against|with|over) the same)\b", re.I)
_EVIDENCE = re.compile(r"\b(?:collect|obtain|gather|supply|request|retrieve|acquire)\b.{0,80}\b(?:labels?|"
                       r"histor(?:y|ies)|records?|data|samples?|exports?|logs?|evidence|lists?|vocabular(?:y|ies)|notes?|"
                       r"examples?|figures|numbers|counts?)\b|\bhuman[- ](?:reviewed|labell?ed|checked)\b"
                       r"|\bnot (?:currently |yet )?in (?:the )?(?:repository|scope)\b"
                       r"|\b(?:missing|absent) (?:\w+ ){0,2}(?:histor(?:y|ies)|data|records?|labels?|evidence)\b"
                       r"|\bconfirm the\b.{0,60}\b(?:vocabular(?:y|ies)|values|list)\b|\bask\b.{0,40}\bfor\b", re.I)
# An evaluation or evidence that the option says to do without: "skip the experiment", "no experiment is needed".
_WITHOUT = re.compile(r"\b(?:no|not|never|without|skip\w*|avoid\w*|drop\w*|cancel\w*|stop\w*|remove|delete|unnecessary|"
                      r"needless|instead of|rather than)\b[^.;:]{0,40}$", re.I)
_DISCUSS = re.compile(r"\b(?:clarif\w+|decid\w+|discuss\w*|agree\w*|define what|confirm with|check with|talk to|consult\w*|"
                      r"whether|challenge|explain)\b|\?\s*$|^\W*(?:should|is|are|does|do|what|which|who|when|why|how|can|"
                      r"could|would)\b|\b(?:keep|leave)\b.{0,30}\b(?:current|existing|as (?:is|it is|they are))\b"
                      r"|\bdo nothing\b|\bno change\b", re.I)
# How an option says that it rests on an assumption, and how it cites its own findings by number.
_ASSUMES = re.compile(r"\b(?:assuming|(?:on|under|given|with) the assumption|if we assume|this assumes|(?:is|are|was|were) assumed|"
                      r"presum(?:ing|ably)|taking (?:it|that) as given)\b", re.I)
_NOT_ASSUMING = re.compile(r"\b(?:instead of|rather than|without|not|never|no longer|stops?|avoids?)\s+(?:\w+\s+){0,2}$", re.I)
_NUMBER = r"#?\s*\d{1,2}"
_CITES = re.compile(r"\bfindings?\s+(" + _NUMBER + r"\b(?:\s*(?:,|and|or|&|to|-|\u2013)\s*" + _NUMBER + r"\b)*)", re.I)
_EARLIER = re.compile(r"\b(?:earlier|previous|prior|original)\s+$", re.I)
_ELSEWHERE = re.compile(r"\s+(?:of|in|from)\s+(?:the\s+|an?\s+|your\s+)?(?:earlier|previous|prior|original|first|last|other|latest)\b",
                        re.I)


def _edit(text):
    """Whether an option plainly orders a change to the repository: an edit whose object is a thing the repository holds."""
    prose = _CODE.sub(" ", text)
    order = _EDIT.search(text)
    behave = None if order else _BEHAVE.search(text)
    verb = order or behave
    if not verb or _HEDGE.search(prose):
        return False
    rest = text[verb.end():]
    if _NOT_AN_ORDER.search(rest) or _NOTHING.search(rest):
        return False  # "Change is not warranted", "Add no new checks": the first word is not an order to edit.
    if _CODE.search(rest):
        return True
    if behave:
        return False
    thing = " ".join(_OBJECT_END.split(rest, 1)[0].split())
    if _TESTS.search(thing):
        return True
    words = [word for word in re.sub(r"^(?:" + _DETERMINER + r"\s+)+", "", thing, flags=re.I).split()
             if not re.fullmatch(r"\w+ly|itself|too|instead|again|now|here|there|first", word, re.I)]
    if not words:
        return False
    if _GENERIC.search(thing):  # With a word that says which: "the grouping logic", "the selected code recommendation".
        return len(words) > 1 and not _TESTS.search(thing)
    return bool(_ARTIFACT.search(words[-1])) and "test" not in words[-1].lower()


def classify(text):
    """The kind an option's wording points at. Unclear wording, and wording that points two ways, is a discussion.

    A detailed option that the reading below leaves a discussion only because its instruction is not the first
    word, or because a tradeoff says "could", is also read for a concrete patch; see _patch().
    """
    if not isinstance(text, str) or not text.strip():
        return DISCUSS
    prose = _CODE.sub(" ", text)  # A function called evaluate() is code, not an evaluation.
    edit = _edit(text)
    for kind, pattern in ((EVALUATE, _EVALUATE), (EVIDENCE, _EVIDENCE)):
        found = pattern.search(prose)
        if found:
            return DISCUSS if edit or _WITHOUT.search(prose[:found.start()]) else kind
    if _DISCUSS.search(prose):
        return DISCUSS
    return IMPLEMENT if edit or _patch(text) else DISCUSS


# A concrete patch. The reading above takes an edit only as the first word, and lets a hedge anywhere ("could" in a
# tradeoff) veto it; a detailed patch often opens with a label and a location ("CODE CHANGE. In panel.py add ...").
# _patch() relaxes only those two vetoes, and only for an option that is a patch in substance. A label grants
# nothing. Every requirement must hold:
#   - a target: a repository file or a function, and code named in an edit order: some sentence, after an optional
#     "Label:" and "In <file>,", orders an edit (add, change, update, extend, ...) whose object is code;
#   - verification: a test file, or tests or an assertion that say what they check;
#   - nothing that the reading above treats as evidence, an evaluation or a discussion, no question, and no word of
#     waiting, deciding, vagueness or acting outside the repository, in any sentence but a plain scope statement
#     ("This does not change the cascade or saved data.", "Schemas are unchanged.");
#   - "could", "would", "might" only outside the edit order, and words of later work only in a labelled tradeoff
#     or qualification.
_FILE = re.compile(r"\b[\w-]+(?:/[\w.-]+)*\.(?:py|js|jsx|ts|tsx|sql|json|csv|html?|css|md|ya?ml|toml|ini|cfg|sh|ipynb|java|go|rs|"
                   r"rb|c|cc|cpp|h|hpp|php|kt|swift|scala|txt|xml)\b")
_FUNCTION = re.compile(r"(?<![\w.])[a-z_]\w{2,}\([^()]{0,80}\)")
_SENTENCES = re.compile(r"(?<=[.!?])\s+|[;\n]+")
_LABEL = re.compile(r"^\W*([A-Za-z][A-Za-z /-]{0,30}):\s+")
_WHERE = re.compile(r"^\W*(?:\d{1,2}[.)]\s*)?(?:(?:in|inside|within|to|for)\s+(?:the\s+)?(?:`[^`]+`|[\w./-]+(?:\([^()]{0,80}\))?)"
                    r"(?:\s+(?:file|module|function|helper|class))?\s*,?\s*){0,2}", re.I)
_ORDER = re.compile(r"(add|remove|delete|rename|replace|rewrite|refactor|move|extract|introduce|create|write|implement|update|"
                    r"modify|change|fix|extend|edit|insert|append|register|wire|guard|reject|show|display|hide|mark|store|"
                    r"persist|log|warn|raise|enforce|require|correct)\b", re.I)
_SPECIFIC_TEST = re.compile(r"(?<![\w/])(?:tests?/[\w/.-]+|test_\w+\.\w+)|(?<!\w)\w+_test\.\w+|(?<!\w)[\w-]+\.(?:test|spec)\.\w+"
                            r"|\bassert\w*|\btests?\b[^.;]{0,80}\b(?:check|cover|verif|expect|fail|pass)\w*", re.I)
_MODAL = re.compile(r"\b(?:could|would|might|may want|possibly|perhaps)\b", re.I)
_LATER = re.compile(r"\b(?:consider|eventually|later|future|next (?:release|version|iteration|sprint)|at some point|if needed)\b", re.I)
_QUALIFIER = re.compile(r"^(?:tradeoffs?|trade-offs?|qualifications?|caveats?|risks?|downsides?|limitations?|notes?)$", re.I)
_REFUSED = (
    # Waiting or deciding.
    re.compile(r"\b(?:decid\w*|decision|agreed|agreement|sign(?:s|ed)?[- ]off|approv\w+|confirm (?:with|that)|confirmation from|"
               r"consult\w*|stakeholders?|product owner|unresolved|undecided|to be (?:decided|determined|confirmed)|tbd|"
               r"(?:open|product|design) questions?|wait\w*|hold (?:it|this|off|the (?:change|patch|merge))|until|unless|"
               r"only (?:when|if|after|once)|once|before (?:merging|changing|deciding|anything|editing|implementing|"
               r"starting)|pending|subject to|talk to|ask\w*|depends? on|beforehand)\b"
               r"|\b(?:read|check|verify|inspect|install|review|render|measure|confirm|find)\b[^.;]{0,60}\bfirst\b"
               r"|^\W*first\b|\bfirst\W*$|\bbefore (?:making|doing|touching|you)\b|\bmake sure\b"
               r"|\b(?:has|have|is|are)(?:n't| not) (?:yet )?(?:chosen|decided|picked|settled|agreed|confirmed|approved|"
               r"finali[sz]ed)\b|\bnot (?:yet )?(?:chosen|picked|settled|finali[sz]ed)\b"
               r"|\bneeds? (?:\w+ )?(?:design|product|ux|legal|business|stakeholder) (?:input|review|sign\w*|approval)\b"
               r"|\b(?:whichever|wherever)\b|\b(?:the other|another|a separate) repositor(?:y|ies)\b"
               r"|\b(?:owner|team|product|designer|stakeholders?|business|someone|they|we)\s+(?:\w+\s+){0,2}"
               r"(?:picks?|chooses?|prefers?|says?)\b", re.I),
    # Evidence from somewhere else.
    re.compile(r"\b(?:collect|obtain|gather|acquire|supply|get|fetch|download|export)\b[^.;]{0,60}\bfrom (?:the |a |an )?"
               r"(?:\w+ ){0,2}(?:team|owner|department|vendor|provider|stakeholders?|business)\b"
               r"|\b(?:research|investigate|find out|look into|survey)\b"
               # An experiment in other words.
               r"|\bprototyp\w*|\bcompar\w*\s+(?:them|both|the (?:two|variants|options|layouts|versions))\b"
               r"|\b(?:both|two) (?:variants|versions|layouts)\b[^.;]{0,40}\b(?:users|people|team)\b"
               r"|\bkeep the (?:better|clearer|best|winner|winning)\b", re.I),
    # Acting outside the repository.
    re.compile(r"\b(?:prod|production|staging|live|external|crm|slack|email\w*|deploy\w*|releas\w*|ship\w*|publish\w*|"
               r"roll\w*\s+(?:it\s+|this\s+)?out|purg\w+|backfill\w*|overwrit\w+|notif(?:y|ies|ied)|migrat\w+|api|https?|"
               r"watch\w*|monitor\w*)\b|\bpush\w*\s+(?:it|this|the (?:change|branch|commit|code)|to (?:main|master|origin|"
               r"remote|prod\w*))\b|\b(?:run|execute|apply)\s+(?:it|this|them|the \w+)\b|\bwarehouse\b"
               r"|\b(?:writ|updat|delet|insert)\w*\s+(?:\w+\s+){0,4}(?:to|into|in)\s+(?:the\s+)?(?:\w+\s+)?(?:database|table|crm)\b"
               r"|\brestart\w*|\bupload\w*|\bcdn\b|\bsend\w*\b[^.;]{0,40}\bto (?:the |a |an )?(?:\w+ ){0,2}(?:team|users?|"
               r"customers?|clients?|owners?|support)\b|\b(?:run|execute)\w*\b[^.;]{0,60}\b(?:on|against|in)\s+(?:the\s+|a\s+)?"
               r"(?:\w+\s+){0,2}(?:server|host|cluster|machine|environment|database|prod\w*)\b",
               re.I),
)
# Vague: not a patch, wherever it is written, code included.
_VAGUE = re.compile(r"\b(?:as (?:appropriate|needed|required|necessary)|somehow|something|whatever|etc|and so on|"
                    r"make (?:it|this|them) better|clean ?up|tidy|todo|fixme|tbd|placeholder)\b", re.I)
# CSS selectors and hyphenated names are code too: ".waiting-summary" is not the word "waiting".
_MARKUP = re.compile(r"(?<![\w.])[.#][A-Za-z][\w-]*|\b[A-Za-z][\w]*(?:-[\w]+)+\b")
# A scope statement: what the patch leaves alone, and nothing else. A contrast ("but", "until") makes it no longer one.
_SCOPE = re.compile(r"^(?:(?:it|this|the (?:patch|change|option|helper|filter))\s+)?(?:does|do|will)\s+not\s+(?:change|touch|"
                    r"alter|modify|affect|write(?:\s+to)?|access|send|deploy|call|need|require|depend\s+on|use)\b[^?]*$"
                    r"|^(?:no|neither)\b[^?]*\b(?:is|are)\s+(?:needed|required|changed|touched|affected)$"
                    r"|^[^?]*\b(?:is|are|stays?|remains?)\s+(?:unchanged|untouched|unaffected|as (?:it is|they are)|not "
                    r"(?:needed|required|changed|touched|affected))$", re.I)
_CONTRAST = re.compile(r"\b(?:but|however|although|though|yet|except|instead|still|until|unless|because|once|after|before|"
                       r"later|first|then)\b|\b(?:and|or)\s+(?:then\s+)?(?:run|deploy|send|push|apply|execute|ship|releas|"
                       r"restart|upload|publish|migrat|backfill|purg|overwrit)\w*", re.I)


def _scope(sentence):
    plain = " ".join(_CODE.sub(" ", sentence).split()).rstrip(".!")
    return bool(_SCOPE.match(plain)) and not _CONTRAST.search(plain)


def _order(sentence):
    """Whether a sentence orders an edit whose object is code: "In panel.py add `badge(item)`", "update build_payload()"."""
    label = _LABEL.match(sentence)
    rest = sentence[label.end():] if label else sentence
    rest = rest[_WHERE.match(rest).end():]
    verb = _ORDER.match(rest)
    if not verb or _HEDGE.search(_CODE.sub(" ", rest)):
        return False
    after = rest[verb.end():]
    if _NOT_AN_ORDER.search(after) or _NOTHING.search(after):
        return False
    # The object of the verb, each piece of code standing as one word so "`badge(item)`" is not cut at its "(".
    codes = [match[0] for match in _CODE.finditer(after)]
    thing = _OBJECT_END.split(_CODE.sub(" \0 ", after), 1)[0]
    named = codes[:thing.count("\0")]
    return any(len(re.sub(r"\W", "", code)) >= 3 and not _FILE.fullmatch(code.strip("`")) for code in named)


def _patch(text):
    """True when an option is a concrete repository patch in substance; see the comment above _FILE."""
    if not (_FILE.search(text) or _FUNCTION.search(text)) or not _SPECIFIC_TEST.search(text):
        return False
    ordered = False
    for sentence in filter(str.strip, _SENTENCES.split(text)):
        if _scope(sentence):
            continue
        label = _LABEL.match(sentence)
        body = sentence[label.end():] if label else sentence
        # The reading's own words, and its rule that a sentence starting "Why", "Should" or "Do" asks, see the
        # sentence with only code masked: "Row-level 'Why grouped' line." starts with "Row-level", not "Why".
        # Hyphenated names and CSS selectors are masked only for the words below (".waiting-summary" is no "wait").
        plain = _CODE.sub(" ", body)
        prose = _MARKUP.sub(" ", plain)
        if ("?" in plain or _VAGUE.search(body) or _EVALUATE.search(plain) or _EVIDENCE.search(plain)
                or _DISCUSS.search(plain) or any(pattern.search(prose) for pattern in _REFUSED)):
            return False
        if _order(sentence):
            ordered = True
        elif _LATER.search(prose) and not (label and _QUALIFIER.match(label[1].strip())):
            return False  # Later work is a qualification only where the option labels it as one.
        elif _HEDGE.search(_MODAL.sub(" ", _LATER.sub(" ", prose))):
            return False  # Any other hedge ("only when", "before deciding") still vetoes.
    return ordered


# A model sometimes lists an option's tradeoff as one more option: "Tradeoff for 2: header summaries ...". Such an
# entry is not an option. It is moved to the tradeoffs, beside the option it names (or, unnumbered, the option it
# follows), before the analysis is recorded.
_TRADEOFF_ENTRY = re.compile(r"^\W*(?:trade[- ]?offs?|downsides?)(?:\s+(?:for|of)\s+(?:option\s+|recommendation\s+|"
                             r"alternative\s+)?#?\s*(\d{1,2}))?(?:\s*:|\s+[\u2013\u2014-])\s+(?=\S)", re.I)


def attach_tradeoffs(analysis):
    """(analysis, moved): the analysis with every alternative that is a tradeoff moved to the tradeoffs.

    moved lists {"listed_as", "option"}: the number the entry was displayed under, and the number of the option it
    now belongs to. An entry that names no option there is, or only itself, is left where it is. The input is not
    changed. A support list that kept one entry per listed option loses the moved entries' places.
    """
    alternatives, tradeoffs = analysis.get("alternatives"), analysis.get("tradeoffs")
    # Only a reply of the expected shape: anything else is left for the validator to refuse, as before.
    if (not isinstance(alternatives, list) or not alternatives or len(alternatives) > 8 or not isinstance(tradeoffs, list)
            or not all(isinstance(text, str) for text in alternatives + tradeoffs)
            or not isinstance(analysis.get("recommendation"), str)):
        return analysis, []
    listed = [analysis.get("recommendation"), *alternatives]
    entries = {}
    for number, text in enumerate(listed[1:], 2):
        found = _TRADEOFF_ENTRY.match(text) if isinstance(text, str) else None
        if found:
            entries[number] = (int(found[1]) if found[1] is not None else None, text[found.end():].strip())
    targets = {}
    for number, (named, text) in entries.items():
        target = named if named is not None else max((option for option in range(1, number) if option not in entries),
                                                     default=None)
        if target and 1 <= target <= len(listed) and target not in entries and text:
            targets[number] = target
    if not targets:
        return analysis, []
    options = [text for number, text in enumerate(listed, 1) if number not in targets]
    tradeoffs, moved = list(tradeoffs), []
    for number, target in sorted(targets.items(), key=lambda item: item[1]):
        option = target - sum(1 for other in targets if other < target)
        text = entries[number][1]
        if len(tradeoffs) >= option:  # Its option's own tradeoff: the text joins it.
            if text not in tradeoffs[option - 1]:
                tradeoffs[option - 1] = tradeoffs[option - 1].rstrip() + " " + text
        elif len(tradeoffs) == option - 1:
            tradeoffs.append(text)
        else:  # No place in the list is its option's: the option itself carries it.
            options[option - 1] = options[option - 1].rstrip() + " Tradeoff: " + text
        moved.append({"listed_as": number, "option": option})
    result = dict(analysis, recommendation=options[0], alternatives=options[1:], tradeoffs=tradeoffs)
    support = analysis.get("support")
    if isinstance(support, list) and len(support) == len(listed):
        result["support"] = [entry for number, entry in enumerate(support, 1) if number not in targets]
    return result, moved


def open_kind(text):
    """The kind of an open question: a numbered experiment, missing evidence, or something to discuss. Never a change."""
    if isinstance(text, str) and EXPERIMENT.match(text):
        return EVALUATE
    return EVIDENCE if isinstance(text, str) and _EVIDENCE.search(text) else DISCUSS


def structured(analysis):
    """True when an analysis recorded a basis for every finding and the findings behind every option."""
    findings = analysis.get("findings") or []
    support = analysis.get("support")
    return (all(isinstance(finding, dict) and finding.get("basis") in BASES for finding in findings)
            and isinstance(support, list) and len(support) == 1 + len(analysis.get("alternatives", []))
            and all(isinstance(numbers, list) and all(type(number) is int and 1 <= number <= len(findings)
                                                      for number in numbers) for numbers in support))


def evidence(finding):
    """Whether a structured finding is evidence: recorded as observed or inferred, and not labelled as an assumption.

    A label and a basis that disagree are read as the assumption: the conservative of the two.
    """
    return finding.get("basis") in ("observed", "inferred") and not ASSUMED.match(finding["claim"])


def _assumption(finding):
    """A finding labelled as an assumption, or recorded with the basis "assumed", with or without a support list."""
    return bool(ASSUMED.match(finding["claim"])) or finding.get("basis") == "assumed"


def assumed(analysis):
    """The numbers of the findings that are assumptions: by recorded basis when structured, else by label or basis."""
    findings = analysis.get("findings") or []
    if structured(analysis):
        return [number for number, finding in enumerate(findings, 1) if not evidence(finding)]
    return [number for number, finding in enumerate(findings, 1) if _assumption(finding)]


def assumed_only(analysis):
    """True when an assessment has findings and every one of them is an assumption (recorded, or labelled)."""
    findings = analysis.get("findings") or []
    return bool(findings) and len(assumed(analysis)) == len(findings)


def _cited(text, count):
    """The numbers of this assessment's own findings that an option cites: "finding 2", "findings 1-3", "finding 1 or 2"."""
    numbers = set()
    for match in _CITES.finditer(text):
        if _EARLIER.search(text[:match.start()]) or _ELSEWHERE.match(text, match.end()):
            continue  # "The earlier finding 2" and "finding 2 of the earlier answer" belong to another answer.
        values, span = [], False
        for part in re.findall(r"\d{1,2}|to|-|–", match[1].lower()):
            if not part.isdigit():
                span = True
                continue
            value = int(part)
            numbers.update(range(values[-1], value + 1) if span and values else [value])
            values.append(value)
            span = False
    return {number for number in numbers if 1 <= number <= count}  # A number it does not have is another answer's.


def unsupported(analysis, number=None):
    """Why an analysis, or its option `number`, may not seed a change. "" when it may.

    An assumption is not evidence. An analysis whose findings are all assumptions supports nothing.

    When the analysis recorded its structure, that alone decides: option `number` is supported only when the
    findings its support list names include one recorded as observed or inferred. Its wording plays no part.

    An older record, or a reply without that structure, does not say which finding backs which option, so only
    what the option itself states is used: it is refused when the findings it cites by number are all
    assumptions, or when it is worded as resting on an assumption and cites no other finding. Neither rule
    applies to an assessment that labels no assumption: there "assuming" is an ordinary word and a finding
    without a label counts as before.
    """
    findings = analysis.get("findings") or []
    if not findings:
        return "The assessment recorded no supported findings to implement."
    advice = " Ask what evidence would support it, or describe the change you want directly."
    options = [analysis["recommendation"], *analysis.get("alternatives", [])]
    if structured(analysis):
        backed = {position for position, finding in enumerate(findings, 1) if evidence(finding)}
        if not backed:
            return ("Every finding in that assessment is recorded as an assumption, and an assumption is not evidence for "
                    "a change." + advice)
        if type(number) is int and 1 <= number <= len(options):
            behind = set(analysis["support"][number - 1])
            if not behind:
                return f"Recommendation {number} is supported by no finding of that assessment." + advice
            if not behind & backed:
                return (f"Recommendation {number} rests only on findings recorded as assumptions, and an assumption is not "
                        "evidence for a change." + advice)
        return ""
    backed = {position for position, finding in enumerate(findings, 1) if not _assumption(finding)}
    if not backed:
        return ("Every finding in that assessment is labelled as an assumption, and an assumption is not evidence for a "
                "change." + advice)
    if type(number) is int and 1 <= number <= len(options) and len(backed) < len(findings):
        text = options[number - 1]
        cited = _cited(text, len(findings))
        if cited and not cited & backed:
            return (f"Recommendation {number} cites only findings that are labelled as assumptions, and an assumption is "
                    "not evidence for a change." + advice)
        stated = ASSUMED.match(text) or any(not _NOT_ASSUMING.search(text[:match.start()]) for match in _ASSUMES.finditer(text))
        if stated and not cited:
            return (f"Recommendation {number} is worded as resting on an assumption and cites no finding that was read "
                    "from the source, and an assumption is not evidence for a change." + advice)
    return ""


def next_actions(analysis):
    """{"options", "open_questions"}: the kind of every option and open question of a completed analysis.

    An option worded as a change is still a discussion when the analysis does not support it.
    """
    options = [analysis["recommendation"], *analysis.get("alternatives", [])]
    kinds = []
    for number, text in enumerate(options, 1):
        kind = classify(text)
        kinds.append(DISCUSS if kind == IMPLEMENT and unsupported(analysis, number) else kind)
    return {"options": kinds, "open_questions": [open_kind(text) for text in analysis.get("open_questions", [])]}


def of(run):
    """The kinds for a recorded analysis: as recorded when it finished, else read from its wording now.

    A record made before kinds were recorded, or one that no longer fits its analysis, is read conservatively
    here every time. Nothing is written back.
    """
    read = next_actions(run["analysis"])
    recorded = run.get("next_actions")
    if isinstance(recorded, dict):
        for field, allowed in (("options", KINDS), ("open_questions", (DISCUSS, EVIDENCE, EVALUATE))):
            kinds = recorded.get(field)
            if isinstance(kinds, list) and len(kinds) == len(read[field]) and all(kind in allowed for kind in kinds):
                read[field] = list(kinds)
    return read
