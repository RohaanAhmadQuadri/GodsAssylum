from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException

from app.games.word_guessing import MAX_ATTEMPTS, VALID_WORDS, WORD_LENGTH, _score_guess

MP_GAME_LABELS: dict[str, str] = {
    "trivia": "Multiplayer Trivia",
    "quiz_battle": "Quiz Battle",
    "word_guessing": "Word Guessing",
    "reaction": "Reaction Competition",
    "general_knowledge": "General Knowledge",
    "custom": "Custom Game Room",
}

QUIZ_MODES = ("trivia", "quiz_battle", "general_knowledge", "custom")

QUESTION_BANK: dict[str, list[dict[str, Any]]] = {
    "trivia": [
        {
            "prompt": "Which HTTP status code indicates the client must authenticate to get the requested response?",
            "options": ["400 Bad Request", "401 Unauthorized", "403 Forbidden", "404 Not Found"],
            "correct_index": 1,
        },
        {
            "prompt": "What cryptographic hash family is Argon2id designed for?",
            "options": ["TLS handshake signing", "Password hashing", "Video compression", "DNS routing"],
            "correct_index": 1,
        },
        {
            "prompt": "In chess, which piece can leap over other pieces?",
            "options": ["Bishop", "Rook", "Knight", "Queen"],
            "correct_index": 2,
        },
        {
            "prompt": "What port does HTTPS use by default?",
            "options": ["22", "80", "443", "8080"],
            "correct_index": 2,
        },
        {
            "prompt": "Which planet in our solar system has the most confirmed moons?",
            "options": ["Jupiter", "Saturn", "Uranus", "Neptune"],
            "correct_index": 1,
        },
        {
            "prompt": "What does 'SQL' stand for?",
            "options": [
                "Structured Query Language",
                "Simple Queue Logic",
                "System Quality Layer",
                "Sequential Query Link",
            ],
            "correct_index": 0,
        },
        {
            "prompt": "Which protocol provides full-duplex communication over a single TCP connection?",
            "options": ["SMTP", "WebSocket", "FTP", "ICMP"],
            "correct_index": 1,
        },
        {
            "prompt": "How many squares are on a standard chessboard?",
            "options": ["48", "56", "64", "72"],
            "correct_index": 2,
        },
        {
            "prompt": "Which element has the chemical symbol 'Au'?",
            "options": ["Silver", "Aluminum", "Gold", "Argon"],
            "correct_index": 2,
        },
        {
            "prompt": "What is the time complexity of binary search on a sorted array?",
            "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
            "correct_index": 1,
        },
    ],
    "quiz_battle": [
        {
            "prompt": "Which data structure operates on a Last-In, First-Out (LIFO) principle?",
            "options": ["Queue", "Stack", "Hash Table", "Linked List"],
            "correct_index": 1,
        },
        {
            "prompt": "In React, which hook is used to persist a mutable value without triggering re-renders?",
            "options": ["useState", "useEffect", "useRef", "useMemo"],
            "correct_index": 2,
        },
        {
            "prompt": "Which country invented the game of Go?",
            "options": ["Japan", "China", "Korea", "India"],
            "correct_index": 1,
        },
        {
            "prompt": "What is the largest ocean on Earth?",
            "options": ["Atlantic Ocean", "Indian Ocean", "Pacific Ocean", "Arctic Ocean"],
            "correct_index": 2,
        },
        {
            "prompt": "Which gas makes up roughly 78% of Earth's atmosphere?",
            "options": ["Oxygen", "Carbon Dioxide", "Nitrogen", "Argon"],
            "correct_index": 2,
        },
        {
            "prompt": "In Git, which command creates a new branch and switches to it?",
            "options": ["git checkout -b", "git merge --new", "git reset --hard", "git tag -a"],
            "correct_index": 0,
        },
        {
            "prompt": "Which famous cipher shifts each letter by a fixed number of positions?",
            "options": ["RSA", "Caesar Cipher", "AES-256", "Diffie-Hellman"],
            "correct_index": 1,
        },
        {
            "prompt": "How many bits are in an IPv4 address?",
            "options": ["16", "32", "64", "128"],
            "correct_index": 1,
        },
        {
            "prompt": "Which mammal is capable of true sustained flight?",
            "options": ["Flying Squirrel", "Bat", "Sugar Glider", "Colugo"],
            "correct_index": 1,
        },
        {
            "prompt": "What does 'DNS' stand for?",
            "options": [
                "Dynamic Network Service",
                "Domain Name System",
                "Distributed Node Security",
                "Data Naming Standard",
            ],
            "correct_index": 1,
        },
    ],
    "general_knowledge": [
        {
            "prompt": "Which city is the capital of Japan?",
            "options": ["Kyoto", "Osaka", "Tokyo", "Yokohama"],
            "correct_index": 2,
        },
        {
            "prompt": "Who painted 'The Starry Night'?",
            "options": ["Claude Monet", "Pablo Picasso", "Vincent van Gogh", "Salvador Dalí"],
            "correct_index": 2,
        },
        {
            "prompt": "What is the hardest naturally occurring mineral on Earth?",
            "options": ["Quartz", "Topaz", "Corundum", "Diamond"],
            "correct_index": 3,
        },
        {
            "prompt": "How many continents are there on Earth?",
            "options": ["5", "6", "7", "8"],
            "correct_index": 2,
        },
        {
            "prompt": "Which instrument measures atmospheric pressure?",
            "options": ["Thermometer", "Barometer", "Anemometer", "Hygrometer"],
            "correct_index": 1,
        },
        {
            "prompt": "What is the smallest prime number?",
            "options": ["0", "1", "2", "3"],
            "correct_index": 2,
        },
        {
            "prompt": "Which river flows through Cairo?",
            "options": ["Amazon", "Danube", "Nile", "Tigris"],
            "correct_index": 2,
        },
        {
            "prompt": "In what year did humans first land on the Moon?",
            "options": ["1965", "1969", "1972", "1975"],
            "correct_index": 1,
        },
        {
            "prompt": "Which blood type is known as the universal red-cell donor?",
            "options": ["AB+", "O-", "A+", "B-"],
            "correct_index": 1,
        },
        {
            "prompt": "Which language has the most native speakers worldwide?",
            "options": ["English", "Spanish", "Mandarin Chinese", "Hindi"],
            "correct_index": 2,
        },
    ],
}


