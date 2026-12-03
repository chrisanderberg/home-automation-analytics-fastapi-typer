"""Bounded operational diagnostics without request or exception contents."""
import logging

import psycopg
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class SafeDiagnostics:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.reported: set[str] = set()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return
        started = False

        async def track_send(message: Message) -> None:
            nonlocal started
            if message['type'] == 'http.response.start':
                started = True
            await send(message)

        try:
            await self.app(scope, receive, track_send)
        except Exception as error:
            # Never format exceptions: database errors can contain submitted values.
            diagnostic = ('Database unavailable; check database health.'
                          if isinstance(error, psycopg.OperationalError)
                          else 'Application failure; check deployment and database schema.')
            # Fixed categories, once per process, cannot become a request timeline.
            if diagnostic not in self.reported:
                self.reported.add(diagnostic)
                logging.getLogger('uvicorn.error').error(diagnostic)
            if not started:
                await PlainTextResponse('Internal Server Error', status_code=500)(scope, receive, send)
