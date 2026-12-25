from collections import defaultdict
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field, field_validator, model_validator


class StudioName(str, Enum):
    INNENSTADT = "Innenstadt"
    EIMSBUETTEL = "Eimsbüttel"
    WANDSBEK = "Wandsbek"

    def __str__(self) -> str:
        return self.value


class ProductName(str, Enum):
    NITRILHANDSCHUHE_M = "Nitrilhandschuhe M"
    TAPE = "Tape"
    KOCHSALZLOESUNG = "Kochsalzlösung"

    def __str__(self) -> str:
        return self.value


class UnitType(str, Enum):
    PACKUNG = "Packung"
    ROLLE = "Rolle"
    FLASCHE = "Flasche"
    STUCK = "Stück"
    KARTON = "Karton"

    def __str__(self) -> str:
        return self.value


# Strict mapping of valid units per catalog product
ALLOWED_UNITS_PER_PRODUCT: Dict[ProductName, Set[UnitType]] = {
    ProductName.NITRILHANDSCHUHE_M: {UnitType.PACKUNG, UnitType.KARTON},
    ProductName.TAPE: {UnitType.ROLLE, UnitType.PACKUNG},
    ProductName.KOCHSALZLOESUNG: {UnitType.FLASCHE, UnitType.KARTON},
}

# Optional alias/normalization map to catch common variants before rejecting
PRODUCT_ALIASES: Dict[str, ProductName] = {
    "nitrilhandschuhe m": ProductName.NITRILHANDSCHUHE_M,
    "nitril handschuhe m": ProductName.NITRILHANDSCHUHE_M,
    "tape": ProductName.TAPE,
    "kochsalzlösung": ProductName.KOCHSALZLOESUNG,
    "nacl": ProductName.KOCHSALZLOESUNG,
    "nacl+h2o": ProductName.KOCHSALZLOESUNG,
}

UNIT_ALIASES: Dict[str, UnitType] = {
    "packung": UnitType.PACKUNG,
    "packungen": UnitType.PACKUNG,
    "pkg": UnitType.PACKUNG,
    "rolle": UnitType.ROLLE,
    "rollen": UnitType.ROLLE,
    "flasche": UnitType.FLASCHE,
    "flaschen": UnitType.FLASCHE,
    "stück": UnitType.STUCK,
    "stk": UnitType.STUCK,
    "karton": UnitType.KARTON,
    "kartons": UnitType.KARTON,
}


