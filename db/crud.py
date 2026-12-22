import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import ReceiptItem, Receipts, Product, ProductAlias
from receipts.parser import ParsedReceipt, Item

logger = logging.getLogger(__name__)


def insert_receipt_items(
        session:Session,
        receipt_id: int,
        items: list[Item],
        product_ids: dict[str, int]) -> None:
    """Insert receipt items into the current database transaction.

    Args:
        session: Active SQLAlchemy session.
        receipt_id: ID of the associated receipt.
        items: Parsed receipt items.
        product_ids: Mapping of normalized product names to product IDs.

    Raises:
        KeyError: If a normalized product name is missing from product_ids.

    Notes:
        Flushes pending changes. The caller manages the transaction.
    """
    insert_items = []
    for item in items:
        product_id=product_ids[item.norm_name]

        insert_items.append(ReceiptItem(
            raw_product_name=item.raw_name,
            product_id=product_id,
            norm_product_name=item.norm_name,
            quantity=item.quantity,
            price=item.total_item_price,
            receipt_id=receipt_id
        ))
        logger.debug(f'New item {item.norm_name} with product_id={product_id} added.')
    session.add_all(insert_items)
    session.flush()


def insert_receipt(
        session: Session,
        receipt: ParsedReceipt,
        html: str) -> int:
    """Insert a receipt and return its generated ID.

    Args:
        session: Active SQLAlchemy session.
        receipt: Parsed receipt containing purchase details.
        html: Original receipt HTML.

    Returns:
        ID of the inserted receipt.

    Notes:
        Flushes the session to obtain the generated ID.
        Transaction commits are managed by the caller.
    """
    new_receipt = Receipts(purchase_date=receipt.purchase_datetime,
                           raw_html=html,
                           store_name=receipt.store,
                           store_address=receipt.address,
                           total_price=receipt.total,
                           fiscal_drive_number=receipt.fiscal_drive_number,
                           fiscal_document_number=receipt.fiscal_document_number,
                           fiscal_sign=receipt.fiscal_sign,
                           )
    session.add(new_receipt)
    session.flush()
    logger.info(f'New Receipt with id={new_receipt.id},store={new_receipt.store_name},'
                f' purchase_date={new_receipt.purchase_date} added.')
    return new_receipt.id


def receipt_exists(
        session: Session,
        fiscal_drive_number: str,
        fiscal_document_number: int) -> bool:
    """Check whether a receipt exists by its fiscal identifiers.

Args:
    session: Active SQLAlchemy session.
    fiscal_drive_number: Fiscal drive serial number (FN).
    fiscal_document_number: Fiscal document number (FD).

Returns:
    True if a receipt with the given fiscal identifiers exists,
    otherwise False.

Notes:
    Historical receipts with missing fiscal identifiers
    cannot be matched by this lookup.
"""
    stmt = select(Receipts).where(
        Receipts.fiscal_drive_number == fiscal_drive_number,
        Receipts.fiscal_document_number == fiscal_document_number).exists()  #

    return bool(session.scalar(select(stmt)))


def insert_product(
        session: Session,
        product_name: str,
        category: str | None ) -> int:
    """Insert a product into the product catalog.

    Args:
        session: Active SQLAlchemy session.
        product_name: Normalized product name.
        category: Assigned product category, if available.

    Returns:
        ID of the inserted product.

    Notes:
        Flushes the session to obtain the generated ID.
        Transaction commits are managed by the caller.
    """
    new_product = Product(name=product_name,
                          category=category)
    session.add(new_product)
    session.flush()
    logger.info(f'New Product {product_name}, with category={category} onboarded.')

    return new_product.id

def get_product_id_by_alias(session: Session, alias: str) -> int | None:
    """Find a canonical product ID by its normalized alternative name.

    Args:
        session: Active SQLAlchemy session.
        alias: Normalized alternative product name.

    Returns:
        The matching product ID, or None if the alias does not exist.
    """
    stmt = select(ProductAlias.product_id).where(ProductAlias.alias == alias)
    product_id = session.scalar(stmt)
    return product_id
