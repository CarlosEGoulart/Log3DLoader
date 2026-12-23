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

## Importing a load plan

In the planner, choose a `load-plan.xlsx`. Review the container and cargo
preview, then select **Apply preview** (or **Aplicar prévia** in `pt-BR`) to
replace the local draft. Upload or validation alone never changes the draft.
Editing the draft, choosing another file or cancelling discards an older
preview. The manual editor remains available.

`POST /api/v1/compositions/import/preview` accepts `multipart/form-data` with
one binary part named `file`. On success it returns the same normalized
container, cargo and totals schema as `POST /api/v1/compositions/validate`,
without persistence or server-side application. For example:

```sh
curl -F "file=@load-plan.xlsx" http://127.0.0.1:8000/api/v1/compositions/import/preview
```

Invalid workbooks return `422` with
`{"error":"load_plan_import_failed","details":[{"sheet":"Cargo","cell":"C3","code":"invalid_cell","reason":"..."}]}`;
oversized uploads and expanded ZIPs return `413` with global diagnostics
(`sheet` and `cell` are `null`). Limits: 5 MiB per file, 50 MiB total
uncompressed ZIP data and 1,000 cargo rows. The accepted workbook is the
exported single-sheet `Cargo` layout with 15 cargo columns. The `Orientation`
cell contains canonical comma-separated values; the container dimensions
also appear in the first-row header so even an empty composition round-trips.
Older exported workbooks with at least one cargo row and a single orientation
remain readable. An older **empty** workbook lacks container dimensions and
returns `missing_container` rather than silently inventing them. The OpenAPI
schema at `/openapi.json` documents the upload and responses.

## Local plan library

Open **Plan library** in the existing editor. Create a named plan from the
current manual composition; save subsequent changes with its current revision.
You can open, duplicate, rename and delete a plan. The UI asks before replacing
an unsaved draft or deleting a plan, and it does not treat an unfinished cargo
form as persisted data. After a name/revision conflict, refresh the library;
your local editor is not overwritten. The panel is available in English and
Brazilian Portuguese.

By default, plans are kept in `plans.sqlite3` inside
`%LOCALAPPDATA%\Log3DLoader` on Windows and
`~/.local/share/Log3DLoader` on Unix. Set `LOG3DLOADER_DATA_DIR` to a
**private directory outside the repository** to override it. Back up this
directory to preserve your plans; no server account or cloud sync is involved.
The database is created on first plan API access, not when importing the API.

`GET /api/v1/plans` lists plans, `POST /api/v1/plans` creates one with
`{"name":"Example","composition":{"container_template":{...},"cargo_items":[]}}`.
`GET /api/v1/plans/{id}` retrieves it; `PUT /api/v1/plans/{id}` saves with
`{"composition":{...},"expected_revision":1}`. Rename with
`PATCH /api/v1/plans/{id}/name` and
`{"name":"New name","expected_revision":1}`; duplicate via
`POST /api/v1/plans/{id}/duplicate` with `{"name":"Copy"}`; delete via
`DELETE /api/v1/plans/{id}?expected_revision=1`. The response contains the
canonical composition plus stable ID, name, revision and UTC timestamps.
Composition fields and decimal units match the existing validation API.
Absent IDs return 404, name/revision conflicts return 409, and invalid input
returns 422 with structured details. The OpenAPI document at `/openapi.json`
contains the complete request and response schemas.
