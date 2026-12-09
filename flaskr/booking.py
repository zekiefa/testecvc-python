from flask import Flask, jsonify, request

app = Flask(__name__)


@app.route('/<int:city_code>/<string:checkin>/<string:checkout>/<int:adults>/<int:chilren>', methods='GET')
def find_bookings(city_code, checkin, checkout, adults, children):
    if not city_code:
        return "City code is mandatory", 422

    if not checkin:
        return "Checkin is mandatory", 422

    if not checkout:
        return "Checkout is mandatory", 422

    if not adults:
        return "Adults is mandatory", 422

    if not children:
        return "Children is mandatory", 422

    return 0
