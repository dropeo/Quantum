from __future__ import annotations

from dataclasses import asdict, dataclass, field

import pandas as pd


@dataclass
class Check:
    table: str
    rule: str
    rows: int
    action: str


@dataclass
class QualityReport:
    checks: list[Check] = field(default_factory=list)
    row_counts: dict[str, dict[str, int]] = field(default_factory=dict)

    def add(self, table: str, rule: str, rows: int, action: str) -> None:
        self.checks.append(Check(table, rule, int(rows), action))

    def count(self, table: str, raw: int, clean: int) -> None:
        self.row_counts[table] = {"raw": int(raw), "clean": int(clean)}

    def rows_for(self, rule: str) -> int:
        return sum(c.rows for c in self.checks if c.rule == rule)

    def checks_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            [asdict(c) for c in self.checks], columns=["table", "rule", "rows", "action"]
        )

    def counts_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            [{"table": t, **v} for t, v in self.row_counts.items()],
            columns=["table", "raw", "clean"],
        )
