from . import gemini, demo
from odoo import http
from odoo.http import request
from odoo.exceptions import UserError
from werkzeug.exceptions import NotFound


def _documents(env,website_id):
    if not env.user.has_group('base.group_portal'):
        raise NotFound()
    student=env['ens.student'].sudo().search([('partner_id','=',env.user.partner_id.id)],limit=1)
    if not student:
        raise NotFound()
    channels=env['ens.course'].sudo().search([('track_id','=',student.track_id.id)]).channel_id
    # La recherche s'exécute avec les règles eLearning du visiteur.
    return env['slide.slide'].search([
        ('channel_id','in',channels.ids),('channel_id.is_published','=',True),
        ('is_published','=',True),('source_type','=','local_file'),
        ('slide_type','=','pdf'),('slide_category','=','document'),
        '|',('channel_id.website_id','=',False),('channel_id.website_id','=',website_id)
    ]).filtered(lambda s:s.is_preview or s.channel_id.is_member)


# Only reviewed MGSI content may be sent by a student on the test instance.
def _approved(slides):
    if slides.env.cr.dbname not in (demo.DB,'Projet_erp'):
        return slides[:0]
    return slides.filtered(lambda s: s.channel_id.is_member and s._reviewed_pdf())


class Study(http.Controller):
    @http.route('/my/resumes/exemple.pdf',type='http',auth='user',website=True,methods=['GET'],sitemap=False)
    def example_pdf(self):
        if request.env.cr.dbname != demo.DB:
            raise NotFound()
        _documents(request.env, request.website.id)
        return request.make_response(demo.pdf(), headers=[('Content-Type','application/pdf')])

    @http.route('/my/resumes',type='http',auth='user',website=True,methods=['GET','POST'],csrf=True,sitemap=False)
    def summaries(self,slide_id=None,**kw):
        slides=_documents(request.env,request.website.id)
        selected=False
        card=False
        error=False
        approved = _approved(slides)
        example = request.env.cr.dbname == demo.DB and not slides
        answer = cached = False
        if request.httprequest.method == 'POST' and example and kw.get('example') == 'generate':
            try:
                answer, cached = demo.summary()
            except ValueError as exc:
                error = str(exc)
        elif request.httprequest.method=='POST':
            selected=slides.filtered(lambda s:str(s.id)==slide_id)
            if not selected:
                raise NotFound()
            try:
                if kw.get('action') == 'generate':
                    if selected not in approved:
                        raise NotFound()
                    card=selected._summary_card(True, use_gemini=True, mode='student')
                else:
                    card=selected._summary_card(True)
            except UserError as exc:
                error=str(exc)
        response=request.render('scolarite_ai_summary.study',dict(approved=approved,example=example,answer=answer,cached=cached,api_ok=request.env.cr.dbname in (demo.DB,'Projet_erp') and gemini.status()[0],slides=slides,card=card,selected=selected,error=error))
        response.headers['Cache-Control']='private, no-store'
        return response

