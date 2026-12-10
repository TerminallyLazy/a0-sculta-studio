import asyncio
import json
from helpers.api import ApiHandler, Response
from usr.plugins.sculta_studio.helpers import service, storage


class Studio(ApiHandler):
    async def process(self, input, request):
        try:
            if request.content_length and request.content_length > 29*1024*1024:
                return Response('Request too large',413)
            ctxid = str(input.get('context_id') or '')
            context = self.use_context(ctxid,create_if_not_exists=False) if ctxid else None
            if ctxid and context is None:
                raise PermissionError('Chat context not found')
            agent = context.agent0 if context else None
            if input.get('action') == 'artifact':
                owner = storage.scope(agent)
                item, raw = storage.artifact(owner,input['document_id'],input['revision'],input['artifact_id'])
                mime = {'glb':'model/gltf-binary','png':'image/png','svg':'image/svg+xml','obj':'text/plain','stl':'model/stl','3mf':'model/3mf','step':'application/step'}[item['format']]
                return Response(raw,mimetype=mime,headers={'Content-Disposition':f'attachment; filename="model-r{input["revision"]}.{item["format"]}"','X-Content-Type-Options':'nosniff','Cache-Control':'private, no-store','Content-Security-Policy':"default-src 'none'; sandbox"})
            result = await asyncio.to_thread(service.dispatch,input,agent)
            return {'ok':True,'data':result}
        except (ValueError, KeyError, PermissionError, FileNotFoundError) as exc:
            code = 403 if isinstance(exc,PermissionError) else 404 if isinstance(exc,FileNotFoundError) else 409 if 'conflict' in str(exc).lower() else 400
            return Response(json.dumps({'ok':False,'error':str(exc)}),status=code,mimetype='application/json')