def _pick_questions(
    game_type: str,
    total_rounds: int,
    custom_questions: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    if game_type == "custom" and custom_questions:
        pool = list(custom_questions)
    else:
        source_key = game_type if game_type in QUESTION_BANK else "trivia"
        pool = list(QUESTION_BANK[source_key])

    # Shuffle deterministically-free using secrets
    shuffled: list[dict[str, Any]] = []
    temp = list(pool)
    while temp:
        idx = secrets.randbelow(len(temp))
        shuffled.append(temp.pop(idx))

    while len(shuffled) < total_rounds:
        shuffled.extend(pool)
    return shuffled[:total_rounds]


def initial_state(
    game_type: str,
    total_rounds: int,
    round_duration_seconds: int,
    custom_questions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    state: dict[str, Any] = {
        "game_type": game_type,
        "total_rounds": total_rounds,
        "round_duration_seconds": round_duration_seconds,
        "round_phase": "waiting",  # waiting | open | revealed | completed
        "round_started_at": None,
        "round_deadline": None,
        "submissions": {},
        "round_results": [],
    }

    if game_type in QUIZ_MODES:
        state["questions"] = _pick_questions(game_type, total_rounds, custom_questions)
    elif game_type == "word_guessing":
        words: list[str] = []
        used: set[str] = set()
        while len(words) < total_rounds:
            w = secrets.choice(VALID_WORDS)
            if w not in used or len(used) >= len(VALID_WORDS):
                used.add(w)
                words.append(w)
        state["words"] = words
        state["guesses"] = {}  # {user_id: [{"word": ..., "feedback": [...]}]}
        state["solved_order"] = []
    elif game_type == "reaction":
        state["go_at"] = None
        state["taps"] = {}  # {user_id: {"ms": int|None, "false_start": bool}}

    return state


def start_round(state: dict[str, Any], round_number: int) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    duration = int(state["round_duration_seconds"])
    deadline = now + timedelta(seconds=duration)

    new_state = {
        **state,
        "round_phase": "open",
        "round_started_at": now.isoformat(),
        "round_deadline": deadline.isoformat(),
        "submissions": {},
    }

    if state["game_type"] == "word_guessing":
        new_state["guesses"] = {}
        new_state["solved_order"] = []
    elif state["game_type"] == "reaction":
        delay_ms = 1200 + secrets.randbelow(2300)
        new_state["go_at"] = (now + timedelta(milliseconds=delay_ms)).isoformat()
        new_state["taps"] = {}

    return new_state


def submit_action(
    state: dict[str, Any],
    current_round: int,
    user_id: str,
    payload: dict[str, Any],
    total_players: int,
) -> tuple[dict[str, Any], int, bool]:
    """
    Validate and apply a player's round submission.
    Returns (new_state, points_awarded, should_resolve_round).
    """
    if state["round_phase"] != "open":
        raise HTTPException(status_code=400, detail="Current round is not open for submissions.")

    now = datetime.now(timezone.utc)
    deadline = datetime.fromisoformat(state["round_deadline"]) if state.get("round_deadline") else None
    game_type = state["game_type"]

    if game_type in QUIZ_MODES:
        if deadline and now > deadline + timedelta(seconds=1):
            raise HTTPException(status_code=400, detail="Round time has expired.")

        ans_idx = payload.get("answer_index")
        q = state["questions"][current_round - 1]
        if not isinstance(ans_idx, int) or isinstance(ans_idx, bool) or ans_idx < 0 or ans_idx >= len(q["options"]):
            raise HTTPException(status_code=422, detail="Invalid answer option.")

        subs = dict(state["submissions"])
        if user_id in subs:
            raise HTTPException(status_code=400, detail="You already answered this round.")

        is_correct = ans_idx == q["correct_index"]
        points = 0
        if is_correct:
            remaining = max(0.0, (deadline - now).total_seconds()) if deadline else 0.0
            duration = max(1, int(state["round_duration_seconds"]))
            speed_bonus = int((remaining / duration) * 50)
            points = 100 + speed_bonus

        subs[user_id] = {
            "answer_index": ans_idx,
            "correct": is_correct,
            "points": points,
        }
        new_state = {**state, "submissions": subs}
        all_done = len(subs) >= total_players
        return new_state, points, all_done

    if game_type == "word_guessing":
        guess = str(payload.get("guess", "")).strip().upper()
        if len(guess) != WORD_LENGTH or not guess.isalpha():
            raise HTTPException(status_code=422, detail=f"Guess must be {WORD_LENGTH} letters (A-Z).")

        guesses = {uid: list(lst) for uid, lst in state.get("guesses", {}).items()}
        user_guesses = guesses.get(user_id, [])
        solved_order = list(state.get("solved_order", []))

        if user_id in solved_order:
            raise HTTPException(status_code=400, detail="You already solved this round's word.")
        if len(user_guesses) >= MAX_ATTEMPTS:
            raise HTTPException(status_code=400, detail="You used all guesses for this round.")

        secret = state["words"][current_round - 1]
        fb = _score_guess(secret, guess)
        user_guesses.append({"word": guess, "feedback": fb})
        guesses[user_id] = user_guesses

        subs = dict(state["submissions"])
        points = 0
        if guess == secret:
            rank_idx = len(solved_order)
            solved_order.append(user_id)
            points = max(60, 150 - 20 * rank_idx)
            subs[user_id] = {"solved": True, "attempts": len(user_guesses), "points": points}
        elif len(user_guesses) >= MAX_ATTEMPTS:
            subs[user_id] = {"solved": False, "attempts": MAX_ATTEMPTS, "points": 0}

        new_state = {
            **state,
            "guesses": guesses,
            "solved_order": solved_order,
            "submissions": subs,
        }
        all_done = len(subs) >= total_players
        return new_state, points, all_done

    if game_type == "reaction":
        action = str(payload.get("action", "")).strip().lower()
        if action != "tap":
            raise HTTPException(status_code=422, detail="Action must be 'tap'.")

        taps = dict(state.get("taps", {}))
        if user_id in taps:
            raise HTTPException(status_code=400, detail="You already tapped this round.")

        go_at = datetime.fromisoformat(state["go_at"])
        delta_ms = int((now - go_at).total_seconds() * 1000)
        if delta_ms < 0:
            taps[user_id] = {"ms": None, "false_start": True}
        else:
            taps[user_id] = {"ms": delta_ms, "false_start": False}

        subs = dict(state["submissions"])
        subs[user_id] = taps[user_id]

        new_state = {**state, "taps": taps, "submissions": subs}
        all_done = len(taps) >= total_players
        # Reaction points are awarded when resolving the round so fastest player gets highest points
        return new_state, 0, all_done

    raise HTTPException(status_code=422, detail="Unsupported multiplayer game type.")


def resolve_round(
    state: dict[str, Any],
    current_round: int,
) -> tuple[dict[str, Any], dict[str, int]]:
    """
    Finalize the current round, reveal answers, and return (new_state, bonus_points_by_user).
    """
    game_type = state["game_type"]
    bonus_by_user: dict[str, int] = {}
    results = list(state.get("round_results", []))

    if game_type in QUIZ_MODES:
        q = state["questions"][current_round - 1]
        results.append(
            {
                "round": current_round,
                "correct_index": q["correct_index"],
                "correct_option": q["options"][q["correct_index"]],
            }
        )
    elif game_type == "word_guessing":
        results.append(
            {
                "round": current_round,
                "secret_word": state["words"][current_round - 1],
                "solved_order": state.get("solved_order", []),
            }
        )
    elif game_type == "reaction":
        taps = state.get("taps", {})
        valid = sorted(
            [(uid, data["ms"]) for uid, data in taps.items() if not data["false_start"]],
            key=lambda item: item[1],
        )
        tier_points = (150, 110, 80)
        for idx, (uid, _) in enumerate(valid):
            bonus_by_user[uid] = tier_points[idx] if idx < len(tier_points) else 50
        results.append(
            {
                "round": current_round,
                "taps": taps,
                "points": bonus_by_user,
            }
        )

    new_state = {
        **state,
        "round_phase": "revealed",
        "round_results": results,
    }
    return new_state, bonus_by_user


def public_state(
    state: dict[str, Any],
    current_round: int,
    viewer_id: str,
    status: str,
) -> dict[str, Any]:
    game_type = state["game_type"]
    phase = state.get("round_phase", "waiting")
    revealed = phase in ("revealed", "completed") or status == "completed"

    out: dict[str, Any] = {
        "round_phase": phase,
        "round_started_at": state.get("round_started_at"),
        "round_deadline": state.get("round_deadline"),
        "server_now": datetime.now(timezone.utc).isoformat(),
        "submitted_user_ids": list(state.get("submissions", {}).keys()),
        "my_submitted": viewer_id in state.get("submissions", {}),
        "round_results": state.get("round_results", []),
    }

    if game_type in QUIZ_MODES and current_round >= 1:
        q = state["questions"][current_round - 1]
        out["question"] = {
            "prompt": q["prompt"],
            "options": q["options"],
            "correct_index": q["correct_index"] if revealed else None,
        }
        out["my_submission"] = state.get("submissions", {}).get(viewer_id)

    elif game_type == "word_guessing" and current_round >= 1:
        out["word_length"] = WORD_LENGTH
        out["max_attempts"] = MAX_ATTEMPTS
        out["my_guesses"] = state.get("guesses", {}).get(viewer_id, [])
        out["solved_order"] = state.get("solved_order", [])
        out["secret_word"] = state["words"][current_round - 1] if revealed else None

    elif game_type == "reaction" and current_round >= 1:
        out["go_at"] = state.get("go_at")
        out["taps"] = state.get("taps", {})

    return out
