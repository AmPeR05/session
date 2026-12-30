# -*- coding: utf-8 -*-
"""Собирает новые данные (начерт 15-28 + ОП 18 вопросов) в JSON внутри index.html.

Скрипт идемпотентен: повторный запуск не создаёт дубликатов (проверка по id / number).
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from content_nachert import NACHERT_ANSWERS_EXTRA, NACHERT_QUIZ  # noqa: E402
from content_op import OP_CHAPTER, OP_ITEMS                    # noqa: E402
from content_op_quiz import OP_QUIZ                            # noqa: E402

HTML = ROOT / "index.html"
DATA_RE = re.compile(r'(<script[^>]*id="course-data"[^>]*>)(.*?)(</script>)', re.S)


def main():
    html = HTML.read_text(encoding="utf-8")
    m = DATA_RE.search(html)
    if not m:
        raise SystemExit("course-data не найден")
    data = json.loads(m.group(2))

    # --- начерт: ответы 15-28 ---
    have = {a["number"] for a in data["nachertAnswers"]}
    added_answers = 0
    for a in NACHERT_ANSWERS_EXTRA:
        if a["number"] not in have:
            data["nachertAnswers"].append(a)
            added_answers += 1
    data["nachertAnswers"].sort(key=lambda a: a["number"])

    # --- глава ОП ---
    if not any(c["id"] == OP_CHAPTER["id"] for c in data["chapters"]):
        idx = next((i for i, c in enumerate(data["chapters"]) if c["id"] == "op_srs"), None)
        if idx is None:
            data["chapters"].append(OP_CHAPTER)
        else:
            data["chapters"].insert(idx + 1, OP_CHAPTER)

    # --- теория ОП (18 вопросов) ---
    have_items = {i["id"] for i in data["items"]}
    added_items = 0
    for it in OP_ITEMS:
        if it["id"] not in have_items:
            data["items"].append(it)
            added_items += 1

    # --- вопросы викторины ---
    have_q = {q["id"] for q in data["quizQuestions"]}
    added_q = 0
    for q in NACHERT_QUIZ + OP_QUIZ:
        if q["id"] not in have_q:
            data["quizQuestions"].append(q)
            added_q += 1

    # --- уведомления предметов ---
    for subj in data["subjects"]:
        if subj["id"] == "op":
            subj["notice"] = (
                "Добавлен полный разбор официальных 18 вопросов к экзамену 2026 (ОП 1.1.0) с подробными ответами, "
                "примерами кода и типичными ошибками. На экзамене вытягиваются 2 вопроса из этих 18 — "
                "в викторине доступен режим «Экзамен ОП: 2 вопроса», а во вкладке «Билеты / КР» — генератор билета из 2 вопросов."
            )
        if subj["id"] == "nachert":
            subj["notice"] = (
                "Теперь в базе все 144 вопроса: добавлены ответы на вопросы 15–28 (минимальная толщина линий, "
                "штрихпунктирные линии, шрифты, основы проецирования), которых не было в исходном PDF. "
                "Викторина и генератор билета работают по всему списку."
            )

    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    html = html[: m.start(2)] + payload + html[m.end(2):]
    HTML.write_text(html, encoding="utf-8")

    print("добавлено: ответов начерт =", added_answers,
          "| теория ОП =", added_items,
          "| вопросов викторины =", added_q)
    print("итого: chapters =", len(data["chapters"]),
          "items =", len(data["items"]),
          "quiz =", len(data["quizQuestions"]),
          "nachertAnswers =", len(data["nachertAnswers"]))


if __name__ == "__main__":
    main()
