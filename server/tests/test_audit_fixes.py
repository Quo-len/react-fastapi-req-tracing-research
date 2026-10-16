import os
import pytest
import numpy as np
from httpx import AsyncClient, ASGITransport
from main import app

from logic.importer import parse_requirements_file_content
from logic.structuring import AOCExtractor, RAEExtractor, extract_all_variants
from logic.core_tracing import (
    compute_masked_cosine,
    compute_pairwise_matrix,
    evaluate_impact_directional,
    compute_confusion_and_metrics,
    normalize_pair
)
from schemas.schemas import RequirementUpdate, SimulateRequest
from models.models import User
from auth import create_access_token
from tests.conftest import pwd_context


# -----------------------------------------------------------------------------
# A. Import & Components Verification
# -----------------------------------------------------------------------------
def test_import_requirements_m_txt():
    req_file_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "experiments", "data", "raw", "requirements_m.txt"
    )
    with open(req_file_path, "r", encoding="utf-8") as f:
        content = f.read()

    parsed = parse_requirements_file_content(content, fallback_file_name="requirements_m.txt")

    # Exactly 60 requirements
    assert len(parsed) == 60, f"Expected 60 requirements, got {len(parsed)}"

    # Exactly 4 distinct components
    components = {r["component"] for r in parsed}
    assert len(components) == 4, f"Expected 4 components, got {components}"
    assert "Автентифікація та доступ" in components
    assert "Керування вимогами та проектами" in components
    assert "Трасування та семантичний аналіз" in components
    assert "Експорт та аналітична звітність" in components

    # Header was stripped, not merged into requirement text
    for r in parsed:
        assert not r["text"].startswith("#"), f"Header remained in text: {r['text'][:50]}"
        assert r["custom_id"].startswith("REQ-"), f"Unexpected ID format: {r['custom_id']}"
        assert r["component"] != "requirements_m.txt", "Component should not be file_name"
        assert r["structured_data"] is not None
        assert "aoc" in r["structured_data"]
        assert "rae" in r["structured_data"]


# -----------------------------------------------------------------------------
# B. Structuring Variants (AOC & RAE Independence)
# -----------------------------------------------------------------------------
def test_structuring_aoc_rae_independence():
    text_ua = "Користувач повинен виконати вхід у систему після введення одноразового пароля OTP."
    
    aoc = AOCExtractor().extract(text_ua)
    rae = RAEExtractor().extract(text_ua)

    # AOC fields
    assert "action" in aoc and "object" in aoc and "condition" in aoc
    assert aoc["action"] != ""
    assert "система" not in aoc["action"].lower()
    assert "повинна" not in aoc["action"].lower()

    # RAE fields
    assert "role" in rae and "action" in rae and "entity" in rae
    assert rae["role"].lower() in ("користувач", "user")

    # Both structures are completely independent dicts
    all_variants = extract_all_variants(text_ua)
    assert all_variants["raw"] == text_ua
    assert all_variants["aoc"] == aoc
    assert all_variants["rae"] == rae


# -----------------------------------------------------------------------------
# D. Shared Computational Core & Masking Checks
# -----------------------------------------------------------------------------
def test_empty_field_masking_zero_similarity():
    # Simulate embedding vectors
    vec_a = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)
    vec_b = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)

    # When both strings are valid
    sim_valid = compute_masked_cosine(vec_a, vec_b, ["login"], ["login"])
    assert float(sim_valid[0][0]) > 0.99

    # When one or both strings are empty, masking MUST strictly output 0.0
    sim_empty1 = compute_masked_cosine(vec_a, vec_b, [""], ["login"])
    sim_empty2 = compute_masked_cosine(vec_a, vec_b, ["login"], [""])
    sim_empty3 = compute_masked_cosine(vec_a, vec_b, [""], [""])

    assert float(sim_empty1[0][0]) == 0.0
    assert float(sim_empty2[0][0]) == 0.0
    assert float(sim_empty3[0][0]) == 0.0


