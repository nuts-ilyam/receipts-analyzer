import logging
from typing import List

from imap_tools import MailMessage
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.crud import receipt_exist, insert_receipt, insert_receipt_items, insert_product
from llm.product_matching import get_matched_product_id
from ml.utils import get_category
from db.session import db_session
from db.models import Product
from receipts.parser import LentaParser, MagnitParser, VkusvillParser

logger = logging.getLogger(__name__)

def get_parser(msg: MailMessage):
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
    with db_session() as db:
        for message in messages:
            result = process_message(db, message)
            if result:
                counter += 1

    return counter


def get_product_ids_by_name(session: Session, names: List) -> dict:
    stmt = select(Product.name, Product.id).where(Product.name.in_(names))
    existing_products = session.execute(stmt).all()
    return {name: product_id for name, product_id in existing_products}


def resolve_unmatched_product_id(session:Session, unmatched_name):
    product_id = get_matched_product_id(session, unmatched_name)
    if not product_id:
        product_id = create_product(session, unmatched_name)

    return product_id


def process_message(session: Session, message) -> bool:
    parser = get_parser(message)

    if parser is None:
        return False

    parsed_receipt = parser.get_parsed_receipt()
    exist = receipt_exist(session, store=parsed_receipt.store,
                             purchase_datetime=parsed_receipt.purchase_datetime)
    if exist:
        logger.info(f'Receipt with {parsed_receipt.store}, '
                    f' {parsed_receipt.purchase_datetime} already exists.')
        return False

    receipt_id = insert_receipt(session, parsed_receipt, message.html)
    names = [item.norm_name for item in parsed_receipt.items]
    product_ids = get_product_ids_by_name(session, names)
    unmatched_names = names - product_ids.keys()
    for name in unmatched_names:
        product_ids[name] = resolve_unmatched_product_id(session, name)

    insert_receipt_items(session=session, receipt_id=receipt_id,
                         items=parsed_receipt.items, product_ids=product_ids)

    session.commit()
    logger.info(f'All Items commited for receipt_id={receipt_id}')
    return True


def create_product(session, product_name) -> int:
    category = get_category(product_name)
    new_product_id = insert_product(session, product_name, category)
    logger.info(f"""Product='{product_name}' created with id{new_product_id}.""")
    return new_product_id
