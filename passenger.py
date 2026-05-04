# models/passenger.py
class Passenger:
    def __init__(self, id=0, last_name="", first_name="", middle_name="",
                 passport_series="", passport_number="", birth_date=None,
                 phone="", email=""):
        self.id = id
        self.last_name = last_name
        self.first_name = first_name
        self.middle_name = middle_name
        self.passport_series = passport_series
        self.passport_number = passport_number
        self.birth_date = birth_date
        self.phone = phone
        self.email = email

    @property
    def full_name(self):
        return f"{self.last_name} {self.first_name} {self.middle_name}".strip()