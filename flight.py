# models/flight.py
class Flight:
    def __init__(self, flight_id=0, number="", route_id=0, aircraft_id=0,
                 departure=None, arrival=None, status="Scheduled", gate=""):
        self.flight_id = flight_id
        self.number = number
        self.route_id = route_id
        self.aircraft_id = aircraft_id
        self.departure = departure
        self.arrival = arrival
        self.status = status
        self.gate = gate