"""translate default topic descriptions to greek

Revision ID: 7eb1a218cdca
Revises: b7c1d2e3f4a5
Create Date: 2026-12-22 14:31:54.368611

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '7eb1a218cdca'
down_revision: Union[str, Sequence[str], None] = 'b7c1d2e3f4a5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

GREEK = {
    "Java Variables": "String, int, float, char, boolean και δήλωση μεταβλητών.",
    "Java Data Types": "Πρωτογενείς τύποι δεδομένων (byte, short, int, long, float, double, boolean, char) και "
                       "μη πρωτογενείς τύποι.",
    "Java Operators": "Αριθμητικοί τελεστές, τελεστές ανάθεσης, σύγκρισης, λογικοί και bitwise τελεστές.",
    "Java Math and Booleans": "Χρήση της κλάσης Math (max, min, sqrt, abs, random) και λογικές εκφράσεις.",
    "Java if...else": "Εντολές συνθήκης (if, else, else if) και ο τριαδικός τελεστής.",
    "Java Switch": "Η εντολή switch, η εκτέλεση των case και το break keyword.",
    "Java Loops": "Βρόχοι while, do/while, for και for-each.",
    "Java Arrays": "Δήλωση, προσπέλαση, τροποποίηση και διάσχιση πινάκων και πολυδιάστατοι πίνακες.",
    "Java Classes and Objects": "Βασικές αρχές OOP: δημιουργία κλάσεων και αντικειμένων, προσπέλαση ιδιοτήτων.",
    "Java Class Methods": "Δημιουργία μεθόδων μέσα σε κλάσεις, κλήση μεθόδων και public έναντι static και private "
                          "μεθόδων.",
}


def upgrade() -> None:
    stmt = sa.text("UPDATE topics SET description = :d WHERE name = :n AND is_default = true")
    for name, desc in GREEK.items():
        op.execute(stmt.bindparams(d=desc, n=name))


def downgrade() -> None:
    """Downgrade schema."""
    pass
