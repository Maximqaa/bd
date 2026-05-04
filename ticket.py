# models/ticket.py
class Ticket:
    def __init__(self, ticket_id=0, pnr="", passenger_id=0,
                 flight_seat_id=0, sale_date=None, price=0.0, status="Active"):
        self.ticket_id = ticket_id
        self.pnr = pnr
        self.passenger_id = passenger_id
        self.flight_seat_id = flight_seat_id
        self.sale_date = sale_date
        self.price = price
        self.status = status