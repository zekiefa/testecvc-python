from flask import (
    Blueprint, flash, g, redirect, render_template, request, url_for
)
import werkzeug.exceptions

bp = Blueprint('hotel', __name__)


@bp.route('/hotels/<int:id>', methods='GET')
def find(id):
    if not id:
        return "ID is mandatory", 422

    return 0