def test_pairwise_matrix_symmetry_and_zero_diagonal():
    reqs = [
        {"id": "R1", "custom_id": "REQ-1", "text": "Система здійснює автентифікацію користувача через JWT токен.", "component": "Автентифікація"},
        {"id": "R2", "custom_id": "REQ-2", "text": "Система перевіряє валідність JWT токена при кожному запиті до API.", "component": "Автентифікація"},
        {"id": "R3", "custom_id": "REQ-3", "text": "Модуль звітів експортує дані аудиту в PDF файл.", "component": "Звіти"},
    ]

    sim_mat = compute_pairwise_matrix(reqs, method="hybrid_bert_aoc", alpha=0.60)

    assert sim_mat.shape == (3, 3)

    # Zero diagonal
    for i in range(3):
        assert sim_mat[i, i] == 0.0

    # Symmetry: S_ij == S_ji
    for i in range(3):
        for j in range(3):
            assert abs(sim_mat[i, j] - sim_mat[j, i]) < 1e-5


# -----------------------------------------------------------------------------
# E. Add & Modify Directional Impact Simulation
# -----------------------------------------------------------------------------
def test_impact_analysis_add_vs_modify():
    existing_reqs = [
        {"id": "R1", "custom_id": "REQ-1", "text": "Система блокує сесію після трьох невдалих спроб введення пароля.", "component": "Безпека"},
        {"id": "R2", "custom_id": "REQ-2", "text": "Адміністратор розблоковує обліковий запис у панелі керування.", "component": "Безпека"},
        {"id": "R3", "custom_id": "REQ-3", "text": "Сервіс надсилає сповіщення на електронну пошту при блокуванні.", "component": "Сповіщення"},
    ]

    # Mode 1: Add new requirement
    res_add = evaluate_impact_directional(
        target_text="Система перевіряє спроби введення пароля та тимчасово блокує доступ.",
        target_component="Безпека",
        existing_reqs=existing_reqs,
        threshold=0.30,
        alpha=0.60,
        mode="add"
    )
    assert res_add["mode"] == "add"
    assert res_add["total_requirements"] == 3
    # Candidate list must contain candidate details
    assert len(res_add["candidates"]) > 0
    first_cand = res_add["candidates"][0]
    assert "details" in first_cand
    assert "direct_ent" in first_cand["details"]
    assert "guard_link" in first_cand["details"]

    # Mode 2: Modify requirement R1 (Target R1 MUST be excluded to prevent self-link)
    res_modify = evaluate_impact_directional(
        target_text="Система блокує сесію після п'яти невдалих спроб введення пароля.",
        target_component="Безпека",
        existing_reqs=existing_reqs,
        threshold=0.30,
        alpha=0.60,
        mode="modify",
        target_req_id="R1"
    )
    assert res_modify["mode"] == "modify"
    # Target R1 is strictly excluded
    affected_ids = res_modify["affected_requirements"]
    assert "R1" not in affected_ids
    for c in res_modify["candidates"]:
        assert c["requirement_id"] != "R1"


# -----------------------------------------------------------------------------
# F. Metrics Empty Set vs Missing Ground Truth
# -----------------------------------------------------------------------------
def test_metrics_no_ground_truth():
    predicted_pairs = {normalize_pair("R1", "R2"), normalize_pair("R2", "R3")}
    
    # Випадок 1: Еталон не заданий взагалі (None)
    metrics_none = compute_confusion_and_metrics(predicted_pairs, None, total_requirements=3)
    assert metrics_none["evaluated"] is False
    assert metrics_none["precision"] is None
    assert metrics_none["recall"] is None
    assert metrics_none["f1"] is None
    assert metrics_none["fdr"] is None

    # Випадок 2: Еталон заданий як порожня множина (0 позитивних зв'язків)
    ground_truth_empty = set()
    metrics_empty = compute_confusion_and_metrics(predicted_pairs, ground_truth_empty, total_requirements=3)
    assert metrics_empty["evaluated"] is True
    assert metrics_empty["tp"] == 0
    assert metrics_empty["fp"] == 2
    assert metrics_empty["fn"] == 0
    assert metrics_empty["precision"] == 0.0
    assert metrics_empty["recall"] == 0.0
    assert metrics_empty["f1"] == 0.0
    assert metrics_empty["fdr"] == 1.0


