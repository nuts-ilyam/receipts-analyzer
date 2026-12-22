import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from bs4 import BeautifulSoup
from receipts.normalization import normalize_product_name


@dataclass
class Item:
    raw_name: str
    quantity: Decimal
    unit_price: Decimal
    total_item_price: Decimal
    norm_name: str


@dataclass
class ParsedReceipt:
    store: str
    address: str
    purchase_datetime: datetime
    total: Decimal
    items: list[Item]
    fiscal_drive_number: str
    fiscal_document_number: int
    fiscal_sign: str


class Parser:
    def __init__(self, html):
        self.soup = BeautifulSoup(html, "html.parser")

    def _get_text(self) -> str:
        return self.soup.get_text(" ", strip=True)

    def _get_store_name(self):
        return "Default Store"

    def _get_store_address(self):
        return "Default address"

    def _get_receipt_items(self) -> list[Item]:
        pass

    def _get_total(self) -> Decimal:
        pass

    def _get_purchase_datetime(self) -> datetime:
        pass

    def _get_fiscal_drive_number(self) -> str:
        return self._extract_fiscal_value(
            r"(?<!\w)ФН\s*[:№]?\s*#?\s*([0-9]{16})(?![0-9])"
        )

    def _get_fiscal_document_number(self) -> int:
        return int(self._extract_fiscal_value(
            r"(?<!\w)ФД\s*[:№]?\s*#?\s*([0-9]+)(?![0-9])"
        ))

    def _get_fiscal_sign(self) -> str:
        return self._extract_fiscal_value(
            r"(?<!\w)ФПД?\s*[:№]?\s*#?\s*([0-9]+)(?![0-9])"
        )

    def _extract_fiscal_value(self, pattern: str) -> str:
        """Extract a unique fiscal identifier from receipt text."""
        matches = set(re.findall(
            pattern,
            self._get_text(),
            flags=re.IGNORECASE,
        ))

        if len(matches) != 1:
            raise ValueError("Missing or ambiguous fiscal identifier")

        return matches.pop()

    def get_parsed_receipt(self):

        return ParsedReceipt(
            store=self._get_store_name(),
            address=self._get_store_address(),
            purchase_datetime=self._get_purchase_datetime(),
            total=self._get_total(),
            items=self._get_receipt_items(),
            fiscal_drive_number=self._get_fiscal_drive_number(),
            fiscal_document_number=self._get_fiscal_document_number(),
            fiscal_sign=self._get_fiscal_sign(),
        )


class LentaParser(Parser):

    def _get_store_name(self) -> str:
        return "Lenta"

    def _get_purchase_datetime(self) -> datetime:
        text = self._get_text()
        match = re.search(
            r"КАССОВЫЙ ЧЕК №:\s*\d+\s+"
            r"(\d{2}\.\d{2}\.\d{2}\s+\d{2}:\d{2})",
            text,
        )

        if not match:
            return None

        return datetime.strptime(
            match.group(1),
            "%d.%m.%y %H:%M",
        )

    def _get_total(self) -> Decimal:
        text = self._get_text()
        match = re.search(r"ИТОГО: (\d+(?:\.\d+)?)", text)
        if not match:
            return None
        return Decimal(match.group(1))

    def _get_receipt_items(self) -> list[Item]:
        items = []

        for hr in self.soup.find_all("hr"):
            block = hr.find_parent("div")

            if not block:
                continue

            tables = block.find_all("table", recursive=False)

            if len(tables) < 2:
                continue

            # Первая таблица блока содержит название
            name = tables[0].get_text(" ", strip=True)

            # Ищем таблицу с quantity x unit_price | total
            for table in tables[1:]:
                cells = table.find_all("td", recursive=True)

                if len(cells) != 2:
                    continue

                left = cells[0].get_text(" ", strip=True)
                right = cells[1].get_text(" ", strip=True)

                match = re.fullmatch(
                    r"(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)",
                    left,
                )

                if not match:
                    continue

                items.append(Item(raw_name=name,
                                  quantity=Decimal(match.group(1)),
                                  unit_price=Decimal(match.group(2)),
                                  total_item_price=Decimal(right),
                                  norm_name=normalize_product_name(name)))

                break

        return items


