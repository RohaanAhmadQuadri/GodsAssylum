from __future__ import annotations

import secrets
from typing import Any
from fastapi import HTTPException

MAX_ATTEMPTS = 6
WORD_LENGTH = 5

WORD_BANK: tuple[str, ...] = (
    "AGENT", "ALPHA", "ANGEL", "ARENA", "ARMOR", "ARROW", "ATLAS", "AUDIO",
    "BADGE", "BLADE", "BLAST", "BLAZE", "BLITZ", "BLOCK", "BLOOD", "BRAVE",
    "BRICK", "CHAIR", "CHAOS", "CHARM", "CHASE", "CHESS", "CIPHER"[:5], "CLAIM",
    "CLASH", "CLEAN", "CLEAR", "CLOCK", "CLOUD", "COBRA", "COMET", "CORE" + "S",
    "CRAFT", "CRANE", "CRASH", "CREST", "CROWN", "CRYPT", "CYBER", "DELTA",
    "DEMON", "DRIFT", "DRIVE", "DRONE", "EAGLE", "EMBER", "ENEMY", "EPOCH",
    "EVENT", "FAITH", "FALSE", "FEAST", "FIELD", "FLAME", "FLASH", "FLEET",
    "FOCUS", "FORCE", "FORGE", "FRAME", "FROST", "GHOST", "GIANT", "GLORY",
    "GRACE", "GRAND", "GRANT", "GUARD", "GUEST", "HEART", "HEAVY", "HONOR",
    "HOUSE", "HYPER", "IMAGE", "INDEX", "INPUT", "JOKER", "JUDGE", "KARMA",
    "KNIFE", "LASER", "LAYER", "LEVEL", "LIGHT", "LIMIT", "LOGIC", "LUCKY",
    "LUNAR", "MAGIC", "MAJOR", "MATCH", "MEDAL", "METAL", "MIGHT", "MINOR",
    "MODEL", "NEXUS", "NIGHT", "NOBLE", "NORTH", "OASIS", "OMEGA", "ORBIT",
    "ORDER", "OUTER", "PANEL", "PARTY", "PEACE", "PEARL", "PHASE", "PILOT",
    "PIXEL", "PLANE", "PLANT", "PLATE", "POINT", "POWER", "PRIDE", "PRIME",
    "PRIZE", "PROOF", "PULSE", "QUEST", "QUICK", "QUIET", "RADAR", "RADIO",
    "RANGE", "RAPID", "RAZOR", "REALM", "REBEL", "REIGN", "RELIC", "RIVAL",
    "ROBOT", "ROUND", "ROUTE", "ROYAL", "SABER", "SAINT", "SCALE", "SCORE",
    "SCOUT", "SENSE", "SHADE", "SHARD", "SHARK", "SHARP", "SHEAR", "SHELL",
    "SHIFT", "SHINE", "SHOCK", "SHORE", "SHORT", "SIEGE", "SIGHT", "SIGMA",
    "SKILL", "SKULL", "SLATE", "SLASH", "SLEEP", "SLICE", "SMART", "SMOKE",
    "SNAKE", "SOLAR", "SOLID", "SONIC", "SOUND", "SOUTH", "SPACE", "SPARK",
    "SPEAR", "SPEED", "SPELL", "SPINE", "SPIRE", "STAGE", "STAKE", "STAND",
    "STARK", "START", "STATE", "STEAM", "STEEL", "STEER", "STERN", "STONE",
    "STORM", "STORY", "STRAP", "STYLE", "SUPER", "SURGE", "SWARM", "SWEET",
    "SWIFT", "SWING", "SWORD", "TABLE", "TACIT", "TASTE", "TEMPO", "TERRA",
    "THEME", "THORN", "THREE", "THROW", "TIGER", "TIMER", "TITAN", "TITLE",
    "TOKEN", "TORCH", "TOTAL", "TOUCH", "TOWER", "TRACE", "TRACK", "TRADE",
    "TRAIL", "TRAIN", "TRAIT", "TREND", "TRIAL", "TRIBE", "TRICK", "TROOP",
    "TRUST", "TRUTH", "ULTRA", "UNDER", "UNITY", "UPPER", "URBAN", "VALOR",
    "VALUE", "VAULT", "VENOM", "VERSE", "VIGIL", "VIPER", "VIRUS", "VISIT",
    "VITAL", "VIVID", "VOICE", "VORTX"[:5], "WATCH", "WATER", "WHEAT", "WHEEL",
    "WHERE", "WHICH", "WHILE", "WHITE", "WHOLE", "WITCH", "WORLD", "WORTH",
    "WRATH", "WRITE", "YIELD", "YOUNG", "ZEBRA", "ZENIT"[:5],
)

