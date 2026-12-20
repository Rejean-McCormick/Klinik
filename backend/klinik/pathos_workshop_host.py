"""Isolated local host for the same Pathos workshop router mounted by Klinik.

No clinical API, episode store, persistence, or network integrations are imported.
Run only on loopback using Start-Pathos-Workshop.ps1.
"""
from fastapi import FastAPI, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse

from .errors import DomainError, error_response
from .pathos_workshop import enabled, router

app = FastAPI(title='Klinik Pathos engineering workshop', docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(router)

@app.middleware('http')
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Content-Security-Policy'] = ("default-src 'self'; script-src 'self'; style-src 'self'; "
        "connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
    return response

@app.exception_handler(DomainError)
async def domain_error(request: Request, exc: DomainError):
    return error_response(request, exc)

@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    # No submitted values or patient-like free text in the response.
    return JSONResponse(status_code=422, content={'detail':'Invalid fictional observation request'})

@app.get('/')
def home(_=Depends(enabled)):
    return RedirectResponse('/pathos-workshop')

@app.get('/episodes.css')
def episodes_css(s=Depends(enabled)):
    return FileResponse(s.frontend_dir/'episodes.css', media_type='text/css')

@app.get('/pathology-demo.css')
def pathology_css(s=Depends(enabled)):
    return FileResponse(s.frontend_dir/'pathology-demo.css', media_type='text/css')

@app.get('/konstellation-layout.mjs')
def layout(s=Depends(enabled)):
    return FileResponse(s.frontend_dir/'konstellation-layout.mjs', media_type='application/javascript')