class MagnitParser(Parser):
    def _get_store_name(self) -> str:
        return "Magnit"

    def _get_purchase_datetime(self) -> datetime | None:

        rows = self.soup.find_all("tr")
        for row in rows:
            text = row.get_text(" ", strip=True)

            try:
                return datetime.strptime(
                    text,
                    "%d.%m.%Y %H:%M",
                )
            except ValueError:
                continue

        return None

    def _get_store_address(self):
        return "Magnit address"

    def _get_total(self) -> Decimal:
        # same as for Lenta
        text = self._get_text()
        match = re.search(r"ИТОГО: (\d+(?:\.\d+)?)", text)
        if not match:
            return None
        return Decimal(match.group(1))


    def _get_receipt_items(self) -> list[Item]:

        products = []

        for row in self.soup.find_all("tr"):
            cells = row.find_all("td", recursive=False)

            if len(cells) != 4:
                continue

            values = [
                cell.get_text(" ", strip=True)
                for cell in cells
            ]

            name, quantity, unit_price, total = values

            try:
                quantity = Decimal(quantity)
                unit_price = Decimal(unit_price)
                total = Decimal(total)
            except Exception:
                continue

            products.append(Item(raw_name=name,
                                 quantity=quantity,
                                 unit_price=unit_price,
                                 total_item_price=total,
                                 norm_name=normalize_product_name(name)))

        return products


class VkusvillParser(Parser):
    def _get_store_name(self) -> str:
        return "Vkusvill"

    def _get_total(self) -> Decimal | None:
        #the same --> need to refactor (input total pattern )
        text = self._get_text()

        match = re.search(r"ИТОГ (\d+(?:\.\d+)?)", text)
        if not match:
            return None
        return Decimal(match.group(1))

    def _get_purchase_datetime(self) -> datetime:
        text = self._get_text()
        match = re.search(
            r"ДАТА ВЫДАЧИ (\d{2}\.\d{2}\.\d{2}\s+\d{2}:\d{2})",
            text,
        )

        if not match:
            return None

        return datetime.strptime(
            match.group(1),
            "%d.%m.%y %H:%M",
        )

    def _get_receipt_items(self) -> list[Item]:
        products = []

        # В чеке название товара находится внутри <b>.
        for element in self.soup.find_all("b"):
            name = element.get_text(" ", strip=True)

            # Ищем строку таблицы, содержащую название и цены.
            row = element.find_parent("tr")
            if not row:
                continue

            row_text = row.get_text(" ", strip=True)

            # В товарной строке цена указана в формате:
            # количество X цена за единицу.
            price_match = re.search(
                r"(?<![\d.,])"
                r"(\d+(?:[.,]\d+)?)\s*[xх×]\s*"
                r"(\d+(?:[.,]\d+)?)",
                row_text,
                flags=re.IGNORECASE,
            )

            # Отсекаем заголовки и служебные элементы.
            if not price_match:
                continue

 # need refactoring
            quantity = price_match.group(1)
            if "," in quantity:
                quantity = quantity.replace(",", ".")

            quantity = Decimal(quantity)
            unit_price = Decimal(price_match.group(2))

            total_match = re.search(
                r"=\s*(\d+(?:[.,]\d+)?)",
                row_text,
            )

            if total_match:
                total = Decimal(
                    total_match.group(1)
                )
            else:
                total = quantity * unit_price

            # Убираем служебную маркировку и единицу учета
            # из конца названия, сохраняя остальные характеристики.
            name = re.sub(r"^\[M\]\s*", "", name)
            name = re.sub(
                r"\s*,\s*шт\.?\s*$",
                "",
                name,
                flags=re.IGNORECASE,
            ).strip()


            products.append(Item(raw_name=name,
                                 quantity=quantity,
                                 unit_price=unit_price,
                                 total_item_price=total,
                                 norm_name=normalize_product_name(name)))

        return products


