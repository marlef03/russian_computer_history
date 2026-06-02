import logging
import os
import re
from datetime import datetime

import aiohttp_jinja2
import jinja2
from aiohttp import web

from backend import utils


logger = logging.getLogger(__name__)

BASE_PATH = os.path.dirname(__file__)
HTML_PATH = os.path.join(BASE_PATH, 'frontend', 'pages')
ASSETS_PATH = os.path.join(BASE_PATH, 'assets')

DEFAULT_DATE_TEXT = 'Сегодня не произошло ничего значительного...'

CHAPTER_RE = re.compile(r'^[A-Za-z0-9_-]+$')

HOST = '192.168.50.78'
PORT = 80


def chapter_file(section: str, chapter: str | None) -> str:
    if chapter is None:
        name = 'table-of-contents'
    elif CHAPTER_RE.fullmatch(chapter):
        name = chapter
    else:
        raise web.HTTPNotFound()

    return os.path.join(HTML_PATH, section, f'{name}.html')


routes = web.RouteTableDef()


@routes.get('/')
async def index(request: web.Request) -> web.Response:
    now = datetime.now()
    return aiohttp_jinja2.render_template('index.html', request, {
        'day': str(now.day),
        'month': utils.get_month(now.month),
    })


@routes.get('/general')
async def general(request: web.Request) -> web.Response:
    return web.FileResponse(chapter_file('general', request.query.get('chapter')))


@routes.get('/tests')
async def tests(request: web.Request) -> web.Response:
    return web.FileResponse(chapter_file('tests', request.query.get('chapter')))


@routes.get('/date')
async def date(request: web.Request) -> web.Response:
    now = datetime.now()
    image, text = utils.get_date(now.strftime('%d-%m'), DEFAULT_DATE_TEXT)
    return aiohttp_jinja2.render_template('date.html', request, {
        'day': str(now.day),
        'month': utils.get_month(now.month),
        'image': image,
        'text': text,
        'real': str(text != DEFAULT_DATE_TEXT).lower(),
    })


@routes.post('/api/testcheck')
async def api_testcheck(request: web.Request) -> web.Response:
    chapter = request.query.get('chapter')
    if not chapter:
        raise web.HTTPBadRequest(text='Missing "chapter" query parameter')

    try:
        data = await request.json()
    except Exception:
        raise web.HTTPBadRequest(text='Invalid JSON body')

    try:
        result = utils.calculate_test(chapter, data)
    except KeyError:
        raise web.HTTPBadRequest(text='Unknown chapter or question')
    except Exception:
        logger.exception('Failed to calculate test for chapter %r', chapter)
        raise web.HTTPInternalServerError(text='Server error...')

    return web.json_response({'result': result})


@routes.get('/{name:.*}')
async def static_page(request: web.Request) -> web.Response:
    name = os.path.basename(request.match_info['name'])
    file_path = os.path.join(HTML_PATH, f'{name}.html')
    if name and os.path.isfile(file_path):
        return web.FileResponse(file_path)
    raise web.HTTPNotFound()


@web.middleware
async def error_handler(request: web.Request, handler):
    is_api = request.path.startswith('/api')
    try:
        return await handler(request)
    except web.HTTPNotFound:
        if is_api:
            return web.json_response({'error': 'Not found'}, status=404)
        return web.FileResponse(os.path.join(HTML_PATH, 'filenotfound.html'), status=404)
    except web.HTTPException as e:
        if is_api:
            return web.json_response({'error': e.text}, status=e.status)
        return e
    except Exception:
        logger.exception('Unhandled error while processing %s', request.path)
        if is_api:
            return web.json_response({'error': 'Internal error...'}, status=500)
        return web.Response(text='Internal error...', status=500)


def create_app() -> web.Application:
    app = web.Application(middlewares=[error_handler])
    aiohttp_jinja2.setup(app, loader=jinja2.FileSystemLoader(HTML_PATH))
    app.router.add_static('/assets/', path=ASSETS_PATH, name='assets')
    app.add_routes(routes)
    return app


if __name__ == '__main__':
    logging.basicConfig(level=logging.WARNING)
    web.run_app(create_app(), host=HOST, port=PORT)
