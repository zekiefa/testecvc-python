from marshmallow import Schema, fields

from flaskr.domain.price_detail import PriceDetailSchema


class Room(object):
    def __int__(self, room_id, category_name, total_price, price_detail):
        self.room_id = room_id
        self.category_name = category_name
        self.total_price = total_price
        self.price_detail = price_detail

    def __repr__(self):
        return '<Room(id={self.room_id},category={self.category_name},total_price={self.total_price},price_detail={' \
               'self.price_detail})>'.format(self=self)


class RoomSchema(Schema):
    room_id = fields.Int()
    category_name = fields.Str()
    total_price = fields.Decimal()
    price_detail = fields.Nested(PriceDetailSchema())

