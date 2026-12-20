from odoo import http
from odoo.http import request
from werkzeug.exceptions import NotFound


class SchoolPortal(http.Controller):
    @http.route('/my/notes', auth='user', type='http', website=True, methods=['GET'], sitemap=False)
    def my_grades(self, **kw):
        values = request.env['ens.student']._portal_results()
        if not values:
            raise NotFound()
        response = request.render('ensiasd_scolarite.my_grades', values)
        response.headers['Cache-Control'] = 'private, no-store'
        return response