# -----------------------------------------------------------------------------
# G. API Integration & Isolation Tests (FastAPI Client)
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_api_project_ownership_and_link_scoping(authenticated_client: AsyncClient, test_db):
    # 1. Create Project
    p_resp = await authenticated_client.post("/projects/", json={"name": "Test Audit Project", "description": "Desc"})
    assert p_resp.status_code == 200
    p_data = p_resp.json()
    p_id = p_data.get("id") or p_data.get("_id")

    # 2. Add Requirements with Component
    r1_resp = await authenticated_client.post(f"/projects/{p_id}/requirements", json={
        "custom_id": "REQ-T-01",
        "text": "Система здійснює вхід користувача з автентифікацією через пароль.",
        "component": "Автентифікація",
        "file_name": "manual"
    })
    assert r1_resp.status_code == 200
    r1 = r1_resp.json()
    r1_id = r1.get("id") or r1.get("_id")
    assert r1["component"] == "Автентифікація"
    assert r1["version"] == "1.0.0"

    r2_resp = await authenticated_client.post(f"/projects/{p_id}/requirements", json={
        "custom_id": "REQ-T-02",
        "text": "Система генерує токен доступу після успішного входу користувача.",
        "component": "Автентифікація",
        "file_name": "manual"
    })
    assert r2_resp.status_code == 200
    r2 = r2_resp.json()
    r2_id = r2.get("id") or r2.get("_id")

    # 3. Update Requirement text -> version bump and structure update
    r1_up_resp = await authenticated_client.put(f"/projects/{p_id}/requirements/{r1_id}", json={
        "text": "Система здійснює вхід користувача з автентифікацією через одноразовий код SMS.",
        "component": "Автентифікація"
    })
    assert r1_up_resp.status_code == 200
    r1_updated = r1_up_resp.json()
    assert r1_updated["version"] == "1.0.1"

    # 4. Simulate Impact (mode='modify' excludes self)
    sim_resp = await authenticated_client.post(f"/tracing/{p_id}/impact/simulate", json={
        "text": "Система здійснює вхід користувача з автентифікацією через одноразовий код SMS.",
        "threshold": 0.20,
        "alpha": 0.60,
        "mode": "modify",
        "target_requirement_id": r1_id,
        "component": "Автентифікація"
    })
    assert sim_resp.status_code == 200
    sim_data = sim_resp.json()
    assert sim_data["mode"] == "modify"
    assert r1_id not in sim_data["affected_requirements"]

    # 5. Delete link scoping test
    # Add manual link between r1 and r2
    l_resp = await authenticated_client.post(f"/tracing/{p_id}/links/manual", json={
        "source_id": r1_id,
        "target_id": r2_id,
        "similarity_score": 1.0
    })
    assert l_resp.status_code == 200

    # Delete requirement r1 -> links should be cleaned up
    del_resp = await authenticated_client.delete(f"/projects/{p_id}/requirements/{r1_id}")
    assert del_resp.status_code == 200

    # Check links list
    links_resp = await authenticated_client.get(f"/tracing/{p_id}/links")
    assert links_resp.status_code == 200
    assert len(links_resp.json()) == 0


# -----------------------------------------------------------------------------
# H. Modify Validation, User Isolation & Outdated State Tests
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_simulate_modify_validation(authenticated_client: AsyncClient):
    # Створюємо проєкт
    p_resp = await authenticated_client.post("/projects/", json={"name": "Val Project"})
    p_id = p_resp.json().get("id") or p_resp.json().get("_id")

    # Додаємо вимогу
    r_resp = await authenticated_client.post(f"/projects/{p_id}/requirements", json={
        "custom_id": "REQ-V-01",
        "text": "Система надає доступ за токеном авторизації.",
        "component": "Безпека"
    })
    r_id = r_resp.json().get("id") or r_resp.json().get("_id")

    # 1. Помилка: mode="modify", але target_requirement_id не вказано
    sim_err1 = await authenticated_client.post(f"/tracing/{p_id}/impact/simulate", json={
        "text": "Оновлений текст",
        "mode": "modify"
    })
    assert sim_err1.status_code == 422
    assert "target_requirement_id" in sim_err1.json()["detail"]

    # 2. Помилка: mode="modify", але вказано неіснуючий target_requirement_id
    sim_err2 = await authenticated_client.post(f"/tracing/{p_id}/impact/simulate", json={
        "text": "Оновлений текст",
        "mode": "modify",
        "target_requirement_id": "non-existent-uuid"
    })
    assert sim_err2.status_code == 404

    # 3. Успіх: передано коректні параметри
    sim_ok = await authenticated_client.post(f"/tracing/{p_id}/impact/simulate", json={
        "text": "Оновлений текст",
        "mode": "modify",
        "target_requirement_id": r_id,
        "threshold": 0.35,
        "alpha": 0.55,
        "method": "hybrid_bert_aoc"
    })
    assert sim_ok.status_code == 200
    res_data = sim_ok.json()
    assert res_data["threshold"] == 0.35
    assert res_data["alpha"] == 0.55
    assert res_data["method"] == "hybrid_bert_aoc"
    assert res_data["mode"] == "modify"
    assert res_data["target_requirement_id"] == r_id


