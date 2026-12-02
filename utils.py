import re
from typing import List

from imap_tools import MailMessage
from sqlalchemy import select
from sqlalchemy.orm import Session

from llm.product_matching import get_matched_product_id
from ml.utils import get_category
from config import db_session
from db.models import Receipts, ReceiptItem, Product
from parser import LentaParser, MagnitParser, VkusvillParser

TAIL_UNIT_PATTERN = re.compile(
    r"""
    \s*[;,/]\s*                                  # Separator before the tail
    (?:шт|кг)\.?                                 # unit
    \s*$                                         # End of line
    """,
    re.IGNORECASE | re.VERBOSE
)

PACKAGING_PATTERN = re.compile(
    r"""
    (?<![а-яёa-z0-9])                            # Left boundary (not inside the word/number)
    (?:
        пл/ст|                                   
        п/ст|                                    
        п/уп|                                    
        п/у|                                    
        фл/п|                                 
        т/топ|                                  
        пэт|                                  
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
    value = PACKAGING_PATTERN.sub(" ", value)

    #remove ""
    value = re.sub(r"""["'«»„“”]""", "", value)

    # move all measures (kilo, liter, % to the end of string)
    value = reorder_product_measures(value)

    return value.strip()

def get_product_id_dict(db: Session):
    stmt = select(Product.name, Product.id)
    result = db.execute(stmt)
    product_id_dict = {row.name: row.id for row in result}
    return product_id_dict


def get_parser(msg: MailMessage):
    ## need to transform using mailsender attr
    header = msg.subject
    if "Лента" in header:
        parser = LentaParser(msg.html)
    elif "МАГНИТ" in header:
        parser = MagnitParser(msg.html)
    elif "Вкусвилл" in header:
        parser = VkusvillParser(msg.html)
    else:
        return None

    return parser

def run_email_processing(messages: List[MailMessage]):
    counter = 0

    for mes in messages:
        parser = get_parser(mes)

        if parser is None:
            continue

        html = mes.html

        parser_receipt = parser.get_parsed_receipt()
        new_receipt = Receipts(purchase_date=parser_receipt.purchase_datetime,
                               raw_html=html,
                               store_name=parser_receipt.store,
                               store_address=parser_receipt.address,
                               total_price=parser_receipt.total)

        products = parser_receipt.items
        with db_session() as db:

            stmt = select(Receipts).where(Receipts.purchase_date == parser_receipt.purchase_datetime,
                                          Receipts.store_name == parser_receipt.store).exists()  #
            is_exist = db.scalar(select(stmt))

            if not is_exist:
                db.add(new_receipt)
                db.commit()

                product_id_dict = get_product_id_dict(db)

                for product in products:
                    norm_product_name = normalize_product_name(product.name)

                    if norm_product_name in product_id_dict:
                        product_id = product_id_dict[norm_product_name]
                    else:
                        product_id = get_matched_product_id(norm_product_name)
                        if not product_id:

                            new_product = Product(name=norm_product_name,
                                                  category=get_category(norm_product_name))
                            db.add(new_product)
                            db.commit()
                            product_id = new_product.id
                            product_id_dict[norm_product_name] = product_id

                    new_receipt_item = ReceiptItem(
                        raw_product_name=norm_product_name,
                        product_id=product_id,
                        quantity=product.quantity,
                        price=product.total,
                        receipt_id=new_receipt.id,

                    )

                    db.add(new_receipt_item)
                db.commit()

                counter += 1

    return counter
