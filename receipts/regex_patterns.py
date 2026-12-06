import re

BROKEN_SHORT_TAIL_PATTERN = re.compile(r"\(\s*[а-яёa-z]{1,3}\s*$", re.IGNORECASE)

TAIL_UNIT_PATTERN = re.compile(
    r"""
    (?:
        \s*[;,/]\s*                     # Separator before the tail
            (?:шт|кг)\.?                # unit
        |
        \.?\s*[:;]\s*\d+                # ": 24", ":24" 
    )
    \s*$                             # End of line
    """,
    re.IGNORECASE | re.VERBOSE
)

PACKAGING_PATTERN = re.compile(
    r"""
    (?<![а-яёa-z0-9])                            # Left boundary (not inside the word/number)
    (?:
        пл/ст|                                   # пластиковый стакан
        п/ст|                                    # пластиковый стакан
        п/уп|                                    # пластиковая упаковка
        п/у|                                     # 
        д/п|                                     # Дой-пак
        фл/п|                                    # флоу-пак
        т/топ|                                   # tetra-top
        ж[/\\]б|
        пэт|
        к/уп|                                    # картонная упаковка
        к/у|                                     # картонная упаковка
        пл/бут|                                  # пластиковая бутылка
        с\s+кл|                                  # с ключок
        уп                                       
    )
    \.?                                          # Optional . after an abbreviation
    (?![а-яёa-z])                                # Right boundary: disallow letters, allow digits ("st.0.44L")
    """,
    re.IGNORECASE | re.VERBOSE
)
UNIT_MAP = {
    "l": "л",
    "литр": "л",
    "ml": "мл",
    "kg": "кг",
    "g": "г",
    "гр": "г"
}
MEASURE_PATTERN = re.compile(
    r"""
    (?<!\d)(?<!\d[.,])                           # Disallow a digit or "digit + dot/comma" at the beginning (allow "ст.0.44L" and "Молоко1л")
    (?:(?P<mult>\d+)\s*[xх*×]\s*)?               # Optional multiplier (2х, 3*, 4 x)
    (?P<value>\d+(?:[.,]\d+)?)                   # Main number (integer or decimal, using a . or , as a separator)
    \s*                                          # Possible spaces before the unit of measurement
    (?:
    (?P<unit>                                    # Units of measurement (from longest to shortest)
        литров|литра|литр|л|l|
        миллилитров|миллилитра|мл|ml|
        килограмм(?:а|ов)?|кг|kg|
        грамм(?:а|ов)?|гр|г|g|
        %|шт
    )\.?
    (?![а-яёa-z0-9]) 
    |
        (?P<pct>%)  
    ) 
                                    # The % symbol (works even when placed directly against text/numbers)
    """,
    re.IGNORECASE | re.VERBOSE
)
