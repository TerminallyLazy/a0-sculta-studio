import asyncio
import json
import time
from helpers.tool import Tool, Response
from usr.plugins.sculta_studio.helpers import service


class Sculta(Tool):
    async def execute(self, action='list', **kwargs):
        data = {'action':action,**kwargs}
        try:
            result = await asyncio.to_thread(service.dispatch,data,self.agent)
            if result.get('state') in ('queued','running'):
                while result['state'] in ('queued','running'):
                    await asyncio.sleep(.3)
                    result = service.dispatch({'action':'status','job_id':result['id']},self.agent)
            if result.get('state') == 'complete':
                result = result['result']
            self.log.update(sculta_result={'document_id':result.get('document_id',result.get('id')),
                                'revision':result.get('revision'), 'context_id':self.agent.context.id,
                                'completed_at':time.time(), 'auto_open':service.configuration(self.agent)['auto_open']})
            return Response(message=json.dumps(result,ensure_ascii=False),break_loop=False)
        except asyncio.CancelledError:
            if 'result' in locals() and result.get('id') and result.get('state') in ('queued','running'):
                service.dispatch({'action':'cancel','job_id':result['id']},self.agent)
            raise
        except Exception as e:
            return Response(message='Sculta: '+str(e),break_loop=False)
