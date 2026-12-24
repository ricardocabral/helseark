"""Lexical checks for retained clinical quotes, independent of FHIR or storage."""
from dataclasses import dataclass
from decimal import Decimal
import re


_HSPACE = r'[^\S\r\n]'
_SUPERSCRIPT = '⁰¹²³⁴⁵⁶⁷⁸⁹'
_EXPONENT_TRANSLATION = str.maketrans(_SUPERSCRIPT + '⁺⁻−', '0123456789+--')
_COMPARATORS = {'≤': '<=', '≥': '>='}
_QUANTITY = re.compile(
    rf'(?P<comparator><=|>=|[<>≤≥])?{_HSPACE}*'
    r'(?P<mantissa>[+−-]?[0-9][0-9.,]*)'
    r'(?:[eE](?P<exponent>[+−-]?[0-9]+)'
    rf'|{_HSPACE}*[xX×]{_HSPACE}*10'
    rf'(?:\^(?P<power>[+−-]?[0-9]+)|(?P<superscript>[⁺⁻]?[{_SUPERSCRIPT}]+)))?'
)
_MANTISSAS = {
    'decimal-comma-v1': re.compile(r'[+−-]?[0-9]+(?:,[0-9]+)?'),
    'decimal-point-v1': re.compile(r'[+−-]?[0-9]+(?:\.[0-9]+)?'),
    'decimal-comma-grouped-v1': re.compile(r'[+−-]?(?:[1-9][0-9]{0,2}(?:\.[0-9]{3})+|[0-9]+)(?:,[0-9]+)?'),
}
QUANTITY_RULES = frozenset(_MANTISSAS)
_AMBIGUOUS_POINT = re.compile(r'[+−-]?[1-9][0-9]{0,2}\.[0-9]{3}')
_UNIT_START = re.compile(r'[^\W\d_]|[/(\[%°#]')
_EXTRA_NUMBER = re.compile(rf'(?<!\w)(?:[xX×]{_HSPACE}*)?[\d{_SUPERSCRIPT}]')
# Printed collection and area denominators can contain numbers. Require an
# attached unit numerator so a bare result such as 120/80 is still ambiguous.
_UNIT_DENOMINATOR = re.compile(rf'(?<=\w)/[0-9]+(?:[.,][0-9]+)?{_HSPACE}*(?:h|m[²2])(?!\w)')
_INCOMPLETE_EXPONENT = re.compile(r'[eE](?=\d|\W|$)')

_SOURCE_CLOCK = re.compile(
    r'(?<!\w)(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{1,2}/[0-9]{1,2}/[0-9]{4})'
    rf'(?:[Tt]|{_HSPACE}+(?:(?:às|[-–]){_HSPACE}+)?)'
    r'(?:[01]?[0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9](?:[.,][0-9]+)?)?(?![0-9:])'
    rf'(?P<offset>{_HSPACE}*(?:Z(?!\w)|[+−-](?:(?:0[0-9]|1[0-3]):?[0-5][0-9]|14:?00)(?![\w:])))?',
    re.IGNORECASE,
)


@dataclass(frozen=True)
class QuantityToken:
    """A parsed decimal, FHIR comparator and verbatim unit (empty if absent)."""

    value: Decimal
    comparator: str | None
    unit: str

    def matches_value(self, value: object) -> bool:
        """Require the numeric value and its fractional scale in fixed notation."""
        if type(value) not in (int, Decimal) or value != self.value:
            return False
        return min(0, Decimal(value).as_tuple().exponent) == min(0, self.value.as_tuple().exponent)


def parse_quantity(quote: str, rule: str | None = None) -> QuantityToken | None:
    """Read one complete, optionally compared quantity with an optional printed unit.

    An explicit rule declares the decimal and grouping syntax. Without one,
    accept integers and dot decimals that cannot also be dot-grouped integers.
    Scientific exponents can use E notation or multiplication by a power of ten.
    Ambiguous, malformed or unsupported quotes return None.
    """
    syntax = _MANTISSAS.get('decimal-point-v1' if rule is None else rule)
    if syntax is None:
        return None
    quote = quote.strip()
    match = _QUANTITY.match(quote)
    if match is None or match.end() > 1024:
        return None
    mantissa = match['mantissa']
    if not syntax.fullmatch(mantissa) or (rule is None and _AMBIGUOUS_POINT.fullmatch(mantissa)):
        return None

    tail = quote[match.end():]
    unit = tail.strip()
    if unit and (not _UNIT_START.match(unit) or _EXTRA_NUMBER.search(_UNIT_DENOMINATOR.sub('', unit))
                 or _INCOMPLETE_EXPONENT.match(unit) or '\n' in tail or '\r' in tail):
        return None
    if rule == 'decimal-comma-grouped-v1':
        mantissa = mantissa.replace('.', '')
    mantissa = mantissa.replace(',', '.').replace('−', '-')
    exponent_text = (match['exponent'] or match['power'] or match['superscript'] or '0')
    exponent_text = exponent_text.translate(_EXPONENT_TRANSLATION)
    exponent_digits = exponent_text.lstrip('+-').lstrip('0') or '0'
    if len(exponent_digits) > 3:
        return None
    exponent = int(exponent_digits) * (-1 if exponent_text.startswith('-') else 1)
    if abs(exponent) > 128:
        return None
    comparator = match['comparator']
    return QuantityToken(Decimal(f'{mantissa}e{exponent}'), _COMPARATORS.get(comparator, comparator), unit)


def contains_quantity(text: str, quote: str) -> bool:
    """Find a whole numeric quote in page text without losing a sign or comparator."""
    if not quote:
        return False
    start = text.find(quote)
    while start != -1:
        end = start + len(quote)
        left = start
        while left and text[left - 1] in ' \t\u00a0\u202f':
            left -= 1
        if (not (left and text[left - 1] in '<>≤≥=+−-')
                and not (start and (text[start - 1].isalnum() or text[start - 1] in '.,/^'))
                and not (end < len(text) and (text[end].isalnum() or text[end] in '.,/%^'))):
            return True
        start = text.find(quote, end)
    return False


def has_local_clock(quote: str) -> bool:
    """Identify ISO or Brazilian date and clock pairs without an explicit offset."""
    return any(match['offset'] is None for match in _SOURCE_CLOCK.finditer(quote))
