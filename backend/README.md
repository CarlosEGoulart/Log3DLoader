# Log3DLoader backend

Python domain and HTTP API for the Log3DLoader application.

## Development

Install the backend with `python -m pip install -e "backend[dev]"` from the
repository root. Start the API with
`python -m uvicorn log3dloader.api.app:app --host 127.0.0.1 --port 8000`;
in another terminal, run `npm ci` and
`npm run dev` in `frontend/`. Vite proxies `/api` to port 8000 by default;
`LOG3D_API_URL` overrides the proxy target.

## Production wheel

From the repository root, build the UI first:

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
python -m pip wheel --no-deps --wheel-dir dist .\backend
```

The wheel includes the generated UI assets under `log3dloader/web`. Install
the wheel with `python -m pip install dist/log3dloader-*.whl`, then run
`python -m uvicorn log3dloader.api.app:app --host 127.0.0.1 --port 8000`.
The same origin serves `/`, `/assets/*` and `/api/v1/*`; Node is not needed
to run the installed application. The wheel build deliberately fails if
`frontend/dist/index.html` has not been generated.