class VkusvillOfdParser(Parser):
    """Parse Vkusvill receipts issued in the OFD.ru HTML format."""

    MONTHS = (
        "января", "февраля", "марта", "апреля",
        "мая", "июня", "июля", "августа",
        "сентября", "октября", "ноября", "декабря",
    )

    def _get_store_name(self) -> str:
        return "Vkusvill"

    @staticmethod
    def _parse_decimal(value: str) -> Decimal:
        value = re.sub(r"[\s₽]", "", value)
        return Decimal(value.replace(",", "."))

    def _get_total(self) -> Decimal:
        element = self.soup.select_one("td.ab")

        if element is None:
            raise ValueError("Receipt total not found")

        return self._parse_decimal(element.get_text("", strip=True))

    def _get_purchase_datetime(self) -> datetime:
        element = self.soup.select_one("td.vv.vz")

        if element is None:
            raise ValueError("Purchase datetime not found")

        match = re.fullmatch(
            r"(\d{1,2})\s+([а-яё]+)\s+(\d{4}),\s+(\d{2}):(\d{2})",
            element.get_text(" ", strip=True),
            flags=re.IGNORECASE,
        )

        if not match:
            raise ValueError("Invalid purchase datetime format")

        day, month, year, hour, minute = match.groups()

        return datetime(
            int(year),
            self.MONTHS.index(month.lower()) + 1,
            int(day),
            int(hour),
            int(minute),
        )

    def _get_receipt_items(self) -> list[Item]:
        items = []

        for element in self.soup.select("td.it.in"):
            name = element.get_text(" ", strip=True)

            name_row = element.find_parent("tr")
            price_row = name_row.find_next_sibling("tr")

            if price_row is None:
                raise ValueError(f"Price row missing for {name}")

            details = price_row.select_one("td.id")
            total = price_row.select_one("td.iv")

            if details is None or total is None:
                raise ValueError(f"Price details missing for {name}")

            match = re.fullmatch(
                r"(\d+(?:[.,]\d+)?)\s*[^\d×]*×\s*"
                r"(\d+(?:[.,]\d+)?)\s*₽",
                details.get_text(" ", strip=True),
            )

            if not match:
                raise ValueError(f"Invalid quantity or price for {name}")

            items.append(Item(
                raw_name=name,
                norm_name=normalize_product_name(name),
                quantity=self._parse_decimal(match.group(1)),
                unit_price=self._parse_decimal(match.group(2)),
                total_item_price=self._parse_decimal(
                    total.get_text(" ", strip=True)
                ),
            ))

        if not items:
            raise ValueError("No receipt items found")

        return items

class X5Parser(Parser):
    """Parse electronic receipts from X5 Group retail stores."""

    PRICE_PATTERN = re.compile(
        r"(\d+(?:[.,]\d+)?)\s*[*×xх]\s*"
        r"(\d+(?:[.,]\d+)?)\s*[^\d=]*=\s*"
        r"(\d+(?:[.,]\d+)?)"
    )

    def __init__(self, html: str, store_name: str):
        super().__init__(html)
        self.store_name = store_name

    def _get_rows(self) -> list[tuple[str, str]]:
        rows = []
        for row in self.soup.find_all("tr"):
            if row.find("tr"):
                continue

            cells = row.find_all("td", recursive=False)

            if len(cells) == 2:
                rows.append(tuple(
                    cell.get_text(" ", strip=True)
                    for cell in cells
                ))
        return rows

    def _get_field(self, label: str) -> str:
        values = {
            value
            for key, value in self._get_rows()
            if key.casefold() == label.casefold()
        }

        if len(values) != 1 or not next(iter(values)):
            raise ValueError(f"Missing or ambiguous field: {label}")

        return next(iter(values))

    def _get_store_name(self) -> str:
        return self.store_name

    def _get_store_address(self) -> str:
        for row in self.soup.find_all("tr"):
            if row.find("tr"):
                continue

            name = row.get_text(" ", strip=True)
            name = name.casefold().replace("ё", "е")

            if "агроторг" not in name and "перекресток" not in name:
                continue

            for sibling in row.find_next_siblings("tr"):
                address = sibling.get_text(" ", strip=True)

                if address:
                    return address

        raise ValueError("Store address not found")

    @staticmethod
    def _parse_decimal(value: str) -> Decimal:
        return Decimal(value.replace(",", "."))

    def _get_purchase_datetime(self) -> datetime:
        value = self._get_field("Дата | Время")
        value = re.sub(r"\s*\|\s*", " ", value)

        return datetime.strptime(value, "%d.%m.%Y %H:%M")

    def _get_total(self) -> Decimal:
        return self._parse_decimal(self._get_field("Итог"))

    def _get_fiscal_drive_number(self) -> str:
        return self._get_field("ФН")

    def _get_fiscal_document_number(self) -> int:
        return int(self._get_field("ФД"))

    def _get_fiscal_sign(self) -> str:
        return self._get_field("ФПД")

    def _get_receipt_items(self) -> list[Item]:
        items = []
        name = None

        for label, value in self._get_rows():
            if re.fullmatch(r"\d+\s*\.", label):
                if name is not None:
                    raise ValueError("Missing price row")

                name = re.sub(r"^\[[МM][+-]?\]\s*", "", value)

            elif label.casefold() == "цена * кол":
                match = self.PRICE_PATTERN.fullmatch(value)

                if name is None or match is None:
                    raise ValueError("Invalid item price row")

                price, quantity, total = map(
                    self._parse_decimal,
                    match.groups(),
                )

                items.append(Item(
                    raw_name=name,
                    norm_name=normalize_product_name(name),
                    quantity=quantity,
                    unit_price=price,
                    total_item_price=total,
                ))

                name = None

        if name is not None or not items:
            raise ValueError("Incomplete receipt items")

        return items
