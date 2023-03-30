from marshmallow import Schema, fields

from flaskr.domain.room import RoomSchema


class Hotel(object):
    def __init__(self, id, city_name, name, rooms):
        self.id = id
        self.city_name = city_name
        self.name = name
        self.rooms = rooms

    def __repr__(self):
        return '<Hotel(id={self.id},name={self.city_name},name={self.name},rooms=[{self.rooms}])>'.format(self=self)


class HotelSchema(Schema):
    id = fields.Int()
    city_name = fields.Str()
    name = fields.Str()
    rooms = fields.List(fields.Nested(RoomSchema()))
