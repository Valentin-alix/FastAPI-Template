import ast
import inspect
from textwrap import dedent

from fastapi.routing import APIRoute, iter_route_contexts

from app.main import app


def test_openapi_operations() -> None:
    paths = app.openapi()["paths"]
    operation_ids: set[str] = set()
    for context in iter_route_contexts(app.routes):
        route = context.route
        if not isinstance(route, APIRoute) or not route.include_in_schema:
            continue
        assert route.methods
        for method in route.methods:
            operation = paths[context.path_format][method.lower()]
            assert route.operation_id, context.path
            assert operation["operationId"] == route.operation_id
            assert route.operation_id not in operation_ids
            operation_ids.add(route.operation_id)
            assert _response_statuses(route) <= operation["responses"].keys(), context.path


def _response_statuses(route: APIRoute) -> set[str]:
    source = ast.parse(dedent(inspect.getsource(route.endpoint)))
    statuses: set[str] = set()
    for call in ast.walk(source):
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
            continue
        if call.func.id not in {"HTTPException", "Response"}:
            continue
        status = next((arg.value for arg in call.keywords if arg.arg == "status_code"), None)
        if call.func.id == "HTTPException" and call.args:
            status = call.args[0]
        if status is None:
            continue
        values = (status.body, status.orelse) if isinstance(status, ast.IfExp) else (status,)
        statuses.update(str(value.value) for value in values if isinstance(value, ast.Constant))
    return statuses
