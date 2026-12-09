from decimal import Decimal


class BookingService:
    ONE_DAY = 1
    ONE_PAX = 1

    def __calculate_total_price(self, pax_price, days):
        fee = Decimal('7.0')  # fee_service.calculate_fee()

        return Decimal(pax_price) * Decimal(days)

    def __calculate_period(self, checkin, checkout):
        return (checkout - checkin).days
