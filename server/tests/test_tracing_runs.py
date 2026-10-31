import pytest
from sqlalchemy import select

from main import app
from models.models import Link


async def create_workspace(client, name="Workspace"):
    response = await client.post("/projects/", json={"name": name})
    assert response.status_code == 200
    assert "owner_id" not in response.json()
    project_id = response.json()["_id"]
    requirements = []
    for index in range(2):
        response = await client.post(
            f"/projects/{project_id}/requirements",
            json={
                "custom_id": f"R{index}",
                "text": "The system shall save a report.",
            },
        )
        assert response.status_code == 200
        requirements.append(response.json()["_id"])
    return project_id, requirements


async def run(client, project_id):
    response = await client.post(
        f"/tracing/{project_id}/run", params={"method": "TF-IDF", "threshold": 0.1}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["links"][0]["tracing_run_id"] == data["_id"]
    assert "experiment_id" not in data["links"][0]
    return data["_id"]


@pytest.mark.asyncio
async def test_editing_structured_fields_marks_runs_outdated(async_client, test_db):
    project_id, requirements = await create_workspace(async_client, name="Fields")
    await run(async_client, project_id)
    fields = '{"aoc": {"action": "save", "object": "audit report", "condition": ""}, "rae": null}'
    response = await async_client.put(
        f"/projects/{project_id}/requirements/{requirements[0]}",
        json={"structured_data": fields},
    )
    assert response.status_code == 200
    assert response.json()["structured_data"] == fields
    runs = (await async_client.get(f"/tracing/{project_id}/runs")).json()
    assert runs and all(r["is_outdated"] for r in runs)


@pytest.mark.asyncio
async def test_anonymous_workspace_run_apply_export_delete(async_client, test_db):
    project_id, _ = await create_workspace(async_client)
    run_id = await run(async_client, project_id)
    assert len((await async_client.get("/projects/")).json()) == 1
    assert (await async_client.get(f"/tracing/{project_id}/runs")).json()[0][
        "_id"
    ] == run_id
    links = (
        await async_client.get(
            f"/tracing/{project_id}/links", params={"tracing_run_id": run_id}
        )
    ).json()
    assert len(links) == 1
    assert (
        await async_client.post(f"/tracing/{project_id}/runs/{run_id}/apply")
    ).status_code == 200
    exported = await async_client.get(f"/export/{project_id}/json")
    assert exported.status_code == 200 and "requirements" in exported.json()
    assert (
        await async_client.delete(f"/tracing/{project_id}/runs/{run_id}")
    ).status_code == 200
    assert (await async_client.get(f"/tracing/{project_id}/runs")).json() == []
    assert (
        await test_db.execute(select(Link).where(Link.tracing_run_id == run_id))
    ).scalars().all() == []
    assert len((await async_client.get(f"/tracing/{project_id}/links")).json()) == 1
    assert (await async_client.delete(f"/projects/{project_id}")).status_code == 200
    assert (await test_db.execute(select(Link))).scalars().all() == []


@pytest.mark.asyncio
async def test_run_operations_remain_scoped_to_project(async_client):
    p1, _ = await create_workspace(async_client, "First")
    p2, _ = await create_workspace(async_client, "Second")
    r1, r2 = await run(async_client, p1), await run(async_client, p2)
    await async_client.post(f"/tracing/{p1}/runs/{r1}/apply")
    for invalid in (r2, "missing"):
        assert (
            await async_client.post(f"/tracing/{p1}/runs/{invalid}/apply")
        ).status_code == 404
        assert (
            await async_client.delete(f"/tracing/{p1}/runs/{invalid}")
        ).status_code == 404
    assert len((await async_client.get(f"/tracing/{p1}/links")).json()) == 1
    response = await async_client.request(
        "DELETE", f"/tracing/{p1}/runs/batch", json=[r1, r2]
    )
    assert response.status_code == 200
    assert (await async_client.get(f"/tracing/{p1}/runs")).json() == []
    assert len((await async_client.get(f"/tracing/{p2}/runs")).json()) == 1
    await async_client.delete(f"/tracing/{p1}/runs/all")
    assert len((await async_client.get(f"/tracing/{p2}/runs")).json()) == 1
    await async_client.delete(f"/tracing/{p2}/runs/all")
    assert (await async_client.get(f"/tracing/{p2}/runs")).json() == []


@pytest.mark.asyncio
async def test_requirements_cannot_be_deleted_through_another_project(async_client):
    p1, _ = await create_workspace(async_client, "First")
    p2, reqs2 = await create_workspace(async_client, "Second")
    r2 = await run(async_client, p2)
    await async_client.request(
        "DELETE", f"/projects/{p1}/requirements/batch", json=reqs2
    )
    assert len((await async_client.get(f"/projects/{p2}/requirements")).json()) == 2
    assert (
        len(
            (
                await async_client.get(
                    f"/tracing/{p2}/links", params={"tracing_run_id": r2}
                )
            ).json()
        )
        == 1
    )


def test_openapi_has_new_names_and_no_authentication():
    schema = app.openapi()
    assert not schema["components"].get("securitySchemes")
    assert "TracingRunOut" in schema["components"]["schemas"]
    assert "ExperimentOut" not in schema["components"]["schemas"]
    assert all(
        not path.startswith("/auth") and "/experiments" not in path
        for path in schema["paths"]
    )
