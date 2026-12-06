"""FastAPI app: the Twilio WhatsApp webhook.

Run:  uvicorn main:app --port 8000
Then: ngrok http 8000  and paste  https://<id>.ngrok-free.app/whatsapp  into the Twilio sandbox
      "When a message comes in" field (method POST).
"""
from __future__ import annotations

import logging
from pathlib import Path
from xml.sax.saxutils import escape

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response
from starlette.concurrency import run_in_threadpool

from bot import config
from bot.brain import handle_message

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("challan.app")

app = FastAPI(title="Challan Assistant (prototype)")


def twiml(message: str | None) -> Response:
    body = f"<Message>{escape(message)}</Message>" if message else ""
    return Response(content=f'<?xml version="1.0" encoding="UTF-8"?><Response>{body}</Response>',
                    media_type="application/xml")


def _check_signature(request: Request, form: dict) -> None:
    if not config.VALIDATE_TWILIO_SIGNATURE:
        return
    from twilio.request_validator import RequestValidator

    url = (config.PUBLIC_BASE_URL.rstrip("/") + "/whatsapp") if config.PUBLIC_BASE_URL else str(request.url)
    sig = request.headers.get("X-Twilio-Signature", "")
    if not RequestValidator(config.TWILIO_AUTH_TOKEN).validate(url, form, sig):
        raise HTTPException(status_code=403, detail="Bad Twilio signature")


def _send_via_rest(to: str, body: str) -> None:
    from twilio.rest import Client

    Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN).messages.create(
        from_=config.TWILIO_WHATSAPP_FROM, to=to, body=body)


def _answer_later(sender: str, text: str) -> None:
    reply = handle_message(sender, text)
    try:
        _send_via_rest(sender, reply.text)
    except Exception as e:
        log.error("REST send failed: %s", type(e).__name__)


@app.post("/whatsapp")
async def whatsapp(request: Request, background: BackgroundTasks) -> Response:
    form = dict(await request.form())
    _check_signature(request, form)
    sender = str(form.get("From", "")).strip()
    text = str(form.get("Body", ""))
    if not sender:
        raise HTTPException(status_code=400, detail="Missing From")
    if int(form.get("NumMedia", 0) or 0) and not text.strip():
        text = "(the user sent a photo or file without text)"

    if config.REPLY_MODE == "rest":
        background.add_task(_answer_later, sender, text)
        return twiml(None)

    reply = await run_in_threadpool(handle_message, sender, text)
    return twiml(reply.text)


@app.get("/health", response_class=PlainTextResponse)
def health() -> str:
    return f"ok model={config.MODEL} mode={config.REPLY_MODE}"


# Local preview only: a WhatsApp-style chat page in the browser. It calls the same
# handle_message() as the webhook, so replies match what WhatsApp users would get.
# Not for public deployment; the Twilio webhook above is the real entry point.
_PREVIEW_HTML = Path(__file__).parent / "static" / "preview.html"


@app.get("/preview", response_class=HTMLResponse)
def preview() -> HTMLResponse:
    return HTMLResponse(_PREVIEW_HTML.read_text(encoding="utf-8"))


@app.post("/preview/message")
async def preview_message(request: Request) -> JSONResponse:
    data = await request.json()
    sender = str(data.get("from", "")).strip() or "whatsapp:+910000000000"
    text = str(data.get("text", ""))[:2000]
    reply = await run_in_threadpool(handle_message, sender, text)
    return JSONResponse({"text": reply.text, "lang": reply.lang})
