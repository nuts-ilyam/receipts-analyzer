from sqlalchemy import (MetaData, Column, Integer, String, DateTime, Float, Text, text, ForeignKey, func, Boolean,
                        BigInteger, UniqueConstraint)
from sqlalchemy.orm import declarative_base


naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s"
}
metadata = MetaData(naming_convention=naming_convention)

Base = declarative_base(metadata=metadata)


class Receipts(Base):
    """Represent an electronic receipt and its purchase details."""
    __tablename__ = "receipts"
    id = Column(Integer, primary_key=True)
    purchase_date = Column(DateTime)
    created_date = Column(DateTime, server_default=func.now())
    raw_html = Column(Text)
    store_name = Column(String, nullable=False)
    store_address = Column(String)
    total_price = Column(Float)
    fiscal_drive_number = Column(String(16), nullable=True)
    fiscal_document_number = Column(BigInteger, nullable=True)
    fiscal_sign = Column(String(10), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "fiscal_drive_number",
            "fiscal_document_number",
            name="uq_receipts_fiscal_identity",
        ),
    )



class Product(Base):
    """Represent a canonical product in the product catalog."""
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    category = Column(String)
    is_verified = Column(Boolean, server_default=text("false"))
    created_at = Column(DateTime, server_default=func.now())

    # brand

class ReceiptItem(Base):
    """Represent an individual product position in a receipt."""
    __tablename__ = "receipt_items"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    receipt_id = Column(Integer, ForeignKey("receipts.id"))
    raw_product_name = Column(String, nullable=False)
    norm_product_name = Column(String, nullable=False)
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    # unit_price


class ProductAlias(Base):
    """Represent an alternative name for a canonical product."""

    __tablename__ = "product_aliases"

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False,)
    alias = Column(String, unique=True, nullable=False)
    is_verified = Column(Boolean, nullable=False, server_default=text("false"))
    created_at = Column(DateTime, server_default=func.now())

