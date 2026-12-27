import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from starlette.concurrency import run_in_threadpool
from starlette.responses import StreamingResponse
from backend.auth import bearer_scheme, validate_token
from backend.schemas import ChatInput
from backend.agent.genie import run_genie
import traceback

router=APIRouter(prefix="/api/chat",tags=["Genie Chat"])

async def authenticated(credentials):
    if credentials is None: raise HTTPException(401,"Authentication required")
    return credentials.credentials, await run_in_threadpool(validate_token, credentials.credentials)

@router.post("")
async def chat(data:ChatInput, credentials:HTTPAuthorizationCredentials=Depends(bearer_scheme)):
    token,uid=await authenticated(credentials)
    try: return await run_genie(data.message,token,uid)
    except Exception as exc:
        print("Genie failure:",type(exc).__name__)
        traceback.print_exc()
        raise HTTPException(502,"Genie could not complete the request")

@router.post("/stream")
async def chat_stream(data:ChatInput,credentials:HTTPAuthorizationCredentials=Depends(bearer_scheme)):
    token,uid=await authenticated(credentials)
    async def stream():
        q=asyncio.Queue()
        async def emit(event): await q.put(event)
        async def producer():
            try:
                result=await run_genie(data.message,token,uid,emit)
                await q.put({"type":"final",**result})
            except Exception as exc:
                print("Genie failure:",type(exc).__name__)
                traceback.print_exc()
                await q.put({"type":"error","message":"Genie could not complete this request. Please try again."})
            finally: await q.put(None)
        task=asyncio.create_task(producer())
        try:
            while True:
                event=await q.get()
                if event is None: break
                yield "data: "+json.dumps(event,ensure_ascii=False)+"\n\n"
        finally:
            if not task.done(): task.cancel()
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
