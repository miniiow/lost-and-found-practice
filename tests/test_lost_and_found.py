"""pytest tests mapped to test_case.json."""

import pytest

from src import lost_and_found as app


@pytest.fixture(autouse=True)
def reset_application_state(monkeypatch):
    """각 테스트가 독립된 전역 상태에서 실행되도록 초기화한다."""
    monkeypatch.setattr(app, "items", [])
    monkeypatch.setattr(app, "NEXT_NO", 1)


def register_item(**overrides):
    values = {
        "name": "우산",
        "category": "기타",
        "found_date": "2026-11-12",
        "location": "학생지원팀 보관함",
        "finder": "학생A",
        "memo": "",
    }
    values.update(overrides)
    return app.RegisterItem(**values)


# TC-001
def test_유효한_최소_문자열로_물품을_등록한다():
    result = register_item()

    assert result == "P1"
    assert app.items == [
        {
            "no": "P1",
            "name": "우산",
            "category": "기타",
            "found_date": "2026-11-12",
            "location": "학생지원팀 보관함",
            "status": "보관 중",
        }
    ]
    assert app.NEXT_NO == 2


# TC-002
def test_이름이_none이면_등록을_거부한다():
    result = register_item(name=None)

    assert result == "물품명을 입력하세요"
    assert app.items == []
    assert app.NEXT_NO == 1


# TC-003
def test_이름이_빈_문자열이면_등록을_거부한다():
    result = register_item(name="")

    assert result == "물품명을 입력하세요"
    assert app.items == []
    assert app.NEXT_NO == 1


# TC-004
def test_분류가_none이면_등록을_거부한다():
    result = register_item(category=None)

    assert result == "분류를 입력하세요"
    assert app.items == []
    assert app.NEXT_NO == 1


# TC-005
def test_분류가_빈_문자열이면_등록을_거부한다():
    result = register_item(category="")

    assert result == "분류를 입력하세요"
    assert app.items == []
    assert app.NEXT_NO == 1


# TC-006
def test_공백만_있는_이름과_분류의_현재_등록_동작을_확인한다():
    result = register_item(name=" ", category=" ")

    assert result == "P1"
    assert app.items[0]["name"] == " "
    assert app.items[0]["category"] == " "


# TC-007
def test_이름의_부분_검색어로_보관_물품을_찾는다():
    register_item()

    result = app.search_by_name("우산")

    assert result == ["P1 우산 [기타] 습득일 2026-11-12 / 보관 장소 학생지원팀 보관함"]


# TC-008
def test_분류_검색에서_인도_완료_물품을_제외한다():
    register_item()
    register_item(name="검정 우산")
    app.items[1]["status"] = "인도 완료"

    result = app.search_by_category("기타")

    assert result == ["P1 우산 [기타] 습득일 2026-11-12 / 보관 장소 학생지원팀 보관함"]


# TC-009
def test_검색_결과가_없으면_빈_목록과_안내를_반환한다(capsys):
    result = app.search_by_name("없는물품")

    assert result == []
    assert capsys.readouterr().out.strip() == "검색 결과가 없습니다. 학생지원팀에 문의하세요."


# TC-010
def test_주인_확인된_보관_물품을_인도_완료_처리한다():
    register_item()

    result = app.handover("P1", True, "2026-11-19", "담당자A")

    assert result == "인도 완료"
    assert app.items[0]["status"] == "인도 완료"
    assert app.items[0]["handover_date"] == "2026-11-19"
    assert app.items[0]["staff"] == "담당자A"


# TC-011
def test_물품_번호가_빈_문자열이면_인도를_거부한다():
    register_item()
    before = app.items[0].copy()

    result = app.handover("", True, "2026-11-19", "담당자A")

    assert result == "물품 번호를 입력하세요"
    assert app.items[0] == before


# TC-012
def test_등록되지_않은_물품_번호의_인도를_거부한다():
    register_item()
    before = [item.copy() for item in app.items]

    result = app.handover("P999", True, "2026-11-19", "담당자A")

    assert result == "등록되지 않은 물품 번호입니다"
    assert app.items == before


# TC-013
def test_주인_확인이_false이면_인도를_거부한다():
    register_item()

    result = app.handover("P1", False, "2026-11-19", "담당자A")

    assert result == "주인 확인이 필요합니다"
    assert app.items[0]["status"] == "보관 중"
    assert "handover_date" not in app.items[0]


# TC-014
@pytest.mark.parametrize("today", [None, ""])
def test_인도일이_누락되면_인도를_거부한다(today):
    register_item()

    result = app.handover("P1", True, today, "담당자A")

    assert result == "인도일을 입력하세요"
    assert app.items[0]["status"] == "보관 중"


# TC-015
@pytest.mark.parametrize("staff", [None, ""])
def test_담당자가_누락되면_인도를_거부한다(staff):
    register_item()

    result = app.handover("P1", True, "2026-11-19", staff)

    assert result == "담당자를 입력하세요"
    assert app.items[0]["status"] == "보관 중"


# TC-016
def test_이미_인도된_물품의_재인도를_거부한다():
    register_item()
    app.items[0].update(
        status="인도 완료", handover_date="2026-11-19", staff="담당자A"
    )
    previous_record = app.items[0].copy()

    result = app.handover("P1", True, "2026-11-20", "담당자B")

    assert result == "이미 인도된 물품입니다"
    assert app.items[0] == previous_record


# TC-017
def test_보관_중과_인도_완료_상태별_개수를_집계한다():
    register_item()
    register_item(name="검정 우산")
    register_item(name="파란 우산")
    app.items[2]["status"] = "인도 완료"

    assert app.count_by_status() == {"보관 중": 2, "인도 완료": 1}


# TC-018
def test_등록_항목이_없으면_상태별_개수를_0으로_반환한다():
    assert app.count_by_status() == {"보관 중": 0, "인도 완료": 0}


# TC-019
def test_상태_키가_없는_비정상_항목에서_none을_반환한다():
    app.items.append({"no": "P1", "name": "우산"})

    assert app.count_by_status() is None


# TC-020: FR_03/FR_05 상태 이력/FR_07 센터 전용 등록은 현재 구현에 없어
# 실행 가능한 동작 테스트로 작성할 수 없으며, 기능 구현 후 별도 테스트가 필요하다.
