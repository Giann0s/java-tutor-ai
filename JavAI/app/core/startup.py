from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.models.user import User, Topic
from app.core.config import settings


# Αν δεν υπάρχει admin δημιουργείται ο πρώτος
def create_first_admin(db: Session):
    admin = db.query(User).filter(User.role == "admin").first()

    if not admin:
        first_admin = User(
            email=settings.admin_email,
            first_name="Admin",
            last_name="",
            hashed_password=hash_password(settings.admin_password),
            role="admin",
        )

        db.add(first_admin)
        db.commit()


def create_default_topics(db: Session):
    topics = db.query(Topic).first()

    if not topics:
        default_topics = [
            Topic(
                name="Java Variables",
                description="String, int, float, char, boolean και δήλωση μεταβλητών."
            ),
            Topic(
                name="Java Data Types",
                description="Πρωτογενείς τύποι δεδομένων (byte, short, int, long, float, double, boolean, char) και "
                            "μη πρωτογενείς τύποι."
            ),
            Topic(
                name="Java Operators",
                description="Αριθμητικοί τελεστές, τελεστές ανάθεσης, σύγκρισης, λογικοί και bitwise τελεστές."
            ),
            Topic(
                name="Java Math and Booleans",
                description="Χρήση της κλάσης Math (max, min, sqrt, abs, random) και λογικές εκφράσεις."
            ),
            Topic(
                name="Java if...else",
                description="Εντολές συνθήκης (if, else, else if) και ο τριαδικός τελεστής."
            ),
            Topic(
                name="Java Switch",
                description="Η εντολή switch, η εκτέλεση των case και το break keyword."
            ),
            Topic(
                name="Java Loops",
                description="Βρόχοι while, do/while, for και for-each."
            ),
            Topic(
                name="Java Arrays",
                description="Δήλωση, προσπέλαση, τροποποίηση και διάσχιση πινάκων και πολυδιάστατοι πίνακες."
            ),
            Topic(
                name="Java Classes and Objects",
                description="Βασικές αρχές OOP: δημιουργία κλάσεων και αντικειμένων, προσπέλαση ιδιοτήτων."
            ),
            Topic(
                name="Java Class Methods",
                description="Δημιουργία μεθόδων μέσα σε κλάσεις, κλήση μεθόδων και public έναντι static και private "
                            "μεθόδων."
            )
        ]
        db.add_all(default_topics)
        for topic in default_topics:
            topic.is_default = True
        db.commit()