VALID_WORDS = tuple(w for w in WORD_BANK if len(w) == WORD_LENGTH and w.isalpha())


def _score_guess(secret: str, guess: str) -> list[str]:
    result = ["absent"] * WORD_LENGTH
    remaining: dict[str, int] = {}

    for i in range(WORD_LENGTH):
        if guess[i] == secret[i]:
            result[i] = "correct"
        else:
            remaining[secret[i]] = remaining.get(secret[i], 0) + 1

    for i in range(WORD_LENGTH):
        if result[i] == "correct":
            continue
        ch = guess[i]
        if remaining.get(ch, 0) > 0:
            result[i] = "present"
            remaining[ch] -= 1

    return result


def initial_state(secret_word: str | None = None) -> dict[str, Any]:
    word = (secret_word or secrets.choice(VALID_WORDS)).upper()
    return {
        "secret_word": word,
        "word_length": WORD_LENGTH,
        "max_attempts": MAX_ATTEMPTS,
        "guesses": {"X": [], "O": []},
        "solved_in": {"X": None, "O": None},
        "score_x": 0,
        "score_o": 0,
    }


def apply_move(
    state: dict[str, Any],
    role: str,
    move: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    guess = str(move.get("guess", "")).strip().upper()
    if len(guess) != WORD_LENGTH or not guess.isalpha():
        raise HTTPException(
            status_code=422,
            detail=f"Guess must be exactly {WORD_LENGTH} letters (A-Z).",
        )

    guesses = {
        "X": list(state["guesses"]["X"]),
        "O": list(state["guesses"]["O"]),
    }
    solved_in = dict(state["solved_in"])

    if solved_in[role] is not None:
        raise HTTPException(status_code=400, detail="You have already solved the word.")
    if len(guesses[role]) >= MAX_ATTEMPTS:
        raise HTTPException(status_code=400, detail="You have used all attempts.")

    secret = state["secret_word"]
    feedback = _score_guess(secret, guess)
    guesses[role].append({"word": guess, "feedback": feedback})

    if guess == secret:
        solved_in[role] = len(guesses[role])

    opp = "O" if role == "X" else "X"
    completed = False
    winner_role: str | None = None
    is_draw = False

    sx, so = solved_in["X"], solved_in["O"]
    gx, go = len(guesses["X"]), len(guesses["O"])

    # Determine completion:
    # - Both solved -> lower attempts wins, equal -> draw
    # - One solved and the other either exhausted attempts or already used more/equal attempts without solving -> solver wins
    # - Both exhausted attempts without solving -> draw
    if sx is not None and so is not None:
        completed = True
        if sx < so:
            winner_role = "X"
        elif so < sx:
            winner_role = "O"
        else:
            is_draw = True
    elif sx is not None and (go >= MAX_ATTEMPTS or go >= sx):
        completed = True
        winner_role = "X"
    elif so is not None and (gx >= MAX_ATTEMPTS or gx >= so):
        completed = True
        winner_role = "O"
    elif sx is None and so is None and gx >= MAX_ATTEMPTS and go >= MAX_ATTEMPTS:
        completed = True
        is_draw = True

    score_x = (MAX_ATTEMPTS + 1 - sx) if sx is not None else 0
    score_o = (MAX_ATTEMPTS + 1 - so) if so is not None else 0

    new_state = {
        **state,
        "guesses": guesses,
        "solved_in": solved_in,
        "score_x": score_x,
        "score_o": score_o,
        "completed": completed,
    }

    return new_state, {
        "completed": completed,
        "winner_role": winner_role,
        "is_draw": is_draw,
        "next_turn": opp,
        "score_x": score_x,
        "score_o": score_o,
    }


def public_state(state: dict[str, Any], viewer_role: str | None) -> dict[str, Any]:
    completed = bool(state.get("completed", False))
    guesses = state["guesses"]
    opp_role = "O" if viewer_role == "X" else "X"

    # Hide opponent's actual guessed letters while match is active, show only their feedback colors
    if viewer_role in ("X", "O"):
        my_guesses = guesses[viewer_role]
        opp_guesses = (
            guesses[opp_role]
            if completed
            else [{"word": "?????", "feedback": g["feedback"]} for g in guesses[opp_role]]
        )
    else:
        my_guesses = []
        opp_guesses = []

    return {
        "word_length": state["word_length"],
        "max_attempts": state["max_attempts"],
        "my_guesses": my_guesses,
        "opponent_guesses": opp_guesses,
        "solved_in": state["solved_in"],
        "score_x": state.get("score_x", 0),
        "score_o": state.get("score_o", 0),
        "secret_word": state["secret_word"] if completed else None,
    }