class ExtractedItem(BaseModel):
    # Raw fields capture LLM extraction safely without crashing the batch
    studio: str = Field(
        description="Name of the studio, e.g., Innenstadt, Eimsbüttel, Wandsbek"
    )
    item_name: str = Field(
        description="Extracted German product name, e.g., 'Nitrilhandschuhe M', 'Tape', 'Kochsalzlösung'"
    )
    quantity: Optional[int | float] = Field(
        default=None,
        description="Numeric quantity if explicitly stated, otherwise null",
    )
    unit: Optional[str] = Field(
        default=None,
        description="Normalized singular unit if stated (e.g., 'Packung', 'Rolle', 'Flasche'), otherwise null",
    )

    # Normalized & validated fields populated deterministically
    normalized_studio: Optional[StudioName] = Field(default=None, exclude=True)
    normalized_item: Optional[ProductName] = Field(default=None, exclude=True)
    normalized_unit: Optional[UnitType] = Field(default=None, exclude=True)
    is_complete: bool = Field(
        default=False,
        description="True only if studio, product, positive integer quantity, and compatible unit are valid",
    )
    validation_errors: List[str] = Field(
        default_factory=list,
        description="Specific reasons why the order line failed validation",
    )
    clarification_question: Optional[str] = Field(
        default=None,
        description="If is_complete is False, a polite German follow-up question asking the studio to clarify.",
    )

    @field_validator("studio", "item_name", mode="before")
    @classmethod
    def strip_required_strings(cls, v: object) -> str:
        if v is None:
            return ""
        return str(v).strip()

    @field_validator("unit", mode="before")
    @classmethod
    def strip_optional_unit(cls, v: object) -> Optional[str]:
        if v is None:
            return None
        cleaned = str(v).strip()
        return cleaned if cleaned else None

    @model_validator(mode="after")
    def validate_all_edge_cases(self) -> "ExtractedItem":
        errors: List[str] = []

        # 1. Validate Studio
        if not self.studio:
            errors.append("Missing studio name.")
        else:
            studio_match = next(
                (s for s in StudioName if s.value.lower() == self.studio.lower()),
                None,
            )
            if studio_match is None:
                errors.append(f"Unknown studio: '{self.studio}'.")
            else:
                self.normalized_studio = studio_match
                self.studio = studio_match.value

        # 2. Validate Product Name (Catalog check + Alias resolution)
        if not self.item_name:
            errors.append("Missing product name.")
        else:
            item_key = self.item_name.lower()
            matched_product = PRODUCT_ALIASES.get(item_key) or next(
                (p for p in ProductName if p.value.lower() == item_key),
                None,
            )
            if matched_product is None:
                errors.append(f"Unknown product: '{self.item_name}'.")
            else:
                self.normalized_item = matched_product
                self.item_name = matched_product.value

        # 3. Validate Quantity (Missing, boolean trap, float/fractional, zero, negative)
        if self.quantity is None or isinstance(self.quantity, bool):
            errors.append("Missing numeric quantity.")
        elif isinstance(self.quantity, float):
            if not self.quantity.is_integer():
                errors.append(
                    f"Fractional quantity ({self.quantity}) is not allowed; must be a whole number."
                )
            else:
                self.quantity = int(self.quantity)

        if isinstance(self.quantity, int) and not isinstance(self.quantity, bool):
            if self.quantity <= 0:
                errors.append(
                    f"Invalid quantity ({self.quantity}): quantity must be greater than 0."
                )

        # 4. Validate Unit (Missing, unknown unit, or incompatible with the product)
        if self.unit is None:
            errors.append("Missing unit.")
        else:
            unit_key = self.unit.lower()
            matched_unit = UNIT_ALIASES.get(unit_key) or next(
                (u for u in UnitType if u.value.lower() == unit_key),
                None,
            )
            if matched_unit is None:
                errors.append(f"Unknown unit: '{self.unit}'.")
            else:
                self.normalized_unit = matched_unit
                self.unit = matched_unit.value

                if self.normalized_item is not None:
                    allowed_units = ALLOWED_UNITS_PER_PRODUCT.get(
                        self.normalized_item, set()
                    )
                    if matched_unit not in allowed_units:
                        allowed_str = ", ".join(sorted(u.value for u in allowed_units))
                        errors.append(
                            f"Incompatible unit '{matched_unit.value}' for '{self.normalized_item.value}' "
                            f"(allowed: {allowed_str})."
                        )

        # 5. Finalize completeness & deterministic clarification fallback
        self.validation_errors = errors
        self.is_complete = len(errors) == 0

        if self.is_complete:
            # Clear stale LLM clarification questions if item passed validation
            self.clarification_question = None
        elif not self.clarification_question:
            studio_label = self.studio if self.studio else "Team"
            item_label = self.item_name if self.item_name else "unbekannter Artikel"
            reasons = "; ".join(errors)
            self.clarification_question = (
                f"Hallo {studio_label}, bei eurer Bestellung für '{item_label}' "
                f"gibt es folgende Unklarheit: {reasons} "
                f"Bitte gebt einen gültigen Artikel, eine positive ganze Menge und eine passende Einheit an."
            )

        return self


class OrderExtractionResult(BaseModel):
    items: List[ExtractedItem] = Field(default_factory=list)


class AggregatedOrderLine(BaseModel):
    item_name: ProductName
    unit: UnitType
    total_quantity: int = Field(gt=0)
    studios: List[str]


class ProcessedOrderReport(BaseModel):
    valid_aggregated_orders: List[AggregatedOrderLine] = Field(default_factory=list)
    pending_clarifications: List[ExtractedItem] = Field(default_factory=list)

    @model_validator(mode="after")
    def verify_report_integrity(self) -> "ProcessedOrderReport":
        for item in self.pending_clarifications:
            if item.is_complete:
                raise ValueError(
                    "Complete, valid items must not be placed in pending_clarifications."
                )
        return self

    @classmethod
    def from_extraction(cls, extraction: OrderExtractionResult) -> "ProcessedOrderReport":
        """
        Safely partitions extracted items into aggregated valid orders
        and pending clarifications without dropping or crashing on bad lines.
        """
        grouped_quantities: Dict[Tuple[ProductName, UnitType], int] = defaultdict(int)
        grouped_studios: Dict[Tuple[ProductName, UnitType], Set[StudioName]] = defaultdict(set)
        clarifications: List[ExtractedItem] = []

        for item in extraction.items:
            if (
                not item.is_complete
                or item.normalized_item is None
                or item.normalized_unit is None
                or item.normalized_studio is None
                or not isinstance(item.quantity, int)
                or item.quantity <= 0
            ):
                clarifications.append(item)
                continue

            key = (item.normalized_item, item.normalized_unit)
            grouped_quantities[key] += item.quantity
            grouped_studios[key].add(item.normalized_studio)

        aggregated_lines = [
            AggregatedOrderLine(
                item_name=product,
                unit=unit,
                total_quantity=grouped_quantities[(product, unit)],
                studios=sorted(
                    s.value for s in grouped_studios[(product, unit)]
                ),
            )
            for (product, unit) in sorted(
                grouped_quantities.keys(), key=lambda k: (k[0].value, k[1].value)
            )
        ]

        return cls(
            valid_aggregated_orders=aggregated_lines,
            pending_clarifications=clarifications,
        )