@pytest.mark.asyncio
async def test_multi_user_isolation(authenticated_client: AsyncClient, test_db):
    # Користувач 1 створює проєкт
    p_resp = await authenticated_client.post("/projects/", json={"name": "User1 Project"})
    p_id = p_resp.json().get("id") or p_resp.json().get("_id")

    # Створюємо користувача 2
    user2 = User(username="user2", hashed_password=pwd_context.hash("pass2"))
    test_db.add(user2)
    await test_db.commit()
    await test_db.refresh(user2)

    token2 = create_access_token({"sub": user2.username})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client2:
        client2.headers.update({"Authorization": f"Bearer {token2}"})

        # Користувач 2 не повинен бачити проєкт користувача 1
        get_resp = await client2.get(f"/projects/{p_id}")
        assert get_resp.status_code == 404

        # Користувач 2 не може запускати симуляцію для проєкту користувача 1
        sim_resp = await client2.post(f"/tracing/{p_id}/impact/simulate", json={
            "text": "Тест",
            "mode": "add"
        })
        assert sim_resp.status_code == 404


@pytest.mark.asyncio
async def test_experiment_alpha_and_snapshot_history(authenticated_client: AsyncClient):
    p_resp = await authenticated_client.post("/projects/", json={"name": "History Project"})
    p_id = p_resp.json().get("id") or p_resp.json().get("_id")

    # Додаємо дві вимоги
    r1 = (await authenticated_client.post(f"/projects/{p_id}/requirements", json={
        "custom_id": "REQ-H-01", "text": "Авторизація через логін та пароль.", "component": "Auth"
    })).json()
    r2 = (await authenticated_client.post(f"/projects/{p_id}/requirements", json={
        "custom_id": "REQ-H-02", "text": "Генерація сесії після авторизації користувача.", "component": "Auth"
    })).json()

    # Запускаємо експеримент з alpha=0.45
    exp_resp = await authenticated_client.post(f"/tracing/{p_id}/run?method=Hybrid%20(BERT%2BAOC)&threshold=0.30&alpha=0.45")
    assert exp_resp.status_code == 200
    exp_data = exp_resp.json()
    assert exp_data["alpha"] == 0.45
    assert exp_data["is_outdated"] is False

    # Оновлюємо вимогу r1
    r1_id = r1.get("id") or r1.get("_id")
    up_resp = await authenticated_client.put(f"/projects/{p_id}/requirements/{r1_id}", json={
        "text": "Авторизація через OAuth2 провайдер Google."
    })
    assert up_resp.status_code == 200

    # Перевіряємо, що експерименти проєкту стали неактуальними (is_outdated=True)
    all_exps = (await authenticated_client.get(f"/tracing/{p_id}/experiments")).json()
    assert len(all_exps) >= 1
    assert all_exps[0]["is_outdated"] is True


def test_prepared_structure_impact_directional():
    from experiments.datasets import RequirementItem
    r_cand = RequirementItem(
        "R-01",
        "Користувач надсилає запит на скидання пароля на електронну пошту.",
        "Автентифікація",
        aoc={"action": "скинути пароль", "object": "запит", "condition": "на пошту"}
    )
    # Передаємо явно ручну/підготовлену структуру цільової вимоги
    target_aoc = {
        "action": "скинути пароль",
        "object": "запит",
        "condition": "через посилання"
    }
    res = evaluate_impact_directional(
        existing_reqs=[r_cand],
        target_text="Довільний інший заголовок вимоги, який екстрактор розібрав би інакше",
        target_component="Автентифікація",
        target_aoc=target_aoc,
        mode="add",
        threshold=0.30,
        alpha=0.60
    )
    assert len(res["candidates"]) == 1
    # direct_ent та guard_link повинні рахуватися на базі переданого target_aoc
    dt = res["candidates"][0]["details"]
    assert dt["direct_ent"] > 0.0
