from marshmallow import Schema, fields


class PriceDetail(object):

    def __init__(self, price_per_day_adult, price_per_day_child):
        self.price_per_day_adult = price_per_day_adult
        self.price_per_day_child = price_per_day_child

    def __repr__(self):
        return '<PriceDetail(price_per_day_adult={self.price_per_day_adult},price_per_day_child={' \
               'self.price_per_day_child})>'.format(self=self)


class PriceDetailSchema(Schema):
    price_per_day_adult = fields.Decimal()
    price_per_day_child = fields.Decimal()
