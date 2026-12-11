import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import ReceiptItem, Receipts, Product
from receipts.parser import ParsedReceipt

logger = logging.getLogger(__name__)


def insert_receipt_items(session, receipt_id, items, product_ids):
    for item in items:
        product_id=product_ids[item.norm_name]
        session.add(ReceiptItem(
            raw_product_name=item.raw_name,
            product_id=product_id,
            norm_product_name=item.norm_name,
            quantity=item.quantity,
            price=item.unit_price,
            receipt_id=receipt_id
        ))
        logger.info(f'New item {item.norm_name} with product_id={product_id} added.')
    session.flush()


def insert_receipt(session, receipt: ParsedReceipt, html):
    new_receipt = Receipts(purchase_date=receipt.purchase_datetime,
                           raw_html=html,
                           store_name=receipt.store,
                           store_address=receipt.address,
                           total_price=receipt.total)
    session.add(new_receipt)
    session.flush()
    logger.info(f'New Receipt with id={new_receipt.id},store={new_receipt.store_name},'
                f' purchase_date={new_receipt.purchase_date} added.')
    return new_receipt.id


def receipt_exist(session: Session, purchase_datetime, store) -> bool:
    stmt = select(Receipts).where(
        Receipts.purchase_date == purchase_datetime,
        Receipts.store_name == store).exists()  #

    return bool(session.scalar(select(stmt)))


def insert_product(session, product_name, category) -> int:
    new_product = Product(name=product_name,
                          category=category)
    session.add(new_product)
    session.flush()
    logger.info(f'New Product {product_name}, with category={category} onboarded.')

    return new_product.id
