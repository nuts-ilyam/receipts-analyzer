import re

from receipts.normalization_patterns import UNIT_MAP, MEASURE_PATTERN, TAIL_UNIT_PATTERN, BROKEN_SHORT_TAIL_PATTERN, \
    PACKAGING_PATTERN


def reorder_product_measures(product_name: str):
    """
      Extracts weight, volume, quantity, and percentage measures from a product name,
      normalizes their units, and moves them to the end of the string.

      Args:
          product_name: Raw product title (e.g., "Молоко 3,2% 1л.").

      Returns:
          Cleaned product title with standardized measures appended at the end.
          Returns the normalized title as-is if no measures are found.

      Examples:
        reorder_product_measures("Сок 3х200мл яблочный")
          'Сок яблочный 3 x 200 мл'
      """
    extracted_weights = []

    def extract_and_replace(match):
        """Extracts and normalizes a detected weight/volume measurement,
        stores it in `extracted_weights`, and replaces the match in the text with a space."""
        mult = match.group("mult")
        value = match.group("value").replace(",", ".")  # convert 2,5 -> 2,5
        raw_unit  = (match.group("unit") or match.group("pct")).lower()

        unit = UNIT_MAP.get(raw_unit, raw_unit)

        measure = f"{value} {unit}"
        if mult:
            measure = f"{mult} x {measure}"

        extracted_weights.append(measure)
        return " "

    modified_text = MEASURE_PATTERN.sub(extract_and_replace, product_name)

    # remove double spaces that could appear after replacing with " "
    modified_text = " ".join(modified_text.split())
    if not extracted_weights:
        return modified_text

    measures = " ".join(extracted_weights)
    return f"{modified_text} {measures}".strip()


def normalize_product_name(value: str) -> str:
    """
       Performs full normalization of a product name for matching and deduplication.

       Applies the following transformations sequentially:
       1. Converts text to lowercase, replaces 'ё' with 'е',
       removes all types of quotation marks and trims surrounding whitespace.
       2. Strips trailing accounting units (e.g., "; шт.", "; уп.").
       3. Removes unnecessary packaging type markers (e.g., "пэт", "п/уп").
       4. Extracts, standardizes, and moves all measures (weight, volume, %) to the end.

       Args:
           value: Raw product name.

       Returns:
           Cleaned and standardized product name.

       Examples:
       """

    value = value.lower().replace("ё", "е")
    value = TAIL_UNIT_PATTERN.sub("", value)

    value = BROKEN_SHORT_TAIL_PATTERN.sub("", value)
    value = re.sub(r"[()]", " ", value)

    value = PACKAGING_PATTERN.sub(" ", value)

    # move all measures (kilo, liter, % to the end of string)
    value = reorder_product_measures(value)

    #remove ""
    value = re.sub(r"""["'«»„“”,]""", "", value)

    return value.strip()
