"""Conservative selection for automatic brief memory. Manual recall stays broader."""
import re
import unicodedata

from hermes_rank import _tokenize
import learn


# Querying by lane, boilerplate or delivery verbs alone should add no context.
_GENERIC = frozenset("""
about add after all also an any apply as at avoid be before best better brief build building
by can change check checks complete create creating deliver design designs do done during each
ensure file files first fix get good have help how if improve in include is it its just keep
last like more must my need next of on only or our output page pass please project put read
review run same set site so some still task test tests than then these they to try update
using want was we what where which while will work working would write your
""".split())
_NEGATIVE = frozenset("never disable remove forbid without hide avoid not".split())
_POLARITY = _NEGATIVE | {"always", "enable", "retain", "allow", "show", "do"}


def _terms(text):
    return {t for t in _tokenize(unicodedata.normalize('NFKC', text))
            if not t.isdecimal() and t not in _GENERIC}


def select(query, lane, *, base, limit=2):
    """Return at most two approved pairs, with no history, paths or source snippets."""
    limit = min(2, limit)
    terms = _terms(query[:4000]) if limit > 0 else set()
    if not terms:
        return []
    # Discard keyword-only matches before they can crowd direct hits out of the shortlist.
    rows = learn._recall(" ".join(sorted(terms)), lane, 5, base=base, direct=True)
    ranked, polarity = [], {}
    for row in rows:
        key, rule, exception = (row.get(k) for k in ("id", "rule", "counterexample"))
        if (row.get("lane") != lane or not isinstance(key, str)
                or not re.fullmatch(r"lesson-[a-f0-9]{20}", key)
                or not all(isinstance(s, str) and 0 < len(s) <= 280 and s == " ".join(s.split())
                           for s in (rule, exception))
                or rule.casefold() == exception.casefold()):
            continue
        # A term found only in a previous task or review is weak evidence for a new brief.
        subject = _terms(rule) - _POLARITY
        hits = subject & terms
        # Long rules often share a stray word with an unrelated task.
        if len(hits) >= (2 if len(subject) >= 8 else 1):
            negative = not _NEGATIVE.isdisjoint(re.findall(r"[^\W_]+", rule.casefold()))
            polarity.setdefault(frozenset(subject), set()).add(negative)
            ranked.append((len(hits), subject, dict(id=key, rule=rule, counterexample=exception)))

    # Prefer direct matches, keeping Hermes rank for ties. Abstain on obvious
    # polarity conflicts with the same subject. This is a lexical heuristic.
    chosen, subjects = [], []
    for _, subject, pair in sorted(ranked, key=lambda item: -item[0]):
        if len(polarity[frozenset(subject)]) > 1:
            continue
        if any(len(subject & seen) >= .8 * len(subject | seen) for seen in subjects):
            continue
        subjects.append(subject)
        chosen.append(pair)
        if len(chosen) == limit:
            break
    return chosen